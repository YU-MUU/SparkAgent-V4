"""同类与同一个，作为两条独立的关系记进 R 区。

    同类      外观字节相等
    同一个    方向变化序列一致
只有"不同类却同一个"才算矛盾（P4）。
"""
from __future__ import annotations

from Body.core import Ard, Judgment


def main() -> None:
    j = Judgment(Ard())
    cases = [
        ("红球A vs 红球B", b"\x01\x02", b"\x01\x02", [(1, 1)], [(-1, -1)]),
        ("换了外观的它", b"\x03\x04", b"\x05\x06", [(1, 1)], [(1, 1)]),
        ("同一个东西", b"\x07\x08", b"\x07\x08", [(1, 0)], [(1, 0)]),
    ]
    for tag, ua, ub, sa, sb in cases:
        r = j.note_relation_pair(tag, "x", ua, ub, sa, sb, t=0)
        print(f"{tag}: 同类={r['same_kind']}  同一个={r['same_individual']}  "
              f"矛盾={r['conflict']}")
    print("R 记录：", [e.kind for e in j.record.events])
    print("开着的问题：", [p["kind"] for p in j.open_problems()])


if __name__ == "__main__":
    main()
