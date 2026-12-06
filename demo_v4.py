"""SparkAgent V4.0 demo: three subjects, two sources, one value rule.

Three agents hear two identical red spheres, each carrying a different pitch
(600 Hz / 900 Hz). Each agent localises both sources, walks to the nearer one,
and touches it. What is measured:

    distribution  which sphere each agent touched
    coverage      whether both spheres were touched
    agreement     how many pairs reached the same sphere

After the three-subject experiment, four V4 rules are exercised on the same
judgment object:

    a gap costs nothing
    a negation without grounds is refused
    a grounded negation closes the gap and is worth +2
    "not equal" is a comparison (U), not a negation (N)
"""
from __future__ import annotations

import math

import numpy as np

from Body.core import Ard, Judgment, reward
from run_three_agents import STARTS, S0, S1, touch_nearest, walk_to
from world_v2 import Agent, Sensors, Source, World2, localize_sound2


def three_subjects():
    w = World2()
    w.plain = True
    w.leaves = []
    w.solids = [(np.array([S0[0], 1.0, 0.6]), 0.28),
                (np.array([S1[0], 1.0, 0.6]), 0.28)]
    w.solid_colors = {0: (200, 60, 50), 1: (200, 60, 50)}
    w.vibrators = {0: 5.0, 1: 5.0}
    srcs = [Source((S0[0], 1.0, S0[1]), 600.0, 1.0),
            Source((S1[0], 1.0, S1[1]), 900.0, 1.0)]

    rows = []
    for k, start in enumerate(STARTS):
        a = Agent(start)
        a.yaw = 0.0
        est = []
        for s in srcs:
            loc = localize_sound2(w, a, tuple(float(v) for v in s.pos))
            est.append((loc["dist"], loc["x"], loc["z"]))
        pick = min(range(2), key=lambda i: est[i][0])
        walk_to(w, a, (est[pick][1], est[pick][2]))
        touched = touch_nearest(w, a)
        rows.append({"agent": chr(65 + k), "pick": pick, "touched": touched,
                     "vib": Sensors.vibration(a, w) > 0})

    touched = [r["touched"] for r in rows]
    covered = {t for t in touched if t is not None}
    agree = sum(1 for i in range(3) for k in range(i + 1, 3)
                if touched[i] == touched[k] is not None)
    return rows, touched, covered, agree


def four_rules():
    j = Judgment(Ard())
    head = j.judge_part("F", 0, "u0", b"\x01" * 16)
    gap = head[1]
    after_open = j.reward_total()

    empty = j.affirm("R", 1, key="because I said so")
    refused = j.negate(gap, empty, t=1) is None

    why = j.affirm("R", 2, key="covered", grounds=list(gap.grounds))
    j.negate(gap, why, t=2)
    after_close = j.reward_total()

    j2 = Judgment(Ard())
    j2.judge_part("F", 0, "a", b"aaaa")
    j2.judge_part("F", 1, "b", b"bbbb")
    u = len([i for i in j2.ard.indexes if i.kind == "U"])
    n = len([i for i in j2.ard.indexes if i.kind == "N"])
    return {"after_open": after_open, "refused": refused,
            "after_close": after_close, "u": u, "n": n,
            "self_reward": reward("resolution", "self")}


def main() -> None:
    print("=" * 62)
    print("三主体实验：两个一样的球，各自带 600 Hz / 900 Hz 声源")
    print("=" * 62)
    rows, touched, covered, agree = three_subjects()
    for r in rows:
        print(f"  {r['agent']}: 选声源 {r['pick']}  摸到球 {r['touched']}  "
              f"振动 {r['vib']}")
    print(f"\n分布：{touched}")
    print(f"覆盖：{'两个声源都摸到' if len(covered) == 2 else '只覆盖一个'}")
    print(f"两两一致：{agree}/3 对")

    print("\n" + "=" * 62)
    print("V4.0 四条规则（同一个判断对象上跑）")
    print("=" * 62)
    r = four_rules()
    print(f"  开缺口之后的奖励      : {r['after_open']:+.1f}   （旧版是 −1）")
    print(f"  空理由否定被拒绝      : {r['refused']}")
    print(f"  有据否定之后的奖励    : {r['after_close']:+.1f}   （开缺口 0 + 关缺口 +2）")
    print(f"  “不相等”记在 U 区    : {r['u']} 条")
    print(f"  “不相等”记在 N 区    : {r['n']} 条   （应为 0）")
    print(f"  自己发的 +2 是否打折  : {r['self_reward']:+.1f}   （应为 +2，不再乘 0.1）")


if __name__ == "__main__":
    main()
