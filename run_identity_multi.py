"""两个问题要分开：它是什么（同类），它是哪一个（同一个）。

    外观相同   → 同类
    轨迹连续   → 同一个
两者不是一回事：
    两个一样的红球：同类，但不是同一个
    一个东西改了外观：不同类，但可能是同一个
"""
from __future__ import annotations


class Obs:
    def __init__(self, name, unit, sign_seq):
        self.name = name
        self.unit = unit
        self.sign_seq = sign_seq


def same_kind(x: Obs, y: Obs) -> bool:
    return x.unit == y.unit


def same_individual(x: Obs, y: Obs):
    """轨迹连续：方向变化序列一致（没有序列就说不清）。"""
    if not x.sign_seq or not y.sign_seq:
        return None
    n = min(len(x.sign_seq), len(y.sign_seq))
    return all(x.sign_seq[i] == y.sign_seq[i] for i in range(n))


def report(x: Obs, y: Obs) -> None:
    k = same_kind(x, y)
    i = same_individual(x, y)
    note = ""
    if k and i is False:
        note = "同类但不同一个"
    elif (not k) and i is True:
        note = "不同类但轨迹连续（可能换了外观）"
    elif k and i:
        note = "同类且同一个"
    print(f"{x.name}/{y.name}: 同类={k}  同一个={i}  {note}")


def main() -> None:
    a = Obs("A", b"\x01\x02", [(1, 1)] * 3)     # 向右靠近
    b = Obs("B", b"\x01\x02", [(-1, -1)] * 3)   # 向左远离
    report(a, b)

    c = Obs("C", b"\x03\x04", [(1, 1)] * 3)
    d = Obs("D", b"\x05\x06", [(1, 1)] * 3)
    report(c, d)

    e = Obs("E", b"\x07\x08", [(1, 0)] * 2)
    f = Obs("F", b"\x07\x08", [(1, 0)] * 2)
    report(e, f)


if __name__ == "__main__":
    main()
