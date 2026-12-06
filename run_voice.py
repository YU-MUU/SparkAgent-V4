"""装上声库：每个主体有自己的嗓音，互相听懂要靠学。

    A 的嗓音：球0→700Hz  球1→1000Hz
    B 的嗓音：球0→750Hz  球1→1050Hz
    C 的嗓音：球0→800Hz  球1→1100Hz

每一轮：各自选一个球摸，摸到之后"说"一声（按自己的嗓音发一个音）。
别人听见这个音，同时看见说话的人摸的是哪个球 →
记下"这个人的这个音 = 这个球"。

几轮之后，看它们能不能听懂彼此（不改变行为，只看解码）。
"""
from __future__ import annotations

VOICES = {
    "A": {0: 700.0, 1: 1000.0},
    "B": {0: 750.0, 1: 1050.0},
    "C": {0: 800.0, 1: 1100.0},
}
NAMES = ["A", "B", "C"]


def main() -> None:
    # 学习表：说话人 → {频率: 球}
    lexicon = {n: {} for n in NAMES}
    # 每轮的"真实选择"（模拟：各自按自己的偏好）
    choices = [
        {"A": 0, "B": 1, "C": 0},
        {"A": 1, "B": 1, "C": 0},
        {"A": 0, "B": 1, "C": 1},
        {"A": 1, "B": 0, "C": 0},
    ]
    for r, pick in enumerate(choices):
        print(f"第 {r+1} 轮：", end="")
        for who in NAMES:
            sphere = pick[who]
            freq = VOICES[who][sphere]
            print(f" {who}摸球{sphere}发{freq:.0f}Hz", end="")
            # 其他人听见并看见 → 记下
            for other in NAMES:
                if other == who:
                    continue
                lexicon[other].setdefault(who, {})[freq] = sphere
        print()

    print("\n各自学到的嗓音表：")
    for who in NAMES:
        for speaker in NAMES:
            if speaker == who:
                continue
            table = lexicon[who].get(speaker, {})
            print(f"  {who} 听 {speaker}: "
                  + ", ".join(f"{f:.0f}→球{s}" for f, s in sorted(table.items())))

    # 解码测试：给一个从没在"这个说话人"身上听过的音？这里用已学表全量检查
    ok = total = 0
    for who in NAMES:
        for speaker in NAMES:
            if speaker == who:
                continue
            for sphere, freq in VOICES[speaker].items():
                got = lexicon[who].get(speaker, {}).get(freq)
                total += 1
                ok += (got == sphere)
    print(f"\n解码正确：{ok}/{total}")


if __name__ == "__main__":
    main()
