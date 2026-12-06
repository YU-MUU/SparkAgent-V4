"""谁来提 merge 假设？系统自己：同名且不冲突的，先都提出来。

    提出   所有同 ref 的记录两两成假设
    检验   同一时刻两处 → 否定那条（之前那套）
    结果   剩下的连通块就是身份
"""
from __future__ import annotations

from Body.core import Ard, Judgment

GRID = 0.05


def pos(j, rid):
    e = j.record.by_id.get(rid)
    v = e.value if e and isinstance(e.value, dict) else None
    r = (v or {}).get("region")
    if isinstance(r, (tuple, list)) and len(r) == 4:
        return ((r[0] + r[1]) / 2, (r[2] + r[3]) / 2)
    return None


def propose(j, t=0):
    """同 ref 的两两成假设（不重复提）。"""
    by_ref = {}
    for e in j.record.events:
        if isinstance(e.value, dict) and "region" in e.value:
            by_ref.setdefault(e.ref, []).append(e.id)
    n = 0
    for ref, ids in by_ref.items():
        for i in range(len(ids)):
            for k in range(i + 1, len(ids)):
                a, b = ids[i], ids[k]
                key = ("merge", tuple(sorted((a, b))))
                if any(j.recs.get(e.value["claim"]) and
                       j.recs[e.value["claim"]].key == key
                       for e in j.record.of("merge")):
                    continue
                rec = j.affirm("R", t, key=key)
                j.record.add("merge", f"{a[:6]}~{b[:6]}", t,
                             value={"a": a, "b": b, "claim": rec.id})
                n += 1
    return n


def active(j):
    out = []
    for e in j.record.of("merge"):
        rec = j.recs.get(e.value["claim"])
        if rec is not None and rec.kind == "A":
            out.append(e.value)
    return out


def identity(j):
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for e in j.record.events:
        find(e.id)
    for v in active(j):
        ra, rb = find(v["a"]), find(v["b"])
        if ra != rb:
            parent[ra] = rb
    return {e.id: find(e.id) for e in j.record.events}


def prune(j, t=1):
    """同一时刻两处 → 否定相关 merge。"""
    comp = identity(j)
    by = {}
    for e in j.record.events:
        p = pos(j, e.id)
        if p is None:
            continue
        by.setdefault((comp[e.id], e.t), []).append((e.id, p))
    killed = 0
    for (root, tm), group in by.items():
        if len(group) < 2:
            continue
        p0 = group[0][1]
        bad = None
        for rid, p in group[1:]:
            if abs(p[0] - p0[0]) > GRID / 2 or abs(p[1] - p0[1]) > GRID / 2:
                bad = (rid, group[0][0])
                break
        if bad is None:
            continue
        # 用整个连通块的位置中心，选离它更远的那条记录作为可疑
        allp = [(rid, p) for (r2, _t), g in by.items() if r2 == root
                for rid, p in g]
        xs = sorted(p[0] for _, p in allp)
        zs = sorted(p[1] for _, p in allp)
        cx, cz = xs[len(xs) // 2], zs[len(zs) // 2]
        pa = group[0][1]
        pb = dict(group).get(bad[0]) or group[0][1]
        d0 = abs(pa[0] - cx) + abs(pa[1] - cz)
        d1 = abs(pb[0] - cx) + abs(pb[1] - cz)
        suspect = bad[0] if d1 >= d0 else bad[1]
        reason = j.affirm("R", tm, key=("conflict", suspect), grounds=[suspect])
        for v in active(j):
            if suspect in (v["a"], v["b"]):
                j.negate(j.recs[v["claim"]], reason, t=tm)
                killed += 1
    return killed


def main() -> None:
    j = Judgment(Ard())
    a1 = j.record.add("variable", "V_x", 0, value={"region": (0.0, 0.2, 0.0, 0.2)})
    a2 = j.record.add("variable", "V_x", 1, value={"region": (0.1, 0.3, 0.1, 0.3)})
    a3 = j.record.add("variable", "V_x", 2, value={"region": (0.2, 0.4, 0.2, 0.4)})
    bad = j.record.add("variable", "V_x", 1, value={"region": (5.0, 5.2, 5.0, 5.2)})

    print("提出", propose(j), "条合并假设")
    print("否掉", prune(j), "条")
    comp = identity(j)
    print("a1/a2/a3 同身份：", comp[a1] == comp[a2] == comp[a3])
    print("bad 与 a1 同身份：", comp[bad] == comp[a1])


if __name__ == "__main__":
    main()
