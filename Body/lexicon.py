"""词表：只给实验者看，不进系统。

系统记录里存的是 label（由"怎么观察"这件事的字节摘要得来）。
我们的词（moves / blocks / pushes / self_moved）只在这张表里，
用来读记录、写实验脚本。任何情况下都不把它写进 Ard 或 R 区。
"""
from __future__ import annotations

import hashlib
import math

# 每个性质的"观察方式"——这才是它真正的定义
DEFS = {
    "moves_things": ("touch", "frame", "no-command"),
    "blocks": ("command-forward", "frame", "pressure"),
    "pushes": ("pressure", "no-command", "frame"),
    "self_moved": ("frame", "sign-flip"),
}

LABEL = {w: "L_" + hashlib.sha1(repr(d).encode()).hexdigest()[:10]
         for w, d in DEFS.items()}
WORD = {v: k for k, v in LABEL.items()}

M = LABEL["moves_things"]
B = LABEL["blocks"]
PU = LABEL["pushes"]
S = LABEL["self_moved"]
ALL = (M, B, PU, S)


def label(word: str) -> str:
    return LABEL[word]


def word(lab: str) -> str:
    return WORD.get(lab, lab)


# ---------------------------------------------------------------- 检验规格
# 每个 label 自带：该做什么动作、看哪些通道、怎么从观察里读出结论。
# 核心不认这些名字，只认这份表；表是"我们的解释"，放在系统外。

def _moves(o):
    return o["motion"] > 0


def _same_side(a, b):
    """两个方向在同一侧（夹角小于 90°）——用符号判断，不用阈值。"""
    return math.cos(math.radians(a - b)) > 0


def _front(a):
    """压力在身体的前半面：与朝向的夹角小于 90°。"""
    return math.cos(math.radians(a)) > 0


def _blocks(o):
    # 压着，而且那个东西在接触点上一动不动
    return o["pressed"] and _front(o["p_ang"]) and o["slip"] == 0


def _pushes(o):
    # 压着，而且接触点在滑动：对方自己在动
    return (o["pressed"] and _front(o["p_ang"])
            and o["slip"] > 0 and _same_side(o["m_ang"], o["p_ang"]))


def _self_moved(o):
    return o["signs"] == 3


SPEC = {
    M:  {"action": "still", "pred": _moves},
    B:  {"action": "fwd",   "pred": _blocks},
    PU: {"action": "still", "pred": _pushes},
    S:  {"action": "still", "pred": _self_moved},
}
