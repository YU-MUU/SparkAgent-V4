"""检验引擎：不查表，做动作、记观察、按规格读结论。

核心只认 label。label 该做什么、看什么、怎么读，全在 Body/lexicon.SPEC 里。
"""
from __future__ import annotations

import math

import numpy as np

from Body import lexicon as lx
from test_actions4 import block_flow, ego_robust, frame_of
from world_v2 import Sensors, render

DT = 0.05
W, H = 32, 24


def _frame(w, a):
    return render(w, (float(a.pos[0]), float(a.pos[1])), float(a.yaw), 0.0, W, H, 1.0)


def _circ_mean(angs):
    if not angs:
        return 0.0
    x = sum(math.cos(math.radians(a)) for a in angs)
    y = sum(math.sin(math.radians(a)) for a in angs)
    return math.degrees(math.atan2(y, x))


def observe(world, agent, action: str, ticks: int = 20) -> dict:
    """执行一个动作，记下通道的观察，包括压力的方向和自身的位移方向。"""
    motion = center = tail = pressed = 0
    press_dirs = []
    ego_dirs = []
    slip = 0
    signs_pos = signs_neg = False
    prev = frame_of(world, agent)
    for i in range(ticks):
        cmd = 1.0 if action == "fwd" else 0.0
        agent.step(DT, 0.0, cmd, world)
        world.step(DT, agent.pos, agent.contacts)
        cur = frame_of(world, agent)
        diff = np.abs(cur - prev)
        if float(diff.mean()) > 0.5:
            motion += 1
        h, w = diff.shape
        dc = float(diff[h // 4: 3 * h // 4, w // 4: 3 * w // 4].mean())
        if dc > 0.5:
            center += 1
            if i >= ticks - 5:
                tail += 1
        try:
            tx, e = ego_robust(block_flow(prev, cur))
            ego_dirs.append(math.degrees(math.atan2(tx, e * 32.0)))
            if e > 0:
                signs_pos = True
            elif e < 0:
                signs_neg = True
        except Exception:
            pass
        if getattr(agent, "contact_slip", 0.0) > 1e-9:
            slip += 1
        touch = Sensors.touch(agent, world)
        if any(touch.values()):
            pressed += 1
            for k, ang in (("front", 0.0), ("right", 90.0),
                           ("back", 180.0), ("left", -90.0)):
                if touch[k] > 0:
                    press_dirs.append(ang)
        prev = cur
    return {"motion": motion, "center": center, "tail": tail, "ticks": ticks,
            "pressed": pressed, "slip": slip,
            "p_ang": _circ_mean(press_dirs),
            "m_ang": _circ_mean(ego_dirs),
            "signs": 3 if (signs_pos and signs_neg) else
                     (1 if (signs_pos or signs_neg) else 0)}


def test_property(world, agent, label: str, ticks: int = 20) -> dict:
    """跑一次检验：按 label 的规格做动作、看通道、读结论。"""
    spec = lx.SPEC[label]
    obs = observe(world, agent, spec["action"], ticks)
    value = bool(spec["pred"](obs))
    return {"label": label, "action": spec["action"], "obs": obs, "value": value}


def interaction_signature(obs: dict) -> str:
    """交互结果的名字：由符号位组成，不由我们命名。

    只看"有没有"：贴着没有、接触点在不在滑、画面在不在动、方向同不同侧。
    """
    bits = (1 if obs["pressed"] > 0 else 0,
            1 if obs["slip"] > 0 else 0,
            1 if obs["motion"] > 0 else 0,
            1 if _same_side(obs["m_ang"], obs["p_ang"]) else 0)
    import hashlib
    return "I_" + hashlib.sha1(repr(bits).encode()).hexdigest()[:10]


def _same_side(a, b):
    import math
    return math.cos(math.radians(a - b)) > 0


def select_channels(obs_by_thing: dict[str, dict]) -> list[str]:
    """哪几个观察量在几个东西之间取过不同的值——由数据选，不由我们选。

    只做相等比较：某个量在这几个东西上的取值不全都相同，就算有区分力。
    """
    if len(obs_by_thing) < 2:
        return []
    keys = set(next(iter(obs_by_thing.values())).keys())
    out = []
    for k in sorted(keys):
        vals = {round(float(o[k]), 6) for o in obs_by_thing.values()}
        if len(vals) > 1:
            out.append(k)
    return out


def signature_over(obs: dict, channels: list[str]) -> str:
    """用给定通道的值拼一个签名（只取符号，避免精度问题）。"""
    import hashlib
    bits = tuple(1 if float(obs[c]) > 0 else 0 for c in channels)
    return "I_" + hashlib.sha1(repr((tuple(channels), bits)).encode()).hexdigest()[:10]


def select_stable_channels(obs_reps: dict[str, list[dict]]) -> list[str]:
    """一个量要同时满足两件事，才算有区分力：

        同一个东西重复观测 → 值不变（稳定）
        不同东西之间       → 值不全相同（区分）
    """
    if len(obs_reps) < 2:
        return []
    keys = set(next(iter(obs_reps.values()))[0].keys())
    out = []
    for k in sorted(keys):
        stable = True
        for reps in obs_reps.values():
            vals = {round(float(o[k]), 6) for o in reps}
            if len(vals) > 1:
                stable = False
                break
        if not stable:
            continue
        across = {round(float(reps[0][k]), 6) for reps in obs_reps.values()}
        if len(across) > 1:
            out.append(k)
    return out


# ---------------------------------------------------------------- 传感器即通道
def sensor_vision(prev, cur, world, agent) -> dict:
    """视觉给出的量。"""
    diff = np.abs(cur - prev)
    h, w = diff.shape
    return {
        "v.motion": 1.0 if float(diff.mean()) > 0.5 else 0.0,
        "v.center": 1.0 if float(diff[h // 4: 3 * h // 4,
                                       w // 4: 3 * w // 4].mean()) > 0.5 else 0.0,
    }


def sensor_touch(world, agent) -> dict:
    """触觉给出的量。"""
    touch = Sensors.touch(agent, world)
    pressed = 1.0 if any(touch.values()) else 0.0
    slip = 1.0 if getattr(agent, "contact_slip", 0.0) > 1e-9 else 0.0
    ang = 0.0
    if pressed:
        for k, a in (("front", 0.0), ("right", 90.0), ("back", 180.0), ("left", -90.0)):
            if touch[k] > 0:
                ang = a if ang == 0.0 else ang
    return {"t.pressed": pressed, "t.slip": slip, "t.angle": ang}


def sensor_audio(world, agent) -> dict:
    """听觉给出的量（这里只用一个标量声级，不依赖具体声源）。"""
    return {"a.level": float(Sensors.sound(agent, world))}


SENSOR_SET = {
    "vision": sensor_vision,
    "touch": sensor_touch,
    "audio": sensor_audio,
}


def observe_with(world, agent, action: str, ticks: int, sensors: list[str]) -> dict:
    """只接给定的几路传感器；返回的通道就是这些传感器给的通道。"""
    acc: dict[str, list[float]] = {}
    prev = frame_of(world, agent)
    for _ in range(ticks):
        cmd = 1.0 if action == "fwd" else 0.0
        agent.step(DT, 0.0, cmd, world)
        world.step(DT, agent.pos, agent.contacts)
        cur = frame_of(world, agent)
        for name in sensors:
            if name == "vision":
                part = sensor_vision(prev, cur, world, agent)
            elif name == "touch":
                part = sensor_touch(world, agent)
            else:
                part = sensor_audio(world, agent)
            for k, v in part.items():
                acc.setdefault(k, []).append(float(v))
        prev = cur
    # 每个通道取它在整段里的"有过"与"平均值"两个符号
    out = {}
    for k, vs in acc.items():
        out[k] = 1.0 if max(vs) > 0 else 0.0
        out[k + ".mean"] = sum(vs) / len(vs)
    return out


def sensor_color(world, agent, w: int = 96, h: int = 72) -> dict:
    """彩色视觉：画面中央一块的平均 R/G/B。"""
    from world_v2 import render_rgb
    rgb = render_rgb(world, (float(agent.pos[0]), float(agent.pos[1])),
                     float(agent.yaw), 0.0, w, h, 1.0)
    a = np.frombuffer(rgb, dtype=np.uint8).reshape(h, w, 3).astype(float)
    patch = a[h // 3: 2 * h // 3, w // 3: 2 * w // 3]
    m = patch.reshape(-1, 3).mean(axis=0)
    return {"c.r": round(float(m[0]), 1),
            "c.g": round(float(m[1]), 1),
            "c.b": round(float(m[2]), 1)}


SENSOR_SET["color"] = sensor_color


def sensor_gray(world, agent, w: int = 96, h: int = 72) -> dict:
    """灰度视觉：只给一个亮度。"""
    from world_v2 import render
    g = np.frombuffer(render(world, (float(agent.pos[0]), float(agent.pos[1])),
                             float(agent.yaw), 0.0, w, h, 1.0),
                      dtype=np.uint8).astype(float).reshape(h, w)
    patch = g[h // 3: 2 * h // 3, w // 3: 2 * w // 3]
    return {"g.level": round(float(patch.mean()), 1)}


SENSOR_SET["gray"] = sensor_gray


def record_changes(j, prev: dict, cur: dict, pos, t: int) -> list[str]:
    """哪个通道的值变了，就记一条事件；种类由"通道 + 新值"的哈希决定。

    没有人给这些事件起名字。
    """
    import hashlib
    out = []
    for k in cur:
        if k not in prev or prev[k] != cur[k]:
            lab = "E_" + hashlib.sha1(
                repr((k, round(float(cur[k]), 2))).encode()).hexdigest()[:10]
            j.record.add(lab, f"{t}:{k}", t, value=pos)
            out.append(lab)
    return out


# ---------------------------------------------------------------- 符号化：用传感器自己的格子
# 每种传感器的输出有自己的量化单位；没有单位的（连续量）不能当"种类"。
GRID = {
    "v.luma": 1.0,        # 8 bit 灰度，一格是 1
    "v.changed": 1.0,     # 变了的像素个数，一格是 1 个像素
    "c.r": 1.0,           # 8 bit 颜色
    "c.g": 1.0,
    "c.b": 1.0,
    "t.pressed": 1.0,     # 0/1
    "t.slip": 1.0,
    # a.level 没有原生格子：连续量，不参与种类
}


def symbolize(channel: str, value: float):
    """把读数压成整数记号；没有格子就返回 None。"""
    g = GRID.get(channel)
    if g is None:
        return None
    return int(round(float(value) / g))


def sensor_gray_int(world, agent, w: int = 96, h: int = 72) -> dict:
    from world_v2 import render
    g = np.frombuffer(render(world, (float(agent.pos[0]), float(agent.pos[1])),
                             float(agent.yaw), 0.0, w, h, 1.0),
                      dtype=np.uint8).reshape(h, w).astype(float)
    patch = g[h // 3: 2 * h // 3, w // 3: 2 * w // 3]
    return {"v.luma": float(round(patch.mean()))}


def sensor_color_int(world, agent, w: int = 96, h: int = 72) -> dict:
    from world_v2 import render_rgb
    a = np.frombuffer(render_rgb(world, (float(agent.pos[0]), float(agent.pos[1])),
                                 float(agent.yaw), 0.0, w, h, 1.0),
                      dtype=np.uint8).reshape(h, w, 3).astype(float)
    patch = a[h // 3: 2 * h // 3, w // 3: 2 * w // 3].reshape(-1, 3)
    m = patch.mean(axis=0)
    return {"c.r": float(round(m[0])), "c.g": float(round(m[1])),
            "c.b": float(round(m[2]))}


def sensor_motion_int(prev, cur) -> dict:
    """变了的像素个数：整数，一格一个像素。"""
    return {"v.changed": float(np.count_nonzero(prev != cur))}


def sensor_level8(world, agent) -> dict:
    """声级的格子：8 bit ADC，满量程 1.0 对应 255。

    格子是传感器自己的（8 bit），不是我们随手定的。
    """
    v = float(Sensors.sound(agent, world))
    v = max(0.0, min(1.0, v))
    return {"a.level8": float(int(round(v * 255)))}


GRID["a.level8"] = 1.0
