"""三主体：有没有"社会性"？

场景：两个一样的球，各带一个不同频率的声源（600 / 900 Hz）。
三个主体各自听、各自挑一个目标、各走过去、摸一下。

能测的三件事：
    一 分布     三个人各摸了哪个球（会不会都挤一个）
    二 覆盖     两个声源是否都被摸到
    三 一致     谁和谁的结论相同（两两比较）
"""
from __future__ import annotations

import math

import numpy as np

from world_v2 import Agent, Sensors, Source, World2, localize_sound2

S0 = (-0.55, 0.15)
S1 = (0.55, 0.15)
STARTS = [(0.0, -3.0), (2.6, -2.4), (-2.6, -2.4)]


def walk_to(w, a, target, steps=200):
    for _ in range(steps):
        dx = target[0] - float(a.pos[0])
        dz = target[1] - float(a.pos[1])
        if math.hypot(dx, dz) < 0.3:
            break
        a.yaw = math.atan2(dx, dz)
        a.step(0.05, 0.0, 0.8, w)
        w.step(0.05, a.pos, a.contacts)


def touch_nearest(w, a):
    cand = [(i, float(c[0]), float(c[2])) for i, (c, _r) in enumerate(w.solids)]
    if not cand:
        return None
    i, cx, cz = min(cand, key=lambda t: math.hypot(t[1] - float(a.pos[0]),
                                                   t[2] - float(a.pos[1])))
    for _ in range(14):
        a.yaw = math.atan2(cx - float(a.pos[0]), cz - float(a.pos[1]))
        a.step(0.05, 0.0, 0.6, w)
        w.step(0.05, a.pos, a.contacts)
        if any(k == "solid" for k, _ in a.contacts):
            break
    return i if any(k == "solid" for k, _ in a.contacts) else None


def main() -> None:
    w = World2()
    w.plain = True
    w.leaves = []
    w.solids = [(np.array([S0[0], 1.0, 0.6]), 0.28),
                (np.array([S1[0], 1.0, 0.6]), 0.28)]
    w.solid_colors = {0: (200, 60, 50), 1: (200, 60, 50)}
    w.vibrators = {0: 5.0, 1: 5.0}
    srcs = [Source((S0[0], 1.0, S0[1]), 600.0, 1.0),
            Source((S1[0], 1.0, S1[1]), 900.0, 1.0)]

    results = []
    for k, start in enumerate(STARTS):
        a = Agent(start)
        a.yaw = 0.0
        # 各自听两个声源，挑"更响/更近"的那个
        est = []
        for s in srcs:
            loc = localize_sound2(w, a, tuple(float(v) for v in s.pos))
            est.append((loc["dist"], loc["x"], loc["z"]))
        pick = min(range(2), key=lambda i: est[i][0])
        walk_to(w, a, (est[pick][1], est[pick][2]))
        touched = touch_nearest(w, a)
        results.append({"agent": chr(65 + k), "pick": pick,
                        "touched": touched,
                        "vib": Sensors.vibration(a, w) > 0})
        print(f"  {chr(65+k)}: 选声源 {pick}  摸到球 {touched}  "
              f"振动 {results[-1]['vib']}")

    touched = [r["touched"] for r in results]
    covered = {t for t in touched if t is not None}
    print(f"\n分布：{touched}")
    print(f"覆盖：{'两个声源都摸到' if len(covered) == 2 else '只覆盖一个'}")
    agree = sum(1 for i in range(3) for k in range(i + 1, 3)
                if touched[i] == touched[k] is not None)
    print(f"两两一致：{agree}/3 对（同一个人摸到同一个球）")


if __name__ == "__main__":
    main()
