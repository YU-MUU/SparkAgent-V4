"""两个主体：共同指称。

不给共同词表。两个主体各自给区域起名，名字大概率不同。
共同指称是"学出来的"：把对方的名字挂到自己记录里重叠的那一块上，
并且记下这是"我猜他指的是这里"。

一条报告 = 名字(4) + 区域(8, 厘米整数) + 说的是什么(4)
"""
from __future__ import annotations

import struct

from expr import Names, check, name_of

NAME_LEN = 4


def box_bytes(box) -> bytes:
    x0, x1, z0, z1 = (int(round(v * 100)) for v in box)
    return struct.pack("<hhhh", x0, x1, z0, z1)


def report(names: Names, where_ref, what: str) -> bytes:
    n = names.put(name_of(where_ref), ("where", "", where_ref))
    return n + box_bytes(where_ref) + name_of(what)[:4]


def parse(payload: bytes):
    if len(payload) != NAME_LEN + 8 + 4:
        return None
    name = payload[:4]
    box = tuple(v / 100.0 for v in struct.unpack("<hhhh", payload[4:12]))
    what = payload[12:16]
    return name, box, what


def overlap(a, b) -> bool:
    return not (a[1] < b[0] or b[1] < a[0] or a[3] < b[2] or b[3] < a[2])


def receive(j, names: Names, payload: bytes, t: int):
    """收到一条报告：猜他指的是我记录里的哪一块。"""
    p = parse(payload)
    if p is None:
        return None
    name, box, _ = p
    own = None
    for e in j.record.events:
        if e.kind != "sound_at":
            continue
        x, z = e.value
        if box[0] <= x <= box[1] and box[2] <= z <= box[3]:
            own = e.value
            break
    mapped = own is not None
    j.record.add("peer_name", name.hex(), t,
                 value={"box": box, "mapped": mapped,
                        "own": own})
    names.put(name, ("where", f"peer{t}", box))
    return {"name": name, "box": box, "mapped": mapped}


def check_report(j, names: Names, payload: bytes, t: int,
                 within: int = 15) -> str:
    """用我自己的记录核对他的话。"""
    p = parse(payload)
    if p is None:
        return "unknown"
    _, box, what = p
    # 他说的"什么"必须是我这儿也有的词，否则无法核对
    w = names.get(what)
    if w is None or w[0] != "what":
        return "unknown"
    # 借用 check：把 where 换成一个指向他的框的临时名字
    names.table[b"peer"] = ("where", "peer", box)
    fake = b"peer" + what
    return check(j, fake, names, t, within=within)
