"""双主体（V3.7）：两个一样的球，一个在响。

每个主体独立地：
    听 → 定位出声的方向 → 走过去 → 摸一下 → 有振动才是它
然后比较两个人最后摸到的是不是同一个球。
对照组：声源处没有球 → 两个人都应当记"说不清"，而不是硬指一个。
"""
from __future__ import annotations

import math

import numpy as np

from world_v2 import Agent, Sensors, Source, World2, localize_sound2

A_POS = (-0.55, 0.6)
B_POS = (0.55, 0.6)


def run_agent(w, start, src):
    a = Agent(start)
    a.yaw = 0.0
    loc = localize_sound2(w, a, tuple(float(v) for v in src.pos))
    target = (loc["x"], loc["z"])
    for _ in range(200):
        dx = target[0] - float(a.pos[0])
        dz = target[1] - float(a.pos[1])
        if math.hypot(dx, dz) < 0.3:
            break
        a.yaw = math.atan2(dx, dz)
        a.step(0.05, 0.0, 0.8, w)
        w.step(0.05, a.pos, a.contacts)
    # 摸一下：朝最近的实体再走几步
    touched = None
    cand = [(float(c[0]), float(c[2])) for c, _r in w.solids]
    if cand:
        cx, cz = min(cand, key=lambda p: math.hypot(p[0] - target[0],
                                                    p[1] - target[1]))
        for _ in range(12):
            a.yaw = math.atan2(cx - float(a.pos[0]), cz - float(a.pos[1]))
            a.step(0.05, 0.0, 0.6, w)
            w.step(0.05, a.pos, a.contacts)
            for kind, i in a.contacts:
                if kind == "solid":
                    touched = i
                    break
            if touched is not None:
                break
    vib = Sensors.vibration(a, w)
    return {"target": target, "touched": touched, "vibration": vib}


def expr(with_sphere=True):
    w = World2()
    w.plain = True
    w.leaves = []
    w.solids = [(np.array([A_POS[0], 1.0, A_POS[1]]), 0.28),
                (np.array([B_POS[0], 1.0, B_POS[1]]), 0.28)]
    w.solid_colors = {0: (200, 60, 50), 1: (200, 60, 50)}
    src_pos = (A_POS[0], 1.0, A_POS[1] - 0.45) if with_sphere else (0.0, 1.0, 1.6)
    src = Source(src_pos, 600.0, 1.0)
    w.vibrators = {0: 5.0} if with_sphere else {}
    if not with_sphere:
        w.solids = []
    return w, src


def main() -> None:
    for tag, with_sphere in (("声源在一个球上", True), ("声源处没有球", False)):
        w, src = expr(with_sphere)
        ra = run_agent(w, (0.0, -3.0), src)
        rb = run_agent(w, (2.6, -2.4), src)
        print(f"\n{tag}")
        print(f"  A: 走到 ({ra['target'][0]:.2f},{ra['target'][1]:.2f}) "
              f"摸到 {ra['touched']} 振动 {ra['vibration']:.1f}")
        print(f"  B: 走到 ({rb['target'][0]:.2f},{rb['target'][1]:.2f}) "
              f"摸到 {rb['touched']} 振动 {rb['vibration']:.1f}")
        if ra["touched"] is None or rb["touched"] is None:
            print("  共同指称：都说不清（没有摸到东西）")
        else:
            same = ra["touched"] == rb["touched"]
            print(f"  共同指称：{'成立' if same else '不成立'}"
                  f"（{'同一个球' if same else '不同的球'}）")
            print(f"  是不是发声的那个："
                  f"A {ra['vibration'] > 0}  B {rb['vibration'] > 0}")


if __name__ == "__main__":
    main()
