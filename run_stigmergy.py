"""不写"避开被占的"：让被摸到的球直接消失。

第一个摸到球的人把它拿走 → 后面的人听到的声源少了一个
→ 他们自然去剩下的那个
没有任何一条规则说"要去没被占的"
"""
from __future__ import annotations

import math

import numpy as np

from world_v2 import Agent, Source, World2, localize_sound2

S = [(-1.4, 0.6), (1.4, 0.6)]
STARTS = [(1.0, -2.6), (1.5, -2.2), (-1.6, -2.6)]


def build():
    w = World2()
    w.plain = True
    w.leaves = []
    w.solids = [(np.array([S[0][0], 1.0, S[0][1]]), 0.28),
                (np.array([S[1][0], 1.0, S[1][1]]), 0.28)]
    w.solid_colors = {0: (200, 60, 50), 1: (200, 60, 50)}
    srcs = [Source((S[0][0], 1.0, S[0][1]), 600.0, 1.0),
            Source((S[1][0], 1.0, S[1][1]), 900.0, 1.0)]
    return w, srcs


def main():
    for tag, consume in (("球不消失", False), ("球被拿走", True)):
        w, srcs = build()
        alive = [0, 1]
        picked = []
        for k, start in enumerate(STARTS):
            if not alive:
                break
            a = Agent(start)
            a.yaw = 0.0
            # 只在还活着的声源里听
            est = []
            for i in alive:
                loc = localize_sound2(w, a, tuple(float(v) for v in srcs[i].pos))
                est.append((loc["dist"], i, loc["x"], loc["z"]))
            est.sort()
            _d, pick, tx, tz = est[0]
            for _ in range(200):
                dx, dz = tx - float(a.pos[0]), tz - float(a.pos[1])
                if math.hypot(dx, dz) < 0.3:
                    break
                a.yaw = math.atan2(dx, dz)
                a.step(0.05, 0.0, 0.8, w)
                w.step(0.05, a.pos, a.contacts)
            picked.append(pick)
            if consume:
                alive.remove(pick)       # 球被拿走，声源也少一个
        print(f"{tag}: 各人去了 {picked}")


if __name__ == "__main__":
    main()
