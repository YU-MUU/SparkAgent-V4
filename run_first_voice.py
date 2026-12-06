"""回到最早的奖惩：解决 +2，问题 −1。不累计。

每次发声后记一条：
    有回应 → +2（解决）
    没回应 → −1（问题）
下一次选音：
    先看"最近一次被解决的那个音"（最近记录为 +2 的）
    没有就试没试过的
不做任何求和。
"""
from __future__ import annotations

import random

REWARD = {"resolution": 2.0, "contradiction": -1.0}
TONES = [600.0, 800.0, 1000.0, 1200.0]
TRUE_TONE = 800.0


class Agent:
    def __init__(self):
        self.tried = set()
        self.events = []            # (tone, 奖励值)

    def last_resolved(self):
        for tone, r in reversed(self.events):
            if r == REWARD["resolution"]:
                return tone
        return None

    def pick(self):
        last = self.last_resolved()
        if last is not None:
            return last
        for t in TONES:
            if t not in self.tried:
                return t
        return TONES[0]

    def update(self, tone, got):
        self.tried.add(tone)
        self.events.append((tone, REWARD["resolution"] if got
                            else REWARD["contradiction"]))


def main() -> None:
    random.seed(0)
    ag = Agent()
    hits = 0
    for step in range(40):
        tone = ag.pick()
        got = random.random() < (0.8 if tone == TRUE_TONE else 0.2)
        ag.update(tone, got)
        hits += got
    print("每次的奖励：", [r for _t, r in ag.events][:12])
    print("最后选的音：", ag.pick())
    print(f"引起回应：{hits}/40")


if __name__ == "__main__":
    main()
