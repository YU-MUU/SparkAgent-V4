"""没有交汇点，只能隔着墙说话。

三个房间彼此不通，人走不出去；声音能穿墙（衰减）。
对照两种情形：
    A 没有任何说话触发（上一节的样子）
    B 第一次记下东西时说一声（上一节之前的样子）
看隔墙能不能形成"听说 → 认识被影响"。
"""
from __future__ import annotations

import math
import random

ROOMS = {
    "R1": [(0, 0), (0.6, 0.3), (0.3, 0.9), (0.9, 0.7)],
    "R2": [(5, 0), (5.6, 0.4), (5.2, 1.0), (4.6, 0.8)],
    "R3": [(2.5, 4), (3.1, 4.3), (2.7, 4.8), (2.2, 4.5)],
}
ROOM_OF = {}
_i = 0
for _r, _ps in ROOMS.items():
    for _p in _ps:
        ROOM_OF[_i] = _r
        _i += 1

WALL_ATTEN = 0.35      # 穿墙后的响度
EARSHOT = 12.0         # 隔墙也能听见


class Thing:
    def __init__(self, i, pos):
        self.i = i
        self.pos = pos


class Agent:
    def __init__(self, name, start):
        self.name = name
        self.pos = start
        self.recorded = set()
        self.heard = set()          # 听说的东西
        self.via_report = set()


def run(trigger: bool):
    random.seed(1)
    things = []
    i = 0
    for _room, ps in ROOMS.items():
        for p in ps:
            things.append(Thing(i, p))
            i += 1
    agents = [Agent("A", ROOMS["R1"][0]),
              Agent("B", ROOMS["R2"][0]),
              Agent("C", ROOMS["R3"][0])]
    room_of = {}
    idx = 0
    for room, ps in ROOMS.items():
        for _p in ps:
            room_of[idx] = room
            idx += 1
    events = 0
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
                if th.i in ag.heard:
                    ag.via_report.add(th.i)
                if trigger:
                    for other in agents:
                        if other is ag:
                            continue
                        if math.dist(ag.pos, other.pos) < EARSHOT:
                            other.heard.add(th.i)
                            events += 1
            else:
                ag.pos = (ag.pos[0] + 0.03 * dx / d,
                          ag.pos[1] + 0.03 * dy / d)
    return events, agents


def main() -> None:
    for tag, trig in (("没有触发", False), ("记下就说", True)):
        events, agents = run(trig)
        print(f"{tag}: 隔墙听见 {events} 次")
        for ag in agents:
            home = None
            for room, ps in ROOMS.items():
                if ag.name == {"A": "R1", "B": "R2", "C": "R3"}[ag.name]:
                    home = room
            other_room = sum(1 for i in ag.heard if ROOM_OF[i] != home)
            print(f"  {ag.name}: 自己找到 {len(ag.recorded)} 个，"
                  f"先听说后见到 {len(ag.via_report)} 个，"
                  f"其中听到别屋的东西 {other_room} 个")


if __name__ == "__main__":
    main()
