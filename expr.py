"""表述层：名字、句子、复读、核对。

先验只有两条，写在这里：
    一  名字定长 4 字节
    二  句子 = 名字(哪里) + 名字(什么)，并置

不给词表、不给语法、不给词义。
"""
from __future__ import annotations

import hashlib
import struct

NAME_LEN = 4


def _h(payload: bytes) -> bytes:
    return hashlib.sha256(payload).digest()[:NAME_LEN]


def name_of(obj) -> bytes:
    """把任意 grounds 压成 4 字节名字。同样的 grounds → 同样的名字。"""
    return _h(repr(obj).encode("utf-8", "replace"))


class Names:
    """名字 → 它指的是什么。系统不读这张表，只用来复读。"""

    def __init__(self) -> None:
        self.table: dict[bytes, tuple] = {}

    def put(self, name: bytes, ref: tuple) -> bytes:
        self.table[name] = ref
        return name

    def get(self, name: bytes):
        return self.table.get(name)


def say(j, names: Names, where_id: str, where_ref: tuple,
        what: str, t: int) -> bytes:
    """说一句话：把两个名字并置，记一条 R 记录。"""
    n_where = names.put(name_of(where_ref), ("where", where_id, where_ref))
    n_what = names.put(name_of(what), ("what", what))
    payload = n_where + n_what
    j.record.add("says", payload.hex(), t,
                 value={"where": where_id, "what": what,
                        "bytes": payload.hex()})
    return payload


def decode(names: Names, payload: bytes):
    """复读：把 8 字节拆回两个名字，再找回它们指的东西。"""
    if len(payload) != 2 * NAME_LEN:
        return None
    a, b = payload[:NAME_LEN], payload[NAME_LEN:]
    return names.get(a), names.get(b)


def check(j, payload: bytes, names: Names, t: int, within: int = 15) -> str:
    """核对一句话：它现在还算不算数。"""
    d = decode(names, payload)
    if d is None:
        return "unknown"
    where, what = d
    if where is None or what is None:
        return "unknown"
    _, _, box = where
    kind = what[1]
    x0, x1, z0, z1 = box

    def has(k, need: bool) -> bool:
        for e in reversed(j.record.events):
            if e.t < t - within:
                break
            if e.kind != k:
                continue
            x, z = e.value
            if x0 <= x <= x1 and z0 <= z <= z1:
                return True
        return False

    sound = has("sound_at", True)
    sight = has("sight_at", True)
    if kind == "sound":
        return "supported" if sound else "conflicted"
    if kind == "sound_no_sight":
        # 听见但没看见：两个条件都要成立
        if sound and not sight:
            return "supported"
        return "conflicted"
    return "supported" if has(f"{kind}_at", True) else "conflicted"


def reuse_rate(j) -> tuple:
    """句子内部部件被复用的比例。全 0 说明每次都在新造。"""
    parts = []
    for e in j.record.events:
        if e.kind == "says":
            p = bytes.fromhex(e.value["bytes"])
            parts.append((p[:NAME_LEN], p[NAME_LEN:]))
    if not parts:
        return 0.0, 0
    seen_where = {}
    seen_what = {}
    reused = 0
    for a, b in parts:
        if a in seen_where or b in seen_what:
            reused += 1
        seen_where[a] = seen_where.get(a, 0) + 1
        seen_what[b] = seen_what.get(b, 0) + 1
    return reused / len(parts), len(parts)


# ---------------------------------------------------------------- 接进 A/N
def utter(j, names: Names, where_id: str, where_ref: tuple,
          what: str, t: int):
    """说一句，并给它一条 A 侧的认识（可以被否定）。"""
    n_where = names.put(name_of(where_ref), ("where", where_id, where_ref))
    n_what = names.put(name_of(what), ("what", what))
    payload = n_where + n_what
    rid = j.record.add("says", payload.hex(), t,
                       value={"where": where_id, "what": what,
                              "bytes": payload.hex()})
    raw = j.record.by_id[rid].raw_id
    rec = j.affirm("R", t, key=payload, grounds=[raw] if raw else [])
    return payload, rec


def revise(j, rec, payload: bytes, names: Names, t: int,
           within: int = 5) -> str:
    """核对并据此修正这句话。返回这一次的核对结果。"""
    st = check(j, payload, names, t, within=within)
    if st == "conflicted" and rec.kind == "A":
        r = j.affirm("R", t, key=("no", payload), grounds=list(rec.grounds))
        j.negate(rec, r, t=t)
    elif st == "supported" and rec.kind == "N":
        r = j.affirm("R", t, key=("yes", payload))
        for old in j.reasons_of(rec):
            if old.kind == "A":
                j.negate(old, r, t=t)
        if j.standing_negation(rec) is False:
            j.reaffirm(rec, t=t)
    return st
