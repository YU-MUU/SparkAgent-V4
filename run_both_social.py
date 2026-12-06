"""两种社会性同时自然发生。

环境：
    三个球，各带一个声源
    球 2 外面有玻璃，要两个人同一拍压才碎
规则：
    每个人只做一件事——走向"听得最响的那个声源"
    摸到球 → 球消失，并"说一句话"（自己的声音也是一段声源，持续 10 拍）
没有任何"要去没被占的""要和人一起压"的指令。

观察三件事：
    一 玻璃被两个人压碎（间接）
    二 球被拿走，后面的人改去别处（间接/痕迹）
    三 有人说话，另一个人因此改了目标（直接，但走的是听觉，不是语义）
"""
from __future__ import annotations

import math

import numpy as np

from world_v2 import Agent, Source, World2, hear

S = [(-2.2, 0.4), (0.0, 0.4), (2.2, 0.4)]
GLASS = (2.2, -0.7)
STARTS = [(-2.0, -2.8), (0.2, -2.6), (2.0, -2.4)]
UTTER_FREQ = 2400.0
UTTER_TICKS = 10


class Sphere:
    def __init__(self, i):
        self.i = i
        self.alive = True
        self.src = Source((S[i][0], 1.0, S[i][1]), 500.0 + 300.0 * i, 1.0)


def choose(agent, spheres, utterances):
    """按听到的响度选目标。"""
    best, bl = None, -1.0
    for sp in spheres:
        if not sp.alive:
            continue
        h = hear(WORLD, agent, tuple(float(v) for v in sp.src.pos))
        loud = (h["left"] + h["right"]) / 2
        if loud > bl:
            bl, best = loud, ("sphere", sp, sp.src.pos)
    for pos, left in utterances:
        if left <= 0:
            continue
        h = hear(WORLD, agent, tuple(float(v) for v in pos))
        loud = (h["left"] + h["right"]) / 2
        if loud > bl:
            bl, best = loud, ("voice", None, pos)
    return best


def main():
    global WORLD
    WORLD = World2()
    WORLD.plain = True
    WORLD.leaves = []
    WORLD.solids = [(np.array([S[i][0], 1.0, S[i][1]]), 0.28) for i in range(3)]
    for ang in (0.0, 2.094, 4.189):
        gx = S[2][0] + 0.9 * math.cos(ang)
        gz = S[2][1] + 0.9 * math.sin(ang)
        WORLD.solids.append((np.array([gx, 1.0, gz]), 0.55))
    WORLD.solid_colors = {i: (200, 60, 50) for i in range(3)}
    spheres = [Sphere(0), Sphere(1), Sphere(2)]
    agents = []
    for st in STARTS:
        a = Agent(st)
        a.yaw = 0.0
        agents.append(a)
    utterances = []          # [(pos, ticks_left)]
    consumed = []
    target_changes_due_to_voice = 0
    target_changes_due_to_consumption = 0
    glass_broken = None
    prev_target = [None] * 3

    for t in range(500):
        presses = set()
        for k, a in enumerate(agents):
            tgt = choose(a, spheres, utterances)
            if tgt is None:
                continue
            kind, sp, pos = tgt
            if prev_target[k] is not None and prev_target[k] != (kind, getattr(sp, "i", None)):
                # 目标变了：判断为什么
                if kind == "voice":
                    target_changes_due_to_voice += 1
                else:
                    target_changes_due_to_consumption += 1
            prev_target[k] = (kind, getattr(sp, "i", None))
            dx, dz = pos[0] - float(a.pos[0]), pos[2] - float(a.pos[1])
            a.yaw = math.atan2(dx, dz)
            a.step(0.05, 0.0, 0.8, WORLD)
            WORLD.step(0.05, a.pos, a.contacts)
            # 玻璃
            for kind_c, i in a.contacts:
                if kind_c == "solid" and i >= 3:
                    presses.add(k)
            # 碰到球就算拿走
            if kind == "sphere" and sp.alive:
                if any(kc == "solid" and i == sp.i for kc, i in a.contacts):
                    sp.alive = False
                    consumed.append((t, sp.i))
                    utterances.append(((S[sp.i][0], 1.0, S[sp.i][1]), UTTER_TICKS))
        if len(presses) >= 2 and glass_broken is None:
            glass_broken = t
            del WORLD.solids[3:6]
        utterances = [(p, n - 1) for p, n in utterances if n - 1 > 0]
        if all(not sp.alive for sp in spheres):
            break

    print(f"玻璃被压碎：第 {glass_broken} 拍")
    print(f"被拿走的球：{consumed}")
    print(f"因听见说话而改目标：{target_changes_due_to_voice} 次")
    print(f"因球被拿走而改目标：{target_changes_due_to_consumption} 次")


if __name__ == "__main__":
    main()
