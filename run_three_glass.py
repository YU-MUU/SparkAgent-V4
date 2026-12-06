"""透明障碍：两个主体同时压住才会碎。

三个主体各自听、各自走向最近的声源。
球 1 外面有一道看不见的玻璃，贴着它的人会被挡住，只能一直压着。
没有人被要求"去和别人一起压"。
看会不会自己出现两个人同时压的那一拍。
"""
from __future__ import annotations

import math

import numpy as np

from world_v2 import Agent, Sensors, Source, World2, localize_sound2

S0 = (-1.4, 0.6)      # 开阔的球
S1 = (1.4, 0.6)       # 玻璃后面的球
GLASS = (1.4, -0.5)   # 玻璃挡在球 1 前面
STARTS = [(-1.2, -2.6), (1.2, -2.8), (2.6, -2.2)]


def run_case(tag, starts, verbose=False):
    w = World2()
    w.plain = True
    w.leaves = []
    w.solids = [(np.array([S0[0], 1.0, S0[1]]), 0.28),
                (np.array([S1[0], 1.0, S1[1]]), 0.28),
                (np.array([GLASS[0], 1.0, GLASS[1]]), 0.55)]
    w.solid_colors = {0: (200, 60, 50), 1: (200, 60, 50)}
    w.vibrators = {0: 5.0, 1: 5.0}
    srcs = [Source((S0[0], 1.0, S0[1]), 600.0, 1.0),
            Source((S1[0], 1.0, S1[1]), 900.0, 1.0)]

    agents = []
    for start in starts:
        a = Agent(start)
        a.yaw = 0.0
        agents.append(a)
    targets = []
    for a in agents:
        est = []
        for s in srcs:
            loc = localize_sound2(w, a, tuple(float(v) for v in s.pos))
            est.append((loc["dist"], loc["x"], loc["z"]))
        targets.append(min(est, key=lambda t: t[0]))

    pressed_by = []
    broke_at = None
    for t in range(400):
        presses = []
        for k, (a, tgt) in enumerate(zip(agents, targets)):
            dx = tgt[1] - float(a.pos[0])
            dz = tgt[2] - float(a.pos[1])
            a.yaw = math.atan2(dx, dz)
            a.step(0.05, 0.0, 0.8, w)
            w.step(0.05, a.pos, a.contacts)
            if not w.solids or len(w.solids) < 3:
                continue
            for kind, i in a.contacts:
                if kind == "solid" and i == 2:
                    presses.append(k)
        if presses:
            pressed_by.append((t, tuple(sorted(set(presses)))))
        if len(set(presses)) >= 2 and broke_at is None:
            broke_at = t
            del w.solids[2]              # 玻璃碎
            print(f"第 {t} 拍：{'、'.join(chr(65+i) for i in set(presses))} "
                  f"同时压在玻璃上 → 碎了")
    seen = {ps for t, ps in pressed_by if len(ps) > 1}
    print(f"{tag}: 碎的时刻 {broke_at}  同时压过的组合 {seen if seen else '没有'}")
    return broke_at


def main() -> None:
    run_case("三个一起到", [(-1.2, -2.6), (1.2, -2.8), (2.6, -2.2)])
    run_case("错开出发", [(-1.2, -2.6), (1.2, -4.2), (2.6, -3.4)])


if __name__ == "__main__":
    main()
