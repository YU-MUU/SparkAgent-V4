"""符号化改用传感器自己的格子。

灰度/颜色是 8 bit → 一格 1；像素变化数 → 一格 1 个像素；
声级没有格子 → 不参与种类。
"""
from __future__ import annotations

import hashlib

import numpy as np

from Body.core import Ard, Judgment
from probe_engine import (sensor_color_int, sensor_gray_int, symbolize)
from world_v2 import Agent, World2


def look(j, sensors, pos, t0, ticks, w, a):
    for i in range(ticks):
        cur = {}
        if "gray" in sensors:
            cur.update(sensor_gray_int(w, a))
        if "color" in sensors:
            cur.update(sensor_color_int(w, a))
        for k, v in cur.items():
            code = symbolize(k, v)
            if code is None:
                continue
            lab = "E_" + hashlib.sha1(repr((k, code)).encode()).hexdigest()[:10]
            j.record.add(lab, f"{t0+i}:{k}", t0 + i, value=pos)


def main() -> None:
    w = World2()
    w.plain = True
    red = (np.array([-1.2, 1.0, 1.6]), 0.45)
    green = (np.array([1.2, 1.0, 1.6]), 0.45)
    a = Agent((0.0, 0.0))
    for tag, sensors in (("只有灰度", ["gray"]),
                         ("加上颜色", ["gray", "color"])):
        j = Judgment(Ard())
        w.solids = [red]
        a.yaw = np.arctan2(-1.2, 1.6)
        look(j, sensors, (-1.2, 1.6), 0, 6, w, a)
        w.solids = [green]
        a.yaw = np.arctan2(1.2, 1.6)
        look(j, sensors, (1.2, 1.6), 10, 6, w, a)
        vs = j.propose_from_cooccurrence(t=20)
        print(f"{tag}: 变量 {len(vs)} 个")
        for v in vs:
            print(f"   位置 {tuple(round(x,1) for x in v['region'])}  "
                  f"种类 {len(v['kinds'])} 个")


if __name__ == "__main__":
    main()
