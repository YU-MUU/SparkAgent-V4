"""拆开时判断"哪条引用可疑"：离同一个东西的常见位置最远的那条。

同一 subject 里，多数记录围着某处；
    同一时刻却出现另一处的记录 → 冲突
    可疑的那条 = 离"这批位置的中心"最远的一条（取最大，不设阈值）
把它的引用清掉，并记下 suspect_ref。
"""
from __future__ import annotations

from Body.core import Ard, Judgment

GRID = 0.05


def pos_of(e):
    v = e.value if isinstance(e.value, dict) else None
    if not v:
        return None
    r = v.get("region")
    if isinstance(r, (tuple, list)) and len(r) == 4:
        return ((r[0] + r[1]) / 2, (r[2] + r[3]) / 2)
    return None


def components(j):
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for e in j.record.events:
        find(e.id)
        for s in e.sources or ():
            if s in j.record.by_id:
                union(e.id, s)
    return {e.id: find(e.id) for e in j.record.events}


def check_and_split(j):
    comp = components(j)
    by = {}
    for e in j.record.events:
        p = pos_of(e)
        if p is None:
            continue
        by.setdefault(comp[e.id], []).append((e, p))

    for root, items in by.items():
        times = {}
        for e, p in items:
            times.setdefault(e.t, []).append((e, p))
        conflict = None
        for t, group in times.items():
            if len(group) < 2:
                continue
            p0 = group[0][1]
            for e, p in group[1:]:
                if (abs(p[0] - p0[0]) > GRID / 2
                        or abs(p[1] - p0[1]) > GRID / 2):
                    conflict = (t, group)
                    break
            if conflict:
                break
        if not conflict:
            continue
        _, group = conflict
        # 这批位置的中心（各轴的中间值）
        xs = sorted(p[0] for _, p in items)
        zs = sorted(p[1] for _, p in items)
        cx, cz = xs[len(xs) // 2], zs[len(zs) // 2]
        far = max(items, key=lambda ep: abs(ep[1][0] - cx) + abs(ep[1][1] - cz))
        e = far[0]
        old = e.sources
        j.record.by_id[e.id] = e._replace(sources=())
        j.record.add("identity_conflict", e.id, e.t,
                     value={"subject": root, "split": e.id,
                            "old_sources": list(old)})
        print(f"冲突：t={e.t}  subject={root[:6]}  "
              f"可疑记录 {e.id[:6]}（离中心 {abs(far[1][0]-cx)+abs(far[1][1]-cz):.2f} 米）")
        return 1
    print("没有冲突")
    return 0


def main() -> None:
    j = Judgment(Ard())
    a1 = j.record.add("variable", "V_x", 0, value={"region": (0.0, 0.2, 0.0, 0.2)})
    a2 = j.record.add("variable", "V_x", 1, value={"region": (0.1, 0.3, 0.1, 0.3)},
                      sources=(a1,))
    a3 = j.record.add("variable", "V_x", 2, value={"region": (0.2, 0.4, 0.2, 0.4)},
                      sources=(a2,))
    bad = j.record.add("variable", "V_x", 1, value={"region": (5.0, 5.2, 5.0, 5.2)},
                       sources=(a1,))

    n = check_and_split(j)
    print("冲突记录：", [e.ref for e in j.record.of("identity_conflict")])
    if n:
        print("可疑的是 bad 吗：", j.record.by_id[bad].sources == ())


if __name__ == "__main__":
    main()
