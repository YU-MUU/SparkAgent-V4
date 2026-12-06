"""在已知的注视点附近量方向变化（绕开"找块"这一步）。

    横移    patch 在前后帧之间的平移
    远近    投影宽度的变化（宽度 ∝ 1/深度）
两个球：一个向右且变大，一个向左且变小。
"""
from __future__ import annotations

import math

import numpy as np

from world_v2 import Agent, World2, render

W, H = 128, 96
FOV = 1.1
PATCH = 20
SEARCH = 10


def frame(w, a):
    return np.frombuffer(render(w, (float(a.pos[0]), float(a.pos[1])),
                                float(a.yaw), 0.0, W, H, FOV),
                         dtype=np.uint8).reshape(H, W).astype(float)


def project(pos, cam=(-3.0, 0.0), fov=FOV):
    """世界坐标 → 图像 x 与投影宽度。"""
    dx = pos[0] - cam[1]
    dz = pos[2] - cam[0] * -1.0 - (-3.0) + 3.0   # 深度 = pos.z - (-3.0)
    depth = pos[2] + 3.0
    bearing = math.atan2(dx, depth)
    x = W / 2 + bearing / fov * W
    width = 2 * 0.30 / max(depth, 0.1) * (W / 2) / math.tan(fov / 2)
    return x, width


def shift(f1, f2, x):
    x0 = max(0, int(x) - PATCH // 2)
    x1 = min(W, x0 + PATCH)
    rows = slice(H // 4, 3 * H // 4)
    best, bd = 0, 1e18
    for s in range(-SEARCH, SEARCH + 1):
        a0, a1 = x0 + s, x1 + s
        if a0 < 0 or a1 > W:
            continue
        err = float(np.abs(f2[rows, a0:a1] - f1[rows, x0:x1]).mean())
        if err < bd:
            bd, best = err, s
    return best


def main() -> None:
    w = World2()
    w.plain = True
    a = Agent((0.0, -3.0))
    a.yaw = 0.0
    p1 = [-0.6, 1.0, 1.4]
    p2 = [0.6, 1.0, 2.6]
    w.solids = [(np.array(p1), 0.30), (np.array(p2), 0.30)]
    f1 = frame(w, a)

    q1 = [p1[0] + 0.25, 1.0, p1[2] - 0.25]
    q2 = [p2[0] - 0.25, 1.0, p2[2] + 0.25]
    w.solids[0][0][:] = np.array(q1)
    w.solids[1][0][:] = np.array(q2)
    f2 = frame(w, a)

    for name, before, after in (("左球", p1, q1), ("右球", p2, q2)):
        x1, w1 = project(before)
        x2, w2 = project(after)
        dx = shift(f1, f2, x1)
        print(f"{name}: 投影 x {x1:6.1f}→{x2:6.1f}  宽 {w1:4.1f}→{w2:4.1f}  "
              f"patch 横移 {dx:+d}px  "
              f"→ {'向右' if dx > 0 else '向左' if dx < 0 else '不横移'}，"
              f"{'变大(靠近)' if w2 > w1 + 0.05 else '变小(远离)' if w2 < w1 - 0.05 else '大小不变'}")


if __name__ == "__main__":
    main()
