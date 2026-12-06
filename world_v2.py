"""世界 v2：碰撞体积、接触力、流体（风）、轻物体（树叶）、可移动的相机。

给"无因运动"提供数据：
    树叶会被风吹动（没有接触）
    树叶也会被碰到而移动（有接触）
    主体在空地里走不费力，撞上实体才受阻

没有任何物理公式被写进判定；这里只是世界本身。
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

W, H = 16, 12
ROOM = 6.0
CEIL = 3.0
EYE = 1.2
FOV = 0.9

LIGHT = np.array([0.4, 0.85, 0.35])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


class Leaf:
    """树叶：挂在枝上（弹簧回到原位），会被风吹、被碰动。"""

    def __init__(self, pos, r=0.07, spring=2.5):
        self.home = np.array(pos, dtype=float)
        self.pos = np.array(pos, dtype=float)
        self.r = r
        self.spring = spring
        self.moved = 0.0

    def step(self, dt: float, wind: np.ndarray, contact: bool) -> None:
        pull = (self.home - self.pos) * self.spring
        push = wind * (2.0 if contact else 1.0)
        v = pull + push
        self.pos += v * dt
        self.pos[0] = float(np.clip(self.pos[0], -ROOM + 0.2, ROOM - 0.2))
        self.pos[2] = float(np.clip(self.pos[2], -ROOM + 0.2, ROOM - 0.2))
        self.moved += float(np.linalg.norm(v)) * dt


class Mover:
    """会动的挡板：挡路，而且移动时把人推开。"""

    def __init__(self, base, amp=1.6, period=6.0, r=0.45):
        self.base = np.array(base, dtype=float)
        self.amp = amp
        self.period = period
        self.r = r
        self.pos = self.base.copy()
        self.vel = np.zeros(3)

    def step(self, dt: float, t: float) -> None:
        new = self.base + np.array(
            [0.0, 0.0, self.amp * math.sin(2 * math.pi * t / self.period)])
        self.vel = (new - self.pos) / dt if dt else np.zeros(3)
        self.pos = new


class World2:
    def __init__(self) -> None:
        self.solids = [
            (np.array([2.4, 1.0, 2.1]), 0.8),
            (np.array([-2.8, 0.8, 1.0]), 0.6),
        ]
        # 允许把实体放进程风区，用来测"变量是否会分裂"
        self.leaves = [
            Leaf([0.8, 1.4, -1.6]),
            Leaf([-1.2, 1.6, -2.0]),
            Leaf([2.0, 1.2, -2.4]),
        ]
        self.movers: list[Mover] = []
        self.buzzers: list[tuple] = []     # (位置, 强度)：只会响，不动任何东西
        self.plain = False          # 关掉检查板地面，方便测几何
        self.drawn: list[tuple] = []  # (位置, 半径, 灰度)：给第三视角画主体用
        self.vibrators: dict[int, float] = {}   # 实体下标 → 振动频率
        self.render_t = 0.0                     # 渲染时刻（给振动用）
        self.solid_colors: dict[int, tuple] = {}   # 指定某块实体的颜色
        self.pushable: set[int] = set()         # 可以被推走的实体下标
        self.couples: dict[int, int] = {}       # 推 i 时 j 跟着走（刚性相连）
        self.t = 0.0
        # 需要时由脚本塞进去：world.solids.append((np.array([1.2,0.8,-2.2]),0.5))

    # 局部阵风：只在一个区域内出现，区域外几乎没有风
    GUST_X = (0.4, 2.4)
    GUST_Z = (-3.2, -1.0)

    def wind_at(self, pos) -> np.ndarray:
        in_region = (self.GUST_X[0] <= pos[0] <= self.GUST_X[1]
                     and self.GUST_Z[0] <= pos[2] <= self.GUST_Z[1])
        if not in_region:
            return np.array([0.02, 0.0, 0.0])
        # 阵风是间歇的：大约每 10 秒来一次，持续 3 秒
        active = math.sin(0.63 * self.t) > 0.35
        if not active:
            return np.array([0.02, 0.0, 0.0])
        gust = 0.8 + 0.3 * math.sin(2.3 * self.t)
        return np.array([gust, 0.05, 0.1 * math.sin(1.7 * self.t)])

    def wind_at_ground(self, x: float, z: float) -> np.ndarray:
        return self.wind_at(np.array([x, 1.0, z]))

    def step(self, dt: float, agent_pos, contacts) -> None:
        self.t += dt
        for m in self.movers:
            m.step(dt, self.t)
        touched = {c[1] for c in contacts if c[0] == "leaf"}
        for i, leaf in enumerate(self.leaves):
            leaf.step(dt, self.wind_at(leaf.pos), i in touched)

    # -- 求交（相机） ---------------------------------------------------
    def hit(self, o, d):
        best_t, shade = 1e9, 0.0
        if d[1] < -1e-6:
            t = -o[1] / d[1]
            if 0 < t < best_t:
                p = o + d * t
                if abs(p[0]) <= ROOM and abs(p[2]) <= ROOM:
                    if self.plain:
                        best_t, shade = t, 0.22
                    else:
                        check = (int(math.floor(p[0]))
                                 + int(math.floor(p[2]))) % 2
                        best_t, shade = t, 0.75 if check else 0.35
        if d[1] > 1e-6:
            t = (CEIL - o[1]) / d[1]
            if 0 < t < best_t:
                p = o + d * t
                if abs(p[0]) <= ROOM and abs(p[2]) <= ROOM:
                    best_t, shade = t, 0.12 if self.plain else 0.30
        for axis, sign in ((0, 1), (0, -1), (2, 1), (2, -1)):
            if abs(d[axis]) < 1e-6:
                continue
            t = (sign * ROOM - o[axis]) / d[axis]
            if 0 < t < best_t:
                p = o + d * t
                if axis == 0 and abs(p[2]) <= ROOM and 0 <= p[1] <= CEIL:
                    best_t, shade = t, 0.18 if self.plain else 0.45
                elif axis == 2 and abs(p[0]) <= ROOM and 0 <= p[1] <= CEIL:
                    best_t, shade = t, 0.20 if self.plain else 0.55
        for si, (c, r) in enumerate(self.solids):
            oc = o - c
            b = float(np.dot(oc, d))
            disc = b * b - (float(np.dot(oc, oc)) - r * r)
            if disc <= 0:
                continue
            t = -b - math.sqrt(disc)
            if 0 < t < best_t:
                p = o + d * t
                n = (p - c) / r
                lam = max(0.0, float(np.dot(n, LIGHT)))
                base = 1.15 * (0.55 + 0.75 * lam)
                if si in self.vibrators:
                    base *= 1.0 + 0.30 * math.sin(
                        2 * math.pi * self.vibrators[si] * self.render_t)
                best_t, shade = t, base
        for m in self.movers:
            oc = o - m.pos
            b = float(np.dot(oc, d))
            disc = b * b - (float(np.dot(oc, oc)) - m.r * m.r)
            if disc > 0:
                t = -b - math.sqrt(disc)
                if 0 < t < best_t:
                    best_t, shade = t, 0.70
        for pos, radius, shade_v in self.drawn:
            oc = o - pos
            b = float(np.dot(oc, d))
            disc = b * b - (float(np.dot(oc, oc)) - radius * radius)
            if disc > 0:
                t = -b - math.sqrt(disc)
                if 0 < t < best_t:
                    best_t, shade = t, shade_v
        for leaf in self.leaves:
            oc = o - leaf.pos
            b = float(np.dot(oc, d))
            disc = b * b - (float(np.dot(oc, oc)) - leaf.r ** 2)
            if disc <= 0:
                continue
            t = -b - math.sqrt(disc)
            if 0 < t < best_t:
                best_t, shade = t, 0.95
        return best_t, shade


def render(world: World2, pos, yaw: float, pitch: float = 0.0,
           w: int = W, h: int = H, fov: float = FOV,
           t: float = 0.0) -> bytes:
    world.render_t = t
    o = np.array([pos[0], EYE, pos[1]])
    fwd = np.array([math.sin(yaw), 0.0, math.cos(yaw)])
    right = np.array([math.cos(yaw), 0.0, -math.sin(yaw)])
    up = np.array([0.0, 1.0, 0.0])
    out = bytearray(w * h)
    for j in range(h):
        vy = (0.5 - (j + 0.5) / h) * 2 * fov + pitch
        for i in range(w):
            vx = ((i + 0.5) / w * 2 - 1) * fov * (w / h)
            d = fwd + right * vx + up * vy
            d = d / np.linalg.norm(d)
            t, shade = world.hit(o, d)
            fog = 0.04 if world.plain else 0.12
            v = 0 if t >= 1e8 else int(max(0, min(255, 255 * shade / (1 + t * fog))))
            out[j * w + i] = v
    return bytes(out)


class Sensors:
    """多模态：触觉（四向压力）+ 听觉（一个标量声级）。"""

    TOUCH = ("front", "left", "right", "back")

    @staticmethod
    def touch(agent, world) -> dict:
        out = {k: 0.0 for k in Sensors.TOUCH}
        for kind, i in agent.contacts:
            obj = (world.movers[i] if kind == "mover"
                   else world.solids[i] if kind == "solid"
                   else world.leaves[i])
            dx = float(obj.pos[0] - agent.pos[0]) if kind != "solid" else \
                float(world.solids[i][0][0] - agent.pos[0])
            dz = float(obj.pos[2] - agent.pos[1]) if kind != "solid" else \
                float(world.solids[i][0][2] - agent.pos[1])
            fx = math.sin(agent.yaw)
            fz = math.cos(agent.yaw)
            along = dx * fx + dz * fz
            side = dx * fz - dz * fx
            if abs(along) >= abs(side):
                out["front" if along > 0 else "back"] = 1.0
            else:
                out["right" if side > 0 else "left"] = 1.0
        return out

    @staticmethod
    def vibration(agent, world) -> float:
        """触觉里的振动：贴着会响的东西时，压力在抖。"""
        best = 0.0
        for kind, i in agent.contacts:
            if kind == "solid" and i in world.vibrators:
                best = max(best, 1.0)
        return best

    @staticmethod
    def sound(agent, world) -> float:
        """声级：风噪 + 脚步。不给方向和距离。"""
        wind = float(np.linalg.norm(world.wind_at_ground(
            float(agent.pos[0]), float(agent.pos[1]))))
        noise = 0.03 + 0.6 * wind + 0.25 * abs(agent.speed)
        for pos, strength in world.buzzers:
            d = math.hypot(pos[0] - agent.pos[0], pos[2] - agent.pos[1])
            noise += strength / (1.0 + d * d)
        return min(1.0, noise)


class Agent:
    """有半径、会碰撞、能感到接触；能跳，能抬手。"""

    def __init__(self, pos=(0.0, 0.0)):
        self.pos = np.array(pos, dtype=float)
        self.yaw = 0.0
        self.radius = 0.35
        self.speed = 0.0
        self.contacts: list[tuple] = []
        self.blocked = 0
        self.blocked_now = False
        self.pushed = 0.0
        self.last_push_sign = 0.0
        # 竖直方向：高、竖直速度、是否着地
        self.y = 0.0
        self.vy = 0.0
        self.on_ground = True
        self._last_contact: dict = {}
        self.contact_slip = 0.0
        # 手臂：抬起的角度（度），0 表示水平前伸
        self.arm_angle = 0.0

    def step(self, dt: float, yaw_cmd: float, speed_cmd: float,
             world: World2) -> None:
        self.yaw += yaw_cmd * dt
        self.speed += (speed_cmd - self.speed) * min(1.0, dt * 4.0)
        step = self.speed * dt
        # 风也会推主体：不挡路，但会加一个偏移
        wind = world.wind_at_ground(float(self.pos[0]), float(self.pos[1]))
        push = np.array([float(wind[0]), float(wind[2])]) * 0.12 * dt
        self.pushed += float(np.linalg.norm(push))
        nxt = self.pos + np.array([math.sin(self.yaw), math.cos(self.yaw)]) * step + push
        self.contacts = []
        for i, leaf in enumerate(world.leaves):
            d = np.linalg.norm(nxt - leaf.pos[[0, 2]])
            if d < self.radius + leaf.r:
                self.contacts.append(("leaf", i))
        hit_solid = False
        shove = np.zeros(2)
        for i, m in enumerate(world.movers):
            d = np.linalg.norm(nxt - m.pos[[0, 2]])
            if d < self.radius + m.r and self.y < m.pos[1] + m.r:
                self.contacts.append(("mover", i))
                self.last_push_sign = float(np.sign(m.vel[2]))
                hit_solid = True
                # 被挡板推：它压着你走，你走不动，但会被推着挪
                shove = shove + m.vel[[0, 2]] * dt
        for i, (c, r) in enumerate(world.solids):
            d = np.linalg.norm(nxt - c[[0, 2]])
            if d < self.radius + r and self.y < c[1] + r:
                self.contacts.append(("solid", i))
                hit_solid = True
        blocked = bool(hit_solid) or abs(nxt[0]) > ROOM - self.radius \
            or abs(nxt[1]) > ROOM - self.radius
        # 竖直：跳跃与重力
        self.vy -= 9.8 * dt
        self.y += self.vy * dt
        if self.y <= 0.0:
            self.y = 0.0
            self.vy = 0.0
            self.on_ground = True
        else:
            self.on_ground = False

        # 推得动的实体：被压着走
        for i, (c, r) in enumerate(world.solids):
            if i not in world.pushable:
                continue
            d = float(np.linalg.norm(nxt - c[[0, 2]]))
            if d < self.radius + r:
                step_v = np.array([math.sin(self.yaw), math.cos(self.yaw)]) * 0.01
                c[:] = c + np.array([step_v[0], 0.0, step_v[1]])
                j = world.couples.get(i)
                if j is not None:
                    c2, _r2 = world.solids[j]
                    c2[:] = c2 + np.array([step_v[0], 0.0, step_v[1]])

        # 接触点在身体坐标系里的滑移：对方动没动
        slip = 0.0
        now = {}
        for kind, i in self.contacts:
            if kind == "solid":
                c = world.solids[i][0]
                ox, oz = float(c[0]), float(c[2])
            elif kind == "mover":
                ox, oz = float(world.movers[i].pos[0]), float(world.movers[i].pos[2])
            else:
                ox, oz = float(world.leaves[i].pos[0]), float(world.leaves[i].pos[2])
            dx, dz = ox - float(self.pos[0]), oz - float(self.pos[1])
            fx, fz = math.sin(self.yaw), math.cos(self.yaw)
            bx = dx * fx + dz * fz          # 前向
            by = dx * fz - dz * fx          # 右向
            now[(kind, i)] = (bx, by)
            if (kind, i) in self._last_contact:
                px, py = self._last_contact[(kind, i)]
                slip += math.hypot(bx - px, by - py)
        self._last_contact = now
        self.contact_slip = slip
        self.blocked_now = blocked
        if blocked:
            self.blocked += 1
            self.pos = self.pos + shove      # 推不动，但会被押着走
            self.pushed += float(np.linalg.norm(shove))
        else:
            self.pos = nxt


def render_retina(world: World2, pos, yaw: float, pitch: float = 0.0,
                  w: int = 128, h: int = 96, fov: float = FOV,
                  fovea_center: float = 0.0, fovea_fov: float = 0.15,
                  fovea_w: int = 64, fovea_h: int = 48) -> bytes:
    """一张"视网膜"：周边低分辨率 + 中央高分辨率。

    返回 w×h 的字节图；中央区域由 fovea_* 参数决定。
    """
    low = render(world, pos, yaw + fovea_center, pitch, w // 4, h // 4, fov)
    img = np.frombuffer(low, dtype=np.uint8).reshape(h // 4, w // 4)
    out = Image.fromarray(img).resize((w, h), Image.NEAREST)
    if fovea_w and fovea_h:
        patch = render(world, pos, yaw + fovea_center, pitch,
                       fovea_w, fovea_h, fovea_fov)
        pim = Image.frombytes("L", (fovea_w, fovea_h), patch)
        x0 = (w - fovea_w) // 2
        y0 = (h - fovea_h) // 2
        out.paste(pim, (x0, y0))
    return out.tobytes()


# ---------------------------------------------------------------- 四肢
def jump(agent) -> bool:
    if not agent.on_ground:
        return False
    agent.vy = 5.5
    agent.on_ground = False
    return True


def arm_tip(agent) -> np.ndarray:
    """手臂末端的位置（世界坐标）。arm_angle 是抬起角度。"""
    a = math.radians(agent.arm_angle)
    return np.array([
        float(agent.pos[0]) + math.sin(agent.yaw) * 0.55 * math.cos(a),
        1.2 + agent.y + 0.55 * math.sin(a),
        float(agent.pos[1]) + math.cos(agent.yaw) * 0.55 * math.cos(a),
    ])


def reach(agent, world) -> list[tuple]:
    """手臂末端碰到了什么。"""
    tip = arm_tip(agent)
    out = []
    for i, (c, r) in enumerate(world.solids):
        if np.linalg.norm(tip - c) < r + 0.08:
            out.append(("solid", i))
    for i, m in enumerate(world.movers):
        if np.linalg.norm(tip - m.pos) < m.r + 0.08:
            out.append(("mover", i))
    for i, leaf in enumerate(world.leaves):
        if np.linalg.norm(tip - leaf.pos) < leaf.r + 0.08:
            out.append(("leaf", i))
    return out

# ---------------------------------------------------------------- 声学（V3.12）
EAR_SPAN = 0.09          # 两耳间距的一半（米）
SOUND_SPEED = 343.0      # 米/秒


def ear_positions(agent) -> tuple:
    """两耳的世界坐标：以朝向为前，左右各偏 0.09 米。"""
    fx, fz = math.sin(agent.yaw), math.cos(agent.yaw)
    rx, rz = math.cos(agent.yaw), -math.sin(agent.yaw)
    lx = float(agent.pos[0]) - rx * EAR_SPAN
    lz = float(agent.pos[1]) - rz * EAR_SPAN
    rxx = float(agent.pos[0]) + rx * EAR_SPAN
    rzz = float(agent.pos[1]) + rz * EAR_SPAN
    return (lx, lz), (rxx, rzz)


def occluded(world: World2, a: tuple, b: tuple, samples: int = 24) -> bool:
    """两点之间有没有实体挡着：连线采样，落在球里就算挡住。"""
    for k in range(1, samples):
        t = k / samples
        x = a[0] + (b[0] - a[0]) * t
        z = a[1] + (b[1] - a[1]) * t
        y = 1.1
        for si, (c, r) in enumerate(world.solids):
            if (x - float(c[0])) ** 2 + (y - float(c[1])) ** 2 + (z - float(c[2])) ** 2 < r * r:
                return True
    return False


def hear(world: World2, agent, source) -> dict:
    """一次听：左右耳各自的幅度、到达时间差、有没有被挡。

    幅度按 1/(1+r) 衰减；被实体挡住再乘 0.35（闷）。
    时间差 = (右耳距离 - 左耳距离) / 声速。
    """
    (lx, lz), (rx, rz) = ear_positions(agent)
    def amp(p, q):
        d = math.hypot(p[0] - q[0], p[1] - q[2])
        v = 1.0 / (1.0 + d)
        if occluded(world, p, (q[0], q[2])):
            v *= 0.35
        return v, d
    la, ld = amp((lx, lz), source)
    ra, rd = amp((rx, rz), source)
    itd_ms = (rd - ld) / SOUND_SPEED * 1000.0
    return {"left": la, "right": ra, "itd_ms": itd_ms,
            "blocked": occluded(world, ((lx + rx) / 2, (lz + rz) / 2),
                                (source[0], source[2]))}


class TwoAgents:
    """两个主体：各自一套 Ard，只有面对面靠近时才能交换字节。"""

    def __init__(self, a, b):
        self.a = a
        self.b = b
        self.sent = 0
        self.received = 0

    def can_talk(self) -> bool:
        d = math.hypot(float(self.a.pos[0]) - float(self.b.pos[0]),
                       float(self.a.pos[1]) - float(self.b.pos[1]))
        if d > 2.0:
            return False
        # 观察者朝着说话的人，才算"面对面"
        fx, fz = math.sin(self.a.yaw), math.cos(self.a.yaw)
        vx = float(self.b.pos[0]) - float(self.a.pos[0])
        vz = float(self.b.pos[1]) - float(self.a.pos[1])
        return (vx * fx + vz * fz) / (d + 1e-9) > 0.5

    def exchange(self, jb, ja, payload: bytes, t: int) -> None:
        if not self.can_talk():
            return
        jb.record.add("report_sent", f"t{t}", t, value=payload.hex())
        ja.record.add("report_recv", f"t{t}", t, value=payload.hex())
        self.sent += 1


def localize_sound(world: World2, agent, source) -> dict:
    """从一次听里推出声源的位置估计。

    方向：时间差的符号（左/右）——只有左右，前后分不开
    距离：幅度反推 1/(1+d)
    """
    h = hear(world, agent, source)
    amp = (h["left"] + h["right"]) / 2.0
    d = max(0.0, 1.0 / max(amp, 1e-6) - 1.0)
    rx, rz = math.cos(agent.yaw), -math.sin(agent.yaw)   # 右向
    sign = 1.0 if h["itd_ms"] < 0 else (-1.0 if h["itd_ms"] > 0 else 0.0)
    if sign == 0.0:
        fx, fz = math.sin(agent.yaw), math.cos(agent.yaw)
        x = float(agent.pos[0]) + fx * d
        z = float(agent.pos[1]) + fz * d
    else:
        x = float(agent.pos[0]) + rx * d * sign
        z = float(agent.pos[1]) + rz * d * sign
    return {"x": x, "z": z, "dist": d, "itd": h["itd_ms"],
            "blocked": h["blocked"], "side": "左" if h["itd_ms"] > 0 else
            ("右" if h["itd_ms"] < 0 else "正前")}


def _sin_bearing(world: World2, agent, source, yaw: float) -> float:
    """在一个朝向下测到的 sin(相对方位)。"""
    save = agent.yaw
    agent.yaw = yaw
    h = hear(world, agent, source)
    agent.yaw = save
    # 左为正的惯例要和 atan2(dx, dz) 一致：左边是负角，所以取负号
    s = -h["itd_ms"] * 1e-3 * SOUND_SPEED / (2 * EAR_SPAN)
    return max(-1.0, min(1.0, s))


def bearing_2pos(world: World2, agent, source, delta=0.7, step=1.0) -> float:
    """两个朝向测两次，解开前后模糊。返回世界坐标系下的方位角。

    单靠时间差只有一个锥面：φ 和 π−φ 给出同一个 sin。
    转一个角度再测一次，两者分开。
    """
    s1 = _sin_bearing(world, agent, source, float(agent.yaw))
    s2 = _sin_bearing(world, agent, source, float(agent.yaw) + delta)
    best = (1e9, 0.0)
    n = int(180.0 / step)
    for k in range(-n, n + 1):
        phi = math.radians(k * step)
        e = (math.sin(phi) - s1) ** 2 + (math.sin(phi - delta) - s2) ** 2
        if e < best[0]:
            best = (e, phi)
    return float(agent.yaw) + best[1]


def localize_sound2(world: World2, agent, source) -> dict:
    """两位置法定位：方位解开前后模糊，距离仍从响度反推。"""
    h = hear(world, agent, source)
    amp = (h["left"] + h["right"]) / 2.0
    d = max(0.05, 1.0 / max(amp, 1e-6) - 1.0)
    phi = bearing_2pos(world, agent, source)
    x = float(agent.pos[0]) + math.sin(phi) * d
    z = float(agent.pos[1]) + math.cos(phi) * d
    return {"x": x, "z": z, "dist": d, "bearing": math.degrees(phi)}


# ---------------------------------------------------------------- 多声源（V3.14）
class Source:
    """一个声源：位置、频率、强度。频率不同才能分开。"""

    def __init__(self, pos, freq=440.0, amp=1.0):
        self.pos = np.array(pos, dtype=float)
        self.freq = float(freq)
        self.amp = float(amp)


def _arrival(world: World2, ear, src, t: float) -> float:
    """到一只耳的波形值（带传播延迟与遮挡衰减）。"""
    d = math.hypot(ear[0] - float(src.pos[0]), ear[1] - float(src.pos[2]))
    delay = d / SOUND_SPEED
    a = src.amp / (1.0 + d)
    if occluded(world, ear, (float(src.pos[0]), float(src.pos[2]))):
        a *= 0.35
    return a * math.sin(2 * math.pi * src.freq * (t - delay))


def synthesize(world: World2, agent, sources, dur=0.06, rate=8000,
               yaw: float | None = None, t0: float = 0.0):
    """两耳各录一段：所有声源叠加（向量化，窗口可长）。"""
    save = agent.yaw
    if yaw is not None:
        agent.yaw = yaw
    (lx, lz), (rx, rz) = ear_positions(agent)
    agent.yaw = save
    n = int(dur * rate)
    t = np.arange(n) / rate + t0
    left = np.zeros(n)
    right = np.zeros(n)
    for src in sources:
        sx, sz = float(src.pos[0]), float(src.pos[2])
        for ear, out in (((lx, lz), left), ((rx, rz), right)):
            d = math.hypot(ear[0] - sx, ear[1] - sz)
            a = src.amp / (1.0 + d)
            if occluded(world, ear, (sx, sz)):
                a *= 0.35
            out += a * np.sin(2 * math.pi * src.freq * (t - d / SOUND_SPEED))
    return left, right


def peaks(sig: np.ndarray, rate: int, k: int = 6):
    """频谱里的局部极大值：不设阈值，只看"比左右邻居都高"。"""
    spec = np.abs(np.fft.rfft(sig))
    freqs = np.fft.rfftfreq(len(sig), 1.0 / rate)
    out = []
    for i in range(1, len(spec) - 1):
        if spec[i] > spec[i - 1] and spec[i] >= spec[i + 1] and spec[i] > 0:
            out.append((float(freqs[i]), float(spec[i])))
    out.sort(key=lambda p: -p[1])
    return out[:k], freqs


def tone_at(sig: np.ndarray, rate: int, f: float):
    """在频率 f 上做一次单点 DFT，返回 (幅度, 相位)。"""
    n = np.arange(len(sig))
    z = np.sum(sig * np.exp(-2j * math.pi * f * n / rate))
    return float(abs(z)), float(np.angle(z))


def itd_of(world: World2, agent, sources, f: float, rate: int = 8000,
           dur: float = 0.32) -> float:
    """某个频率上的到达时间差（秒），正数表示左耳先到。"""
    left, right = synthesize(world, agent, sources, dur=dur, rate=rate)
    _, pl = tone_at(left, rate, f)
    _, pr = tone_at(right, rate, f)
    dphi = pl - pr
    while dphi > math.pi:
        dphi -= 2 * math.pi
    while dphi < -math.pi:
        dphi += 2 * math.pi
    return dphi / (2 * math.pi * f)


def bearing_of_freq(world: World2, agent, sources, f: float,
                    delta: float = 0.7, rate: int = 8000,
                    step: float = 1.0, dur: float = 0.32) -> float:
    """对某个频率做两位置测向。返回世界坐标方位角（弧度）。"""
    def s_at(yaw):
        itd = itd_of(world, agent, sources, f, rate, dur)
        # 与 hear 的符号约定一致：左边为负角
        return max(-1.0, min(1.0, -itd * SOUND_SPEED / (2 * EAR_SPAN)))
    s1 = s_at(float(agent.yaw))
    save = agent.yaw
    agent.yaw = float(agent.yaw) + delta
    s2 = s_at(float(agent.yaw))
    agent.yaw = save
    best = (1e9, 0.0)
    n = int(180.0 / step)
    for k in range(-n, n + 1):
        phi = math.radians(k * step)
        e = (math.sin(phi) - s1) ** 2 + (math.sin(phi - delta) - s2) ** 2
        if e < best[0]:
            best = (e, phi)
    return float(agent.yaw) + best[1]


def range_pair(world: World2, agent, s_lo, s_hi, rate: int = 8000,
               dur: float = 0.32) -> float:
    """双频测距：两个相近频率的相位差 → 距离（厘米级）。

    φ(f) = -2π f d / c + φ0
    两个频率相减，φ0 抵消，只剩 (f2-f1) 的相位差。
    无模糊范围 = c / (f2-f1)，取 15 Hz 时约 22.9 米，够一个房间。
    """
    left, right = synthesize(world, agent, [s_lo, s_hi], dur=dur, rate=rate)
    _, p1 = tone_at(left, rate, s_lo.freq)
    _, p2 = tone_at(left, rate, s_hi.freq)
    dphi = p2 - p1
    _, q1 = tone_at(right, rate, s_lo.freq)
    _, q2 = tone_at(right, rate, s_hi.freq)
    dphi_r = q2 - q1
    df = s_hi.freq - s_lo.freq
    span = SOUND_SPEED / df

    def one(ph):
        d = (-ph / (2 * math.pi * df)) * SOUND_SPEED
        while d < 0:
            d += span
        while d > span:
            d -= span
        return d

    # 两耳各自展开再平均，不能把两个卷绕过的相位直接相加
    return (one(dphi) + one(dphi_r)) / 2.0


def fit_tone(sig, rate: int, f0: float, span: float = 4.0,
             step: float = 0.05):
    """最小二乘拟合一个正弦：频率、幅度、相位。

    不要求频率落在 DFT 的整数 bin 上，也不需要挑窗口长度。
    """
    n = np.arange(len(sig))
    fs = np.arange(f0 - span, f0 + span + step, step)
    e = np.exp(-2j * np.pi * np.outer(fs, n) / rate)
    mag = np.abs(e @ sig)
    f = float(fs[int(np.argmax(mag))])
    s = np.sin(2 * np.pi * f * n / rate)
    c = np.cos(2 * np.pi * f * n / rate)
    a = np.stack([s, c], axis=1)
    coef, *_ = np.linalg.lstsq(a, sig, rcond=None)
    amp = float(np.hypot(coef[0], coef[1]))
    phase = float(np.arctan2(coef[1], coef[0]))
    return f, amp, phase


def range_pair_ls(world: World2, agent, s_lo, s_hi, rate: int = 8000,
                  dur: float = 0.32) -> float:
    """双频测距（最小二乘版）：不依赖 bin，也不依赖窗口长度是某个定值。"""
    left, right = synthesize(world, agent, [s_lo, s_hi], dur=dur, rate=rate)
    df = s_hi.freq - s_lo.freq
    span = SOUND_SPEED / df

    def one(sig):
        _, _, p1 = fit_tone(sig, rate, s_lo.freq)
        _, _, p2 = fit_tone(sig, rate, s_hi.freq)
        dphi = p2 - p1
        while dphi > math.pi:
            dphi -= 2 * math.pi
        while dphi < -math.pi:
            dphi += 2 * math.pi
        d = (-dphi / (2 * math.pi * df)) * SOUND_SPEED
        while d < 0:
            d += span
        while d > span:
            d -= span
        return d

    return (one(left) + one(right)) / 2.0


def triangulate(p1, b1, p2, b2) -> tuple | None:
    """两条射线的交点：给出距离，不靠幅度、不靠相位差。

    p 是走过的位置（靠里程计，不用真值），b 是世界坐标方位角。
    """
    x1, z1 = p1
    x2, z2 = p2
    u1 = (math.sin(b1), math.cos(b1))
    u2 = (math.sin(b2), math.cos(b2))
    den = u1[0] * u2[1] - u1[1] * u2[0]
    if abs(den) < 1e-9:
        return None
    dx, dz = x2 - x1, z2 - z1
    t1 = (dx * u2[1] - dz * u2[0]) / den
    return (x1 + u1[0] * t1, z1 + u1[1] * t1)


def _phase_at(sig, rate: int, f: float) -> float:
    n = np.arange(len(sig))
    s = np.sin(2 * np.pi * f * n / rate)
    c = np.cos(2 * np.pi * f * n / rate)
    a = np.stack([s, c], axis=1)
    coef, *_ = np.linalg.lstsq(a, sig, rcond=None)
    return float(np.arctan2(coef[1], coef[0]))


def itd_fit(world: World2, agent, sources, f0: float, dur: float = 0.12,
            rate: int = 8000) -> float:
    """最小二乘测时间差：先在左耳定出频率，再用同一个频率量两耳相位。"""
    left, right = synthesize(world, agent, sources, dur=dur, rate=rate)
    f, _, _ = fit_tone(left, rate, f0)
    pl = _phase_at(left, rate, f)
    pr = _phase_at(right, rate, f)
    d = pl - pr
    while d > math.pi:
        d -= 2 * math.pi
    while d < -math.pi:
        d += 2 * math.pi
    return d / (2 * math.pi * f)


def bearing_fit(world: World2, agent, sources, f0: float, delta: float = 0.7,
                step: float = 0.1, dur: float = 0.12, rate: int = 8000) -> float:
    def s_at(yaw):
        itd = itd_fit(world, agent, sources, f0, dur, rate)
        return max(-1.0, min(1.0, -itd * SOUND_SPEED / (2 * EAR_SPAN)))
    s1 = s_at(float(agent.yaw))
    save = agent.yaw
    agent.yaw = float(agent.yaw) + delta
    s2 = s_at(float(agent.yaw))
    agent.yaw = save
    best = (1e9, 0.0)
    n = int(180.0 / step)
    for k in range(-n, n + 1):
        phi = math.radians(k * step)
        e = (math.sin(phi) - s1) ** 2 + (math.sin(phi - delta) - s2) ** 2
        if e < best[0]:
            best = (e, phi)
    return float(agent.yaw) + best[1]


def auto_window(world: World2, agent, sources, rate: int = 8000,
                probe: float = 0.10, periods: float = 60.0) -> float:
    """观察窗口不写死：先从一段短探测里量出最近的频率间隔 Δf，再取 T = 60/Δf。

    probe 只是用来"看一眼有哪些音"，不参与最终测量。
    """
    left, _ = synthesize(world, agent, sources, dur=probe, rate=rate)
    pk, _ = peaks(left, rate, k=8)
    fs = sorted(f for f, _m in pk)
    df = min((b - a for a, b in zip(fs, fs[1:])), default=0.0)
    if df <= 0:
        return 0.32
    return periods / df


def window_converge(world: World2, agent, sources, f0: float,
                    tol_deg: float = 0.1, t0: float = 0.05,
                    t_max: float = 4.0, step: float = 0.1,
                    rate: int = 8000):
    """让窗口自己加到"估计不再变"为止。

    容差 tol_deg 是显式引入的判据：两次估计差小于它，就认为收敛。
    返回 (窗口长度, 该窗口下的方位)。
    """
    def est(t):
        return bearing_fit(world, agent, sources, f0, step=step, dur=t,
                           rate=rate)

    t = t0
    prev = est(t)
    while t < t_max:
        t2 = min(t * 2.0, t_max)
        cur = est(t2)
        d = abs((math.degrees(cur) - math.degrees(prev) + 180) % 360 - 180)
        if d < tol_deg:
            return t2, cur, True
        t, prev = t2, cur
    # 到上限还没收敛：不猜，明说
    return t_max, prev, False


def window_by_record(world: World2, agent, sources, f0: float,
                     quantum_deg: float = 1.0, t0: float = 0.05,
                     t_max: float = 4.0, step: float = 0.1,
                     rate: int = 8000):
    """不用容差：窗口翻倍后，量出来的记录还是不是同一条。

    记录 = 方位量化到 quantum_deg 后的整数。
    字节完全相同就停；一直不同就报没收敛。
    """
    def rec(t):
        b = bearing_fit(world, agent, sources, f0, step=step, dur=t, rate=rate)
        deg = math.degrees(b) % 360.0
        return int(round(deg / quantum_deg)) % int(round(360.0 / quantum_deg)), b

    t = t0
    prev, _b = rec(t)
    while t < t_max:
        t2 = min(t * 2.0, t_max)
        cur, b = rec(t2)
        if cur == prev:
            return t2, b, True
        t, prev = t2, cur
    return t_max, b, False


def window_by_resolution(world: World2, agent, sources, f0: float,
                         t0: float = 0.05, t_max: float = 4.0,
                         step: float = 0.1, rate: int = 8000):
    """不用手选容差：容差换成这次测量自己的分辨率极限。

    一个 T 秒的窗口，相位分辨率约 1/(2π f T) 弧度。
    两次翻倍后的估计差小于这个极限，就说明已经到分辨率底，再听也没用。
    """
    def est(t):
        return bearing_fit(world, agent, sources, f0, step=step, dur=t, rate=rate)

    t = t0
    prev = est(t)
    while t < t_max:
        t2 = min(t * 2.0, t_max)
        cur = est(t2)
        dtheta = abs((math.degrees(cur) - math.degrees(prev) + 180) % 360 - 180)
        lim = math.degrees(1.0 / (2 * math.pi * f0 * t2))
        if dtheta < lim:
            return t2, cur, True
        t, prev = t2, cur
    return t_max, prev, False


def action_of(bearing_deg: float, half_center: float = 20.0) -> int:
    """把方位变成一个动作：0 左转 / 1 不动 / 2 右转。"""
    b = (bearing_deg + 180.0) % 360.0 - 180.0
    if b < -half_center:
        return 0
    if b > half_center:
        return 2
    return 1


def listen_until_action(world: World2, agent, sources, f0: float,
                        t0: float = 0.05, t_max: float = 4.0,
                        step: float = 0.1, rate: int = 8000):
    """不用容差：听到"该做什么"不再变为止。"""
    def act(t):
        b = bearing_fit(world, agent, sources, f0, step=step, dur=t, rate=rate)
        rel = (math.degrees(b) - math.degrees(agent.yaw) + 180) % 360 - 180
        return action_of(rel), b

    t = t0
    prev, _ = act(t)
    while t < t_max:
        t2 = min(t * 2.0, t_max)
        cur, b = act(t2)
        if cur == prev:
            return t2, prev, b, True
        t, prev = t2, cur
    return t_max, prev, b, False


def settle_or_gap(world: World2, agent, sources, f0: float,
                  max_turns: int = 8, rate: int = 8000):
    """听到动作稳定就停；转来转去稳定不下来，就记缺口。

    不需要任何测量容差：判据是"动作还变不变"。
    """
    still = 0
    for k in range(max_turns):
        _T, act, b, ok = listen_until_action(world, agent, sources, f0,
                                             rate=rate)
        if act == 1:
            still += 1
            if still >= 2:
                return {"settled": True, "bearing": b, "turns": k + 1}
        else:
            still = 0
            agent.yaw = b
            agent.step(0.05, 0.0, 0.0, world)
            world.step(0.05, agent.pos, agent.contacts)
    return {"settled": False, "bearing": None, "turns": max_turns}


def visual_objects(world: World2, agent, w: int = 128, h: int = 96,
                   fov: float = 1.4, t: float = 0.0) -> list[float]:
    """画面里的亮块方向（视觉通道）。"""
    frame = render(world, (float(agent.pos[0]), float(agent.pos[1])),
                   float(agent.yaw), 0.0, w, h, fov, t=t)
    img = np.frombuffer(frame, dtype=np.uint8).reshape(h, w)
    col = (img > 150).sum(axis=0)
    xs = np.where(col > 3)[0]
    if len(xs) == 0:
        return []
    groups, cur = [], [xs[0]]
    for x in xs[1:]:
        if x - cur[-1] <= 2:
            cur.append(x)
        else:
            groups.append(cur)
            cur = [x]
    groups.append(cur)
    return [float(agent.yaw) + (sum(g) / len(g) - w / 2) / w * fov
            for g in groups]


def settle_or_gap_look(world: World2, agent, sources, f0: float,
                       max_turns: int = 8, rate: int = 8000,
                       fov: float = 1.4):
    """动作不动时，不再数"第二次"，而是立刻用视觉核对。"""
    for k in range(max_turns):
        _T, act, b, ok = listen_until_action(world, agent, sources, f0,
                                             rate=rate)
        if act == 1:
            vis = visual_objects(world, agent, fov=fov)
            # 判据用视觉自己的分辨率：一个像素（不是半个视野）
            pix = fov / 128.0
            near = [v for v in vis
                    if abs(math.degrees(v - b)) < math.degrees(3 * pix)]
            if near:
                return {"settled": True, "bearing": b, "turns": k + 1,
                        "bound": True}
            return {"settled": False, "bearing": b, "turns": k + 1,
                    "bound": False, "reason": "看到了方向，但没有东西"}
        agent.yaw = b
        agent.step(0.05, 0.0, 0.0, world)
        world.step(0.05, agent.pos, agent.contacts)
    return {"settled": False, "bearing": None, "turns": max_turns,
            "bound": False, "reason": "一直没对准"}


# ---------------------------------------------------------------- 彩色渲染（V3.14）
FLOOR_A = (214, 200, 172)
FLOOR_B = (122, 114, 100)
CEIL_C = (70, 72, 80)
WALL_X = (150, 144, 132)
WALL_Z = (168, 160, 148)
SOLID_PAL = [(212, 92, 80), (96, 162, 112), (98, 132, 202), (204, 164, 84)]
MOV_C = (236, 152, 60)
LEAF_C = (112, 190, 90)
AGENT_C = (70, 96, 186)


def _tone(c, f):
    return (max(0, min(255, int(c[0] * f))),
            max(0, min(255, int(c[1] * f))),
            max(0, min(255, int(c[2] * f))))


def hit_rgb(world: World2, o, d, t: float = 0.0):
    """和 hit 一样，但返回颜色。"""
    best_t, col = 1e9, (0, 0, 0)
    if d[1] < -1e-6:
        tt = -o[1] / d[1]
        if 0 < tt < best_t:
            p = o + d * tt
            if abs(p[0]) <= ROOM and abs(p[2]) <= ROOM:
                if world.plain:
                    best_t, col = tt, _tone(FLOOR_A, 0.30)
                else:
                    check = (int(math.floor(p[0])) + int(math.floor(p[2]))) % 2
                    best_t, col = tt, _tone(FLOOR_A if check else FLOOR_B, 0.95)
    if d[1] > 1e-6:
        tt = (CEIL - o[1]) / d[1]
        if 0 < tt < best_t:
            p = o + d * tt
            if abs(p[0]) <= ROOM and abs(p[2]) <= ROOM:
                best_t, col = tt, _tone(CEIL_C, 1.0)
    for axis, sign in ((0, 1), (0, -1), (2, 1), (2, -1)):
        if abs(d[axis]) < 1e-6:
            continue
        tt = (sign * ROOM - o[axis]) / d[axis]
        if 0 < tt < best_t:
            p = o + d * tt
            if axis == 0 and abs(p[2]) <= ROOM and 0 <= p[1] <= CEIL:
                best_t, col = tt, _tone(WALL_X, 1.0)
            elif axis == 2 and abs(p[0]) <= ROOM and 0 <= p[1] <= CEIL:
                best_t, col = tt, _tone(WALL_Z, 1.0)
    for si, (c, r) in enumerate(world.solids):
        oc = o - c
        b = float(np.dot(oc, d))
        disc = b * b - (float(np.dot(oc, oc)) - r * r)
        if disc <= 0:
            continue
        tt = -b - math.sqrt(disc)
        if 0 < tt < best_t:
            p = o + d * tt
            n = (p - c) / r
            lam = max(0.0, float(np.dot(n, LIGHT)))
            f = 1.15 * (0.55 + 0.75 * lam)
            if si in world.vibrators:
                f *= 1.0 + 0.30 * math.sin(
                    2 * math.pi * world.vibrators[si] * t)
            pal = world.solid_colors.get(si, SOLID_PAL[si % len(SOLID_PAL)])
            best_t, col = tt, _tone(pal, f)
    for m in world.movers:
        oc = o - m.pos
        b = float(np.dot(oc, d))
        disc = b * b - (float(np.dot(oc, oc)) - m.r * m.r)
        if disc > 0:
            tt = -b - math.sqrt(disc)
            if 0 < tt < best_t:
                best_t, col = tt, _tone(MOV_C, 1.0)
    for pos, radius, shade_v in world.drawn:
        oc = o - pos
        b = float(np.dot(oc, d))
        disc = b * b - (float(np.dot(oc, oc)) - radius * radius)
        if disc > 0:
            tt = -b - math.sqrt(disc)
            if 0 < tt < best_t:
                best_t, col = tt, _tone(AGENT_C, 1.0 + shade_v)
    for leaf in world.leaves:
        oc = o - leaf.pos
        b = float(np.dot(oc, d))
        disc = b * b - (float(np.dot(oc, oc)) - leaf.r ** 2)
        if disc <= 0:
            continue
        tt = -b - math.sqrt(disc)
        if 0 < tt < best_t:
            best_t, col = tt, _tone(LEAF_C, 1.15)
    return best_t, col


def render_rgb(world: World2, pos, yaw: float, pitch: float = 0.0,
               w: int = 192, h: int = 144, fov: float = FOV,
               t: float = 0.0) -> bytes:
    """彩色画面：w×h×3 字节。"""
    o = np.array([pos[0], EYE, pos[1]])
    fwd = np.array([math.sin(yaw), 0.0, math.cos(yaw)])
    right = np.array([math.cos(yaw), 0.0, -math.sin(yaw)])
    up = np.array([0.0, 1.0, 0.0])
    out = bytearray(w * h * 3)
    fog = 0.04 if world.plain else 0.12
    for j in range(h):
        sv = (0.5 - j / h) * 2 * (fov * h / w)
        for i in range(w):
            u = (i / w - 0.5) * 2 * fov
            d = fwd + right * u + up * (sv + pitch)
            d = d / np.linalg.norm(d)
            tt, col = hit_rgb(world, o, d, t)
            if tt >= 1e8:
                c = (0, 0, 0)
            else:
                f = 1.0 / (1 + tt * fog)
                c = (int(col[0] * f), int(col[1] * f), int(col[2] * f))
            k = (j * w + i) * 3
            out[k] = c[0]
            out[k + 1] = c[1]
            out[k + 2] = c[2]
    return bytes(out)


def to_luma(rgb: bytes, w: int, h: int) -> bytes:
    """彩色 → 灰度，给判定层用。"""
    out = bytearray(w * h)
    for i in range(w * h):
        r, g, b = rgb[3 * i], rgb[3 * i + 1], rgb[3 * i + 2]
        out[i] = int(0.299 * r + 0.587 * g + 0.114 * b)
    return bytes(out)
