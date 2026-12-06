"""说不说话由它们自己定：在真实世界里试出来的。

每轮开始各自决定"说 / 不说"（说 = 前 10 拍自己的声音也是声源）
然后三个人同时在世界里走，先碰到球的人拿走
一轮结束：每人记一条"我说/没说 + 有没有拿到球"
下一轮按"哪边上次成功"来选
"""
from __future__ import annotations

import math
import random

import numpy as np

from world_v2 import Agent, Source, World2, hear

S = [(0.0, 0.6)]
N = len(S)
STARTS = [(-2.0, -2.8), (0.2, -2.6), (2.0, -2.4)]
ROUNDS = 40
TICKS = 420


class Learner:
    def __init__(self, name):
        self.name = name
        self.last = {True: None, False: None}

    def choose(self):
        a, b = self.last[True], self.last[False]
        # 有一边没试过 → 先试；都试过且一样 → 再试；否则选成功的那边
        if a is None or b is None or a == b:
            return random.random() < 0.5
        return bool(a)


def play_round(agents, speaks):
    w = World2()
    w.plain = True
    w.leaves = []
    w.solids = [(np.array([S[i][0], 1.0, S[i][1]]), 0.28) for i in range(N)]
    w.solid_colors = {i: (200, 60, 50) for i in range(N)}
    srcs = [Source((S[i][0], 1.0, S[i][1]), 500.0 + 300.0 * i, 1.0) for i in range(N)]
    alive = [True] * N
    got = [0] * 3
    bodies = []
    for st in STARTS:
        a = Agent(st)
        a.yaw = 0.0
        bodies.append(a)
    utt = []
    for k in range(3):
        if speaks[k]:
            utt.append(((float(bodies[k].pos[0]), 1.0, float(bodies[k].pos[1])), 10))

    for t in range(TICKS):
        if not any(alive):
            break
        for k, a in enumerate(bodies):
            best, bl = None, -1.0
            for i in range(N):
                if not alive[i]:
                    continue
                h = hear(w, a, tuple(float(v) for v in srcs[i].pos))
                loud = (h["left"] + h["right"]) / 2
                if loud > bl:
                    bl, best = loud, srcs[i].pos
            for pos, left in utt:
                if left <= 0:
                    continue
                h = hear(w, a, tuple(float(v) for v in pos))
                loud = (h["left"] + h["right"]) / 2
                if loud > bl:
                    bl, best = loud, pos
            if best is None:
                continue
            dx, dz = best[0] - float(a.pos[0]), best[2] - float(a.pos[1])
            a.yaw = math.atan2(dx, dz)
            a.step(0.05, 0.0, 0.8, w)
            w.step(0.05, a.pos, a.contacts)
            for kind, i in a.contacts:
                if kind == "solid" and i < N and alive[i]:
                    alive[i] = False
                    got[k] += 1
        utt = [(p, n - 1) for p, n in utt if n - 1 > 0]
    return got


def main() -> None:
    random.seed(0)
    learners = [Learner(chr(65 + i)) for i in range(3)]
    speak_total = 0
    for r in range(ROUNDS):
        speaks = [l.choose() for l in learners]
        speak_total += sum(speaks)
        got = play_round(learners, speaks)
        for k, l in enumerate(learners):
            l.last[speaks[k]] = got[k] > 0
        if r % 3 == 0 or r == ROUNDS - 1:
            print(f"第 {r:2d} 轮 说={['是' if s else '否' for s in speaks]} "
                  f"拿到球={got}")
    print(f"\n总说话 {speak_total}/{ROUNDS*3}")
    for l in learners:
        print(f"  {l.name}: 说→{l.last[True]}  不说→{l.last[False]}")


if __name__ == "__main__":
    main()
