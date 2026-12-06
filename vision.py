"""预处理里用到的、由数据决定的阈值。

只有一个：Otsu 分割。阈值不是常数，是每次从直方图里算出来的。
"""
from __future__ import annotations

import numpy as np


def otsu(img: np.ndarray) -> int:
    """最大类间方差的分割点。数据自己给出的阈值。"""
    vals = img.astype(np.uint8).ravel()
    hist = np.bincount(vals, minlength=256).astype(float)
    total = hist.sum()
    if total == 0:
        return 128
    omega = np.cumsum(hist) / total
    mu = np.cumsum(hist * np.arange(256)) / total
    mu_t = mu[-1]
    denom = omega * (1.0 - omega)
    denom[denom == 0] = 1e-12
    sigma = (mu_t * omega - mu) ** 2 / denom
    return int(np.argmax(sigma))
