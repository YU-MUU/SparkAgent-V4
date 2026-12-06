"""一帧分成多少单元：换个单元数，看匹配率、缺口、开销。

同一段运动，cells = 4 / 9 / 16 / 25 / 36 / 64。
"""
from __future__ import annotations

import math
import time

from Body.core import Ard, Judgment
from world_v2 import Agent, Mover, World2, render

W, H = 64, 48


def run(cells):
    w = World2()
    w.movers = [Mover([1.0, 0.8, -2.0])]
    a = Agent((0.0, -4.0))
    a.yaw = 0.0
    j = Judgment(Ard())
    m = g = 0
    t0 = time.time()
    for t in range(40):
        a.step(0.1, 0.0, 0.5, w)
        w.step(0.1, a.pos, a.contacts)
        frame = render(w, (float(a.pos[0]), float(a.pos[1])), a.yaw,
                       0.0, W, H, 0.9)
        res = j.judge_frame("F", t, frame, W, H, cells=cells)
        m += sum(1 for r in res if r[0] == "A")
        g += sum(1 for r in res if r[0] == "gap")
    return m, g, time.time() - t0, len(j.ard.data)


def main() -> None:
    print(f"{'单元数':>4} {'匹配':>7} {'缺口':>7} {'匹配率':>7} {'耗时(s)':>8} {'Ard条数':>7}")
    for cells in (4, 9, 16, 25, 36, 64):
        m, g, dt, n = run(cells)
        rate = m / (m + g) * 100 if m + g else 0
        print(f"{cells:>4} {m:>7} {g:>7} {rate:>6.1f}% {dt:>8.2f} {n:>7}")


if __name__ == "__main__":
    main()
