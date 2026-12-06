"""把"第一次记下就说一声"也去掉。

现在没有任何触发说话的条件。
看结果：还会不会有交流，认识还会不会被影响。
"""
from __future__ import annotations

import math
import random

ROOMS = {
    "R1": [(0, 0), (0.6, 0.3), (0.3, 0.9), (0.9, 0.7)],
    "R2": [(5, 0), (5.6, 0.4), (5.2, 1.0), (4.6, 0.8)],
    "R3": [(2.5, 4), (3.1, 4.3), (2.7, 4.8), (2.2, 4.5)],
}
EARSHOT = 4.0


class Thing:
    def __init__(self, i, pos):
        self.i = i
        self.pos = pos


class Agent:
    def __init__(self, name, start):
        self.name = name
        self.pos = start
        self.recorded = set()
        self.heard = set()


def main() -> None:
    random.seed(1)
    things = []
    i = 0
    for room, ps in ROOMS.items():
        for p in ps:
            things.append(Thing(i, p))
            i += 1
    agents = [Agent("A", ROOMS["R1"][0]),
              Agent("B", ROOMS["R2"][0]),
              Agent("C", ROOMS["R3"][0])]
    meetings = 0
    for _t in range(220):
        for ag in agents:
            cand = [th for th in things if th.i not in ag.recorded]
            if not cand:
                continue
            th = min(cand, key=lambda x: math.dist(ag.pos, x.pos))
            dx, dy = th.pos[0] - ag.pos[0], th.pos[1] - ag.pos[1]
            d = math.hypot(dx, dy)
            if d < 0.35:
                ag.recorded.add(th.i)
            else:
                ag.pos = (ag.pos[0] + 0.03 * dx / d,
                          ag.pos[1] + 0.03 * dy / d)
        for a in range(3):
            for b in range(a + 1, 3):
                if math.dist(agents[a].pos, agents[b].pos) < 1.2:
                    meetings += 1
    print(f"相遇（按拍累计）：{meetings}")
    print("听见别人说话：0 次（没有人发过声）")
    for ag in agents:
        print(f"  {ag.name}: 自己找到 {len(ag.recorded)} 个，"
              f"先听说后见到 {len(ag.heard)} 个")


if __name__ == "__main__":
    main()
