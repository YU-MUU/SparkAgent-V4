"""不给目标：三个房间 + 交汇点，看它们会不会交流、彼此的认识会不会变。

世界：
    三个房间各自有一批"新奇的东西"（各带一个频率）
    房间之间有一个交汇点
主体：
    只做一件事——走向附近"还没记过"的东西
    第一次记下某个东西时，用声库把它"说出来"（持续几拍）
观察：
    一 它们会不会在交汇点相遇
    二 相遇时有没有说话被别人听见
    三 听见之后，别人是不是"先知道、后见到"（认识被影响）
"""
from __future__ import annotations

import math
import random

ROOMS = {
    "R1": [(0, 0), (0.6, 0.3), (0.3, 0.9), (0.9, 0.7)],
    "R2": [(5, 0), (5.6, 0.4), (5.2, 1.0), (4.6, 0.8)],
    "R3": [(2.5, 4), (3.1, 4.3), (2.7, 4.8), (2.2, 4.5)],
}
JUNCTION = (2.7, 2.2)
FREQS = {i: 600.0 + 100.0 * i for i in range(12)}
EARSHOT = 4.0
UTTER_TICKS = 8


class Thing:
    def __init__(self, i, room, pos):
        self.i = i
        self.pos = pos
        self.freq = FREQS[i]
        self.found_by = []


class Agent:
    def __init__(self, name, room):
        self.name = name
        self.pos = ROOMS[room][0]
        self.recorded = set()
        self.heard = {}          # freq → 听到时的时刻
        self.via_report = set()
        self.utter = 0


def main() -> None:
    random.seed(1)
    things = []
    i = 0
    for room, positions in ROOMS.items():
        for p in positions:
            things.append(Thing(i, room, p))
            i += 1
    agents = [Agent("A", "R1"), Agent("B", "R2"), Agent("C", "R3")]
    meetings = 0
    hears = 0
    for t in range(220):
        for ag in agents:
            if ag.utter > 0:
                ag.utter -= 1
                for other in agents:
                    if other is ag:
                        continue
                    if math.dist(other.pos, ag.pos) < EARSHOT:
                        if ag.last_freq not in other.heard:
                            other.heard[ag.last_freq] = t
                            hears += 1
            # 找最近的新东西
            cand = [th for th in things if th.i not in ag.recorded]
            if not cand:
                continue
            th = min(cand, key=lambda x: math.dist(ag.pos, x.pos))
            dx = th.pos[0] - ag.pos[0]
            dy = th.pos[1] - ag.pos[1]
            d = math.hypot(dx, dy)
            if d < 0.35:
                ag.recorded.add(th.i)
                th.found_by.append(ag.name)
                if th.freq in ag.heard:
                    ag.via_report.add(th.i)
                ag.last_freq = th.freq
                ag.utter = UTTER_TICKS
            else:
                ag.pos = (ag.pos[0] + 0.03 * dx / d, ag.pos[1] + 0.03 * dy / d)
        # 相遇
        for a in range(3):
            for b in range(a + 1, 3):
                if math.dist(agents[a].pos, agents[b].pos) < 1.2:
                    meetings += 1
    print(f"相遇次数（累计，按拍计）：{meetings}")
    print(f"听见别人说话：{hears} 次")
    for ag in agents:
        print(f"  {ag.name}: 自己找到 {len(ag.recorded)} 个，"
              f"其中先听说过再见到 {len(ag.via_report)} 个")


if __name__ == "__main__":
    main()
