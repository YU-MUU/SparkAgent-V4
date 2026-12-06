"""绑不绑，不看"同时出现"，看"动一个，另一个跟不跟"。

三对东西：
    窗玻璃 + 窗框   刚性相连：推一边，另一边同步位移，相对位置不变
    两个独立的东西   推一个，另一个不动，相对位置变了
    只是同时在视野里  ≠ 绑在一起

检验方式是干预：推一下，然后看相对位置还在不在。
"""
from __future__ import annotations

from Body.core import Ard, Judgment


class Thing:
    def __init__(self, name, x, z, coupled=None):
        self.name = name
        self.x, self.z = x, z
        self.coupled = coupled

    def push(self, dx, dz):
        self.x += dx
        self.z += dz
        if self.coupled is not None:
            self.coupled.x += dx
            self.coupled.z += dz


def rel(a, b):
    return (round(a.x - b.x, 6), round(a.z - b.z, 6))


def main() -> None:
    glass = Thing("玻璃", 0.0, 0.0)
    frame = Thing("框", 0.3, 0.0, coupled=glass)
    glass.coupled = frame

    cup = Thing("杯子", 2.0, 0.0)
    book = Thing("书", 2.8, 0.2)

    for pair, tag in (((glass, frame), "玻璃+框"), ((cup, book), "杯子+书")):
        a, b = pair
        base = rel(a, b)
        seen = []
        for k in range(3):
            a.push(0.1, 0.0)
            seen.append(rel(a, b))
        same = all(v == base for v in seen)
        print(f"{tag}: 推之前相对位置 {base}，推三次后 {seen}")
        print(f"   {'相对位置没变 → 绑在一起' if same else '相对位置变了 → 没绑在一起'}")

    # 用假设 + 反例的机制记下来
    j = Judgment(Ard())
    for pair, tag in (((glass, frame), "玻璃+框"), ((cup, book), "杯子+书")):
        a, b = pair
        base = rel(a, b)
        r1 = j.affirm("R", 0, key=("pos", tag, 0))
        for k in range(3):
            a.push(0.1, 0.0)
            if rel(a, b) != base:
                reason = j.affirm("R", k + 1, key=("moved_apart", tag, k),
                                  grounds=[f"rel:{tag}:{k}"])
                j.negate(r1, reason, t=k + 1)
                j.record.add("bind_physics", tag, k + 1,
                             value={"kept": False, "probe": k})
                break
        else:
            j.record.add("bind_physics", tag, 0,
                         value={"kept": True, "probe": 3})
    print("R 记录：", [e.kind for e in j.record.events])


if __name__ == "__main__":
    main()
