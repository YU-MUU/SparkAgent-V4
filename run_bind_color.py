"""多模态：颜色负责"谁是谁"，运动负责"跟不跟着动"。

两个颜色不同的实体贴在一起：
    颜色在画面里直接给出对应，不需要从光流里猜谁是谁
    推红球，看绿球的像心有没有一起走
"""
from __future__ import annotations

import numpy as np

from world_v2 import Agent, World2, render_rgb

W, H, FOV = 128, 96, 1.2


def centroids(w, a):
    """红、绿两个色块在画面里的位置。"""
    rgb = np.frombuffer(render_rgb(w, (float(a.pos[0]), float(a.pos[1])),
                                   float(a.yaw), 0.0, W, H, FOV),
                        dtype=np.uint8).reshape(H, W, 3).astype(int)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    red = (r > 120) & (r > g + 40) & (r > b + 40)
    green = (g > 110) & (g > r + 30) & (g > b + 20)
    out = {}
    for name, mask in (("红", red), ("绿", green)):
        ys, xs = np.where(mask)
        out[name] = (float(xs.mean()), float(ys.mean())) if len(xs) else None
    return out


def main() -> None:
    for tag, coupled in (("一起动", True), ("只动一个", False)):
        w = World2()
        w.plain = True
        w.solids = [(np.array([-0.36, 1.0, 0.9]), 0.32),
                    (np.array([0.36, 1.0, 0.9]), 0.32)]
        a = Agent((0.0, -0.9))
        a.yaw = 0.0
        c0 = centroids(w, a)
        # 推红球
        w.solids[0][0][0] += 0.12
        if coupled:
            w.solids[1][0][0] += 0.12
        c1 = centroids(w, a)
        dr = (c1["红"][0] - c0["红"][0]) if c0["红"] and c1["红"] else 0.0
        dg = (c1["绿"][0] - c0["绿"][0]) if c0["绿"] and c1["绿"] else 0.0
        print(f"{tag}: 红块移动 {dr:+.2f} px  绿块移动 {dg:+.2f} px  "
              f"{'跟着动 → 同一个整体' if dg != 0.0 else '没跟着动 → 两个整体'}")


if __name__ == "__main__":
    main()
