"""身份不靠单一通道：视觉给外观与轨迹，听觉给频率，触觉给手感。

每个通道只在它能定的事上给结论；能定的通道一多，身份就稳。
"""
from __future__ import annotations


class Obs:
    def __init__(self, name, unit, seq=None, freq=None, slip=None):
        self.name = name
        self.unit = unit        # 视觉外观字节
        self.seq = seq          # 方向变化序列
        self.freq = freq        # 听觉：频率（None = 不发声）
        self.slip = slip        # 触觉：接触点是否滑动

    def __repr__(self):
        return self.name


def evidence(x: Obs, y: Obs) -> dict:
    ev = {}
    ev["视觉-外观"] = "同" if x.unit == y.unit else "异"
    if x.seq and y.seq:
        n = min(len(x.seq), len(y.seq))
        ev["视觉-轨迹"] = "连续" if all(x.seq[i] == y.seq[i]
                                        for i in range(n)) else "不连续"
    if x.freq and y.freq:
        ev["听觉-频率"] = "同" if x.freq == y.freq else "异"
    if x.slip is not None and y.slip is not None:
        ev["触觉-手感"] = "同" if x.slip == y.slip else "异"
    return ev


def decide(ev: dict) -> str:
    decisive = [v for k, v in ev.items() if k in ("听觉-频率", "触觉-手感")]
    if "异" in decisive:
        return "不同（听觉/触觉否定）"
    if decisive and all(v == "同" for v in decisive):
        return "同一个（听觉/触觉确认）"
    traj = ev.get("视觉-轨迹")
    if traj == "连续":
        return "同一个（轨迹）"
    if traj == "不连续":
        return "不同（轨迹）"
    return "说不清（只剩外观）"


def main() -> None:
    # 两个同外观的球：一个响（600Hz），一个不响
    a = Obs("A", b"\x01\x02", [(1, 1)], freq=600)
    b = Obs("B", b"\x01\x02", [(-1, -1)], freq=None)
    print("同外观 + 一个发声:", evidence(a, b), "→", decide(evidence(a, b)))

    # 两个都发声，频率不同
    c = Obs("C", b"\x03", [(1, 0)], freq=600)
    d = Obs("D", b"\x03", [(1, 0)], freq=880)
    print("同外观 + 频率不同:", evidence(c, d), "→", decide(evidence(c, d)))

    # 都不发声，靠触觉
    e = Obs("E", b"\x04", slip=True)
    f = Obs("F", b"\x04", slip=False)
    print("同外观 + 手感不同:", evidence(e, f), "→", decide(evidence(e, f)))

    # 三样都没有区分力
    g = Obs("G", b"\x05")
    h = Obs("H", b"\x05")
    print("全都一样:", evidence(g, h), "→", decide(evidence(g, h)))


if __name__ == "__main__":
    main()
