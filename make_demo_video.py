"""Render demo_v4 as an mp4: three first-person views + one god's-eye view.

No display needed. Frames are composed with PIL; the god view is a small 3D
matplotlib render; the first-person views come from world_v2.render_rgb.
"""
from __future__ import annotations

import io
import math
import pathlib
import shutil
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from mpl_toolkits.mplot3d import proj3d

from Body.core import Ard, Judgment
from run_three_agents import S0, S1, STARTS
from world_v2 import Agent, Source, World2, localize_sound2, render_rgb

FPS = 12
STEP_EVERY = 2
BG = (11, 14, 19)
FG = (232, 232, 234)
DIM = (138, 144, 153)
RED = (224, 87, 79)
COLORS = [(255, 169, 77), (63, 216, 200), (177, 151, 252)]
NAMES = ["A", "B", "C"]

CJK = "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"
LAT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
LATB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def mixed(d, xy, text, cjk, latin, fill):
    x, y = xy
    for ch in text:
        f = latin if ord(ch) < 128 else cjk
        d.text((x, y), ch, font=f, fill=fill)
        x += f.getlength(ch)


def build_world():
    w = World2()
    w.plain = True
    w.leaves = []
    w.solids = [(np.array([S0[0], 1.0, 0.6]), 0.28),
                (np.array([S1[0], 1.0, 0.6]), 0.28)]
    w.solid_colors = {0: (200, 60, 50), 1: (200, 60, 50)}
    w.vibrators = {0: 5.0, 1: 5.0}
    srcs = [Source((S0[0], 1.0, S0[1]), 600.0, 1.0),
            Source((S1[0], 1.0, S1[1]), 900.0, 1.0)]
    return w, srcs


def simulate():
    """Sequential walk; record every STEP_EVERY-th state."""
    w, srcs = build_world()
    pos = [list(STARTS[i]) for i in range(3)]
    yaw = [0.0, 0.0, 0.0]
    touched = [None, None, None]
    frames = []

    def snap(phase, note):
        frames.append({"pos": [tuple(p) for p in pos], "yaw": list(yaw),
                       "touched": list(touched), "phase": phase, "note": note})

    for k in range(3):
        a = Agent(STARTS[k])
        a.yaw = 0.0
        est = []
        for s in srcs:
            loc = localize_sound2(w, a, tuple(float(v) for v in s.pos))
            est.append((loc["dist"], loc["x"], loc["z"]))
        pick = min(range(2), key=lambda i: est[i][0])
        target = (est[pick][1], est[pick][2])
        snap(f"{NAMES[k]} 听到了两个声源", f"选更近的：球 {pick}")
        n = 0
        for _ in range(260):
            dx = target[0] - float(a.pos[0])
            dz = target[1] - float(a.pos[1])
            if math.hypot(dx, dz) < 0.3:
                break
            a.yaw = math.atan2(dx, dz)
            a.step(0.05, 0.0, 0.8, w)
            w.step(0.05, a.pos, a.contacts)
            pos[k] = [float(a.pos[0]), float(a.pos[1])]
            yaw[k] = float(a.yaw)
            n += 1
            if n % STEP_EVERY == 0:
                snap(f"{NAMES[k]} 正在走向球 {pick}", "")
        for _ in range(16):
            if any(c[0] == "solid" for c in a.contacts):
                break
            a.step(0.05, 0.0, 0.4, w)
            w.step(0.05, a.pos, a.contacts)
            pos[k] = [float(a.pos[0]), float(a.pos[1])]
            yaw[k] = float(a.yaw)
            snap(f"{NAMES[k]} 伸手摸球", "")
        hit = None
        if any(c[0] == "solid" for c in a.contacts):
            cand = [(i, float(c[0]), float(c[2])) for i, (c, _r)
                    in enumerate(w.solids)]
            if cand:
                hit = min(cand, key=lambda t: math.hypot(
                    t[1] - float(a.pos[0]), t[2] - float(a.pos[1])))[0]
        touched[k] = hit
        snap(f"{NAMES[k]} 摸到了球 {hit}", "振动：有")
    return frames, w


def god_view(state):
    pos, touched = state["pos"], state["touched"]
    fig = plt.figure(figsize=(6.2, 3.3), dpi=100)
    fig.patch.set_facecolor("#0B0E13")
    ax = fig.add_subplot(111, projection="3d")
    ax.set_facecolor("#0B0E13")
    ax.set_xlim(-2.4, 2.4); ax.set_ylim(0, 2.0); ax.set_zlim(-3.4, 0.9)
    ax.set_box_aspect((4.8, 1.8, 4.3))
    ax.set_position([0.0, 0.0, 1.0, 1.0])
    ax.view_init(elev=24, azim=-68)
    ax.grid(False); ax.set_axis_off()

    for gx in np.arange(-2.5, 2.6, 0.5):
        ax.plot([gx, gx], [0, 0], [-3.4, 0.9], color="#171C24", lw=0.6)
    for gz in np.arange(-3.4, 1.0, 0.5):
        ax.plot([-2.5, 2.5], [0, 0], [gz, gz], color="#171C24", lw=0.6)

    u = np.linspace(0, 2 * np.pi, 24); v = np.linspace(0, np.pi, 14)
    for sx, sz in ((S0[0], S0[1]), (S1[0], S1[1])):
        ax.plot_surface(sx + 0.28 * np.outer(np.cos(u), np.sin(v)),
                        1.0 + 0.28 * np.outer(np.ones_like(u), np.cos(v)),
                        sz + 0.28 * np.outer(np.sin(u), np.sin(v)),
                        color="#E0574F", linewidth=0, alpha=0.95)

    for k in range(3):
        ax.scatter([pos[k][0]], [0.55], [pos[k][1]], s=110,
                   color=[c / 255 for c in COLORS[k]], depthshade=False)

    fig.canvas.draw()
    proj = ax.get_proj()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor="#0B0E13", dpi=100)
    plt.close(fig)
    buf.seek(0)
    img = Image.open(buf).convert("RGB")

    # labels, projected
    def to_px(x, y, z):
        x2, y2, _ = proj3d.proj_transform(x, y, z, proj)
        dx, dy = ax.transData.transform((x2, y2))
        return dx, 330 - dy * 330 / 720 * 0  # placeholder, fixed below

    return img, (ax, proj)


