"""缺口指向哪些记录，就从这些记录算它牵涉什么。

牵涉 ≠ 当时场上有什么，而是 这个缺口引用了哪几条记录。
方法需要 = 成功时引用到的种类 − 失败时引用到的种类。
"""
from __future__ import annotations

from Body.core import Ard, Judgment

TRUE = {("g1", "m_bind"): True, ("g2", "m_bind"): False,
        ("g3", "m_bind"): True, ("g4", "m_prop"): False}


def kind_of(j, rid):
    e = j.record.by_id.get(rid)
    return e.kind if e else None


def involved(j, gap):
    refs = (gap.get("detail") or {}).get("refs", [])
    return {k for k in (kind_of(j, r) for r in refs) if k}


def learn(j):
    succ, fail = {}, {}
    for e in j.record.of("gap_trial"):
        v = e.value
        ctx = set(v.get("ctx", []))
        m = v["method"]
        if v.get("ok"):
            succ[m] = ctx if m not in succ else (succ[m] & ctx)
        else:
            fail[m] = ctx if m not in fail else (fail[m] | ctx)
    return {m: succ.get(m, set()) - fail.get(m, set())
            for m in set(succ) | set(fail)}


def open_gap(j, gk, refs, t):
    return j.note_problem(gk, (t,), t, {"refs": list(refs)})


def try_gap(j, gk, t):
    p = next((x for x in j.open_problems() if x["kind"] == gk), None)
    if p is None:
        return
    inv = involved(j, p)
    needs = learn(j)
    avail = [m for m, need in needs.items() if need <= inv]
    if not avail:
        print(f"t={t} 缺口 {gk} 指向 {sorted(inv)} → 无可用方法")
        return
    m = sorted(avail)[0]
    ok = TRUE.get((gk, m), False)
    j.record.add("gap_trial", f"{gk}:{m}", t,
                 value={"gap": gk, "method": m, "ctx": sorted(inv), "ok": ok})
    print(f"t={t} 缺口 {gk} 指向 {sorted(inv)} → 用 {m} {'成功' if ok else '失败'}")
    if ok:
        j.close_problem(p["id"], m, t)


def main() -> None:
    j = Judgment(Ard())
    h = j.record.add("bind_hypothesis", "a~b", 0, value={"kept": True})
    v = j.record.add("variable", "V_x", 0, value={})

    # 一开始什么方法都不会
    g1 = open_gap(j, "g1", [h], 1)
    try_gap(j, "g1", 2)

    # 两条历史：有绑定假设时成功，没有时失败
    j.record.add("gap_trial", "h1", 0, value={"method": "m_bind",
                                              "ctx": ["bind_hypothesis"], "ok": True})
    j.record.add("gap_trial", "h2", 0, value={"method": "m_bind",
                                              "ctx": ["variable"], "ok": False})
    print("学到的方法需要：", {m: sorted(s) for m, s in learn(j).items()})

    try_gap(j, "g1", 3)          # 现在该会用 m_bind 了
    g2 = open_gap(j, "g2", [v], 4)
    try_gap(j, "g2", 5)          # 指 variable：m_bind 不该上


if __name__ == "__main__":
    main()
