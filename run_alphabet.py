"""声库：字母和数字各有各的音，句子就是一串音。

    a → 500Hz, b → 530Hz, …, 0 → 1400Hz
说的人把一句话变成一串音；听的人按同一张表还原成字。
"""
from __future__ import annotations

ALPHA = "abcdefghijklmnopqrstuvwxyz0123456789 "
BASE = 500.0
STEP = 30.0
TONE = {ch: BASE + STEP * i for i, ch in enumerate(ALPHA)}
INV = {f: ch for ch, f in TONE.items()}


def speak(text: str) -> list[float]:
    return [TONE[ch] for ch in text if ch in TONE]


def listen(tones: list[float]) -> str:
    return "".join(INV.get(round(f, 1), "?") for f in tones)


def main() -> None:
    msgs = {
        "A": "i took b0",
        "B": "i will take a1",
        "C": "i hear you",
    }
    for who, text in msgs.items():
        tones = speak(text)
        print(f"{who} 说：{text!r}")
        print(f"  音：{len(tones)} 个，前六个 "
              f"{[round(t) for t in tones[:6]]} Hz")
        print(f"  别人听成：{listen(tones)!r}")

    # 乱序噪声：丢一个音、插一个噪声
    tones = speak("i took b0")
    broken = [tones[0]] + tones[2:]
    print(f"\n丢一个音后：{listen(broken)!r}（缺字处显示 ?）")
    noisy = tones + [1234.0]
    print(f"多一个音后：{listen(noisy)!r}（末尾显示 ?）")


if __name__ == "__main__":
    main()
