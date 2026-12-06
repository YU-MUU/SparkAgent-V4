"""没有累计值。方法只由"这个缺口自己带着什么"决定。

缺口打开时，把它牵涉的记录种类记在 detail 里；
方法需要的那几种记录，必须都在场且都属于这个缺口。
新认识（新记录）进来 → 方法才出现。
不照搬别处，也没有任何累计表。
"""
from __future__ import annotations

from Body.core import Ard, Judgment

NEEDS = {
    "m_bind": {"bind_hypothesis"},
    "m_prop": {"variable"},
    "m_visit": {"moved_at"},
}
TRUE = {("g1", "m_bind"): True, ("g2", "m_prop"): True}


def have(j):
    return {e.kind for e in j.record.events}


def available(j, gap):
    """这个缺口牵涉的种类都在场，方法才可用。"""
    involved = set((gap.get("detail") or {}).get("kinds", []))
    present = have(j)
    ok = [m for m, need in NEEDS.items()
          if need <= involved and need <= present]
    return sorted(ok, key=lambda m: -len(NEEDS[m]))


def step(j, gk, t):
    gaps = [p for p in j.open_problems() if p["kind"] == gk]
    if not gaps:
        return
    gap = gaps[-1]
    cands = available(j, gap)
    if not cands:
        print(f"t={t} 缺口 {gk}：没有方法，等新认识")
        return
    m = cands[0]
    ok = TRUE.get((gk, m), False)
    j.record.add("gap_trial", f"{gk}:{m}", t,
                 value={"gap": gk, "method": m, "ok": ok})
    if ok:
        j.close_problem(gap["id"], m, t)
    print(f"t={t} 缺口 {gk} 可用 {cands} → 选 {m} {'成功' if ok else '失败'}")


def main() -> None:
    j = Judgment(Ard())
    j.note_problem("g1", (0,), 0, {"kinds": ["bind_hypothesis"]})
    j.note_problem("g2", (0,), 0, {"kinds": ["variable"]})

    step(j, "g1", 0)
    j.record.add("bind_hypothesis", "a~b", 1, value={"kept": True})
    step(j, "g1", 1)
    step(j, "g2", 2)
    j.record.add("variable", "V_x", 3, value={"region": (0, 0, 0, 0)})
    step(j, "g2", 3)
    print("还开着：", [p["kind"] for p in j.open_problems()])


if __name__ == "__main__":
    main()
