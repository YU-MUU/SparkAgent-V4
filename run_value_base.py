"""奖惩作为价值观底座：所有动作都挂在同一个 +2 / −1 上。

动作有几种：走向球0、走向球1、发声
每一次尝试都记一条：解决了（+2）还是又欠一条（−1）
选动作：
    最近一次被解决过的动作
    没有就试没试过的
    刚失败的那个不选
世界会变：先让动作0管用，再让它失效，看它换不换、换得对不对。
不累计、不比大小。
"""
from __future__ import annotations

import random

REWARD = {"resolution": 2.0, "contradiction": -1.0}
ACTIONS = ["go0", "go1", "speak"]


class Agent:
    def __init__(self):
        self.log = []            # (action, reward)
        self.tried = set()

    def last_resolved(self):
        for act, r in reversed(self.log):
            if r > 0:
                return act
        return None

    def pick(self):
        if not self.log:
            return ACTIONS[0]
        act, r = self.log[-1]
        if r > 0:
            return act                      # 上次解决了，接着用
        # 上次欠了一条：这个动作先放下
        for a in ACTIONS:
            if a not in self.tried:
                return a
        for a, rr in reversed(self.log):
            if rr > 0 and a != act:
                return a
        for a in ACTIONS:
            if a != act:
                return a
        return act

    def record(self, act, ok):
        self.tried.add(act)
        self.log.append((act, REWARD["resolution"] if ok else
                         REWARD["contradiction"]))


def world(phase, act):
    """世界规则：不同阶段不同动作才管用。"""
    if phase == 0:
        return act == "go0"
    if phase == 1:
        return act == "go1"
    return act == "speak"


def main() -> None:
    random.seed(0)
    ag = Agent()
    for phase, steps in ((0, 6), (1, 6), (2, 6)):
        print(f"阶段 {phase}（只有 {world(phase,'go0') and 'go0' or world(phase,'go1') and 'go1' or 'speak'} 管用）")
        for _ in range(steps):
            act = ag.pick()
            ok = world(phase, act)
            ag.record(act, ok)
            print(f"  选 {act:5s} → {'+2' if ok else '−1'}")
    print("\n完整记录：")
    for act, r in ag.log:
        print(f"  {act:5s} {r:+.0f}")


if __name__ == "__main__":
    main()
