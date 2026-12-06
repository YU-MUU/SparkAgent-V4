"""实时：每一拍重新预判、重新排序、随时可变。

缺口随时间出现；每个"缺口×方法"的预判值来自记录：
    上次成了 +2，上次没成 −1，没试过 0
排序取最高，执行，记结果；失败的缺口还开着，下一拍会换方法。
"""
from __future__ import annotations

from Body.core import Ard, Judgment

TRUE = {("4", "m_bind"): True, ("2", "m_prop"): True,
        ("1", "m_visit"): True}
METHODS = ["m_bind", "m_prop", "m_visit"]
ARRIVALS = [(0, "4"), (0, "2"), (3, "1")]


def last(j, gk, m):
    got = None
    for e in j.record.of("gap_trial"):
        if e.value.get("gap") == gk and e.value.get("method") == m:
            got = e.value.get("ok")
    return got


def value(j, gk, m):
    o = last(j, gk, m)
    return 2.0 if o is True else (-1.0 if o is False else 0.0)


def main() -> None:
    j = Judgment(Ard())
    for t in range(14):
        for when, gk in ARRIVALS:
            if when == t:
                j.note_problem(gk, (t,), t)
        gaps = j.open_problems()
        if not gaps:
            print(f"t={t:>2} 没有缺口")
            continue
        # 预判：所有"缺口×方法"组合的值
        cands = [(p, m) for p in gaps for m in METHODS]
        cands.sort(key=lambda pm: -value(j, pm[0]["kind"], pm[1]))
        p, m = cands[0]
        gk = p["kind"]
        ok = TRUE.get((gk, m), False)
        j.record.add("gap_trial", f"{gk}:{m}", t,
                     value={"gap": gk, "method": m, "ok": ok})
        if ok:
            j.close_problem(p["id"], m, t)
        print(f"t={t:>2} 开着 {[q['kind'] for q in gaps]} → 预判选 "
              f"{m} 处理 {gk}（值 {value(j,gk,m):+.1f}）"
              f" {'成功' if ok else '失败'}  剩 {len(j.open_problems())}")


if __name__ == "__main__":
    main()