def draw(state, rules, final=False):
    canvas = Image.new("RGB", (1280, 720), BG)
    d = ImageDraw.Draw(canvas)

    f_big = font(CJK, 30); d_big = font(LATB, 30)
    f_mid = font(CJK, 18); d_mid = font(LAT, 18)
    f_sm = font(CJK, 15); d_sm = font(LAT, 15)

    mixed(d, (24, 18), "SparkAgent V4.0  |  三主体实验", f_big, d_big, FG)

    # --- three first-person views -------------------------------------
    panel_w, panel_h = 400, 300
    for k in range(3):
        x0 = 20 + k * 420
        y0 = 62
        raw = render_rgb(state_world, (state["pos"][k][0], state["pos"][k][1]),
                         state["yaw"][k], w=96, h=72)
        im = Image.frombytes("RGB", (96, 72), raw).resize((panel_w, panel_h),
                                                          Image.NEAREST)
        canvas.paste(im, (x0, y0))
        d.rectangle([x0 - 1, y0 - 1, x0 + panel_w, y0 + panel_h],
                    outline=COLORS[k], width=2)
        mixed(d, (x0 + 8, y0 + 8), f"{NAMES[k]} 的视角", f_sm, d_sm, COLORS[k])
        if state["touched"][k] is not None:
            mixed(d, (x0 + panel_w - 110, y0 + 8), f"球 {state['touched'][k]}",
                  f_sm, d_sm, FG)

    # --- god view -----------------------------------------------------
    gx0, gy0 = 20, 380
    gimg, (ax, proj) = god_view(state)
    gimg = gimg.resize((620, 330), Image.LANCZOS)
    canvas.paste(gimg, (gx0, gy0))
    d.rectangle([gx0 - 1, gy0 - 1, gx0 + 620, gy0 + 330],
                outline=(40, 48, 60), width=1)
    mixed(d, (gx0 + 8, gy0 + 6), "上帝视角", f_sm, d_sm, DIM)
    for k in range(3):
        mixed(d, (gx0 + 8 + k * 22, gy0 + 330 - 26), NAMES[k],
              f_sm, d_sm, COLORS[k])

    # --- text panel ---------------------------------------------------
    tx = 660
    mixed(d, (tx, 380), state["phase"], f_mid, d_mid, FG)
    if state["note"]:
        mixed(d, (tx, 408), state["note"], f_sm, d_sm, DIM)
    mixed(d, (tx, 440), "已摸到：" + ", ".join(
        str(t) if t is not None else "-" for t in state["touched"]), f_sm, d_sm, FG)

    if final:
        lines = [
            "分布：" + str([t if t is not None else "-" for t in state["touched"]]),
            "覆盖：" + ("两个声源都摸到"
                       if len({t for t in state["touched"] if t is not None}) == 2
                       else "只覆盖一个"),
            "两两一致：%d/3 对" % sum(
                1 for i in range(3) for j in range(i + 1, 3)
                if state["touched"][i] == state["touched"][j] is not None),
            "",
            "V4.0：开缺口 %+d；有据否定 %+d" % (rules["after_open"], rules["after_close"]),
            "空理由被拒 %s；不相等记 U %d 条" % (rules["refused"], rules["u"]),
        ]
        y = 500
        for i, line in enumerate(lines):
            if not line:
                y += 10
                continue
            mixed(d, (tx, y), line, f_mid if i < 3 else f_sm,
                  f_mid if False else (d_mid if i < 3 else d_sm),
                  FG if i < 3 else DIM)
            y += 28
        mixed(d, (tx, 648), "每帧：A/B/C 第一视角 + 上帝视角", f_sm, d_sm, DIM)
    return canvas


def four_rules():
    j = Judgment(Ard())
    gap = j.judge_part("F", 0, "u0", b"\x01" * 16)[1]
    after_open = j.reward_total()
    empty = j.affirm("R", 1, key="because I said so")
    refused = j.negate(gap, empty, t=1) is None
    why = j.affirm("R", 2, key="covered", grounds=list(gap.grounds))
    j.negate(gap, why, t=2)
    after_close = j.reward_total()
    j2 = Judgment(Ard())
    j2.judge_part("F", 0, "a", b"aaaa")
    j2.judge_part("F", 1, "b", b"bbbb")
    u = len([i for i in j2.ard.indexes if i.kind == "U"])
    return {"after_open": after_open, "after_close": after_close,
            "refused": refused, "u": u}


state_world = None


def main() -> None:
    global state_world
    frames, state_world = simulate()
    rules = four_rules()

    out = pathlib.Path("frames")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir()
    for i, st in enumerate(frames):
        draw(st, rules, final=(i == len(frames) - 1)).save(out / f"{i:04d}.png")
    draw(frames[-1], rules, final=True).save("demo_v4_preview.png")

    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS),
                    "-i", str(out / "%04d.png"), "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-crf", "20", "demo_v4.mp4"], check=True)
    shutil.rmtree(out)
    print("frames", len(frames), "-> demo_v4.mp4")


if __name__ == "__main__":
    main()
