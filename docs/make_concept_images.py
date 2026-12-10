"""
make_concept_images.py - README concept images for go2_voice: a speech bubble with the
command in English, Japanese and German -> the action GIF (rendered in the digital twin).
Writes docs/voice_<command>.gif (animated, README size) and docs/voice_concept.png (2x2 overview).

Run: python3 docs/make_concept_images.py [SRC_GIF_DIR] [OUT_DIR]
Needs Pillow, the Inter font and a Japanese font (paths in the master values).

Author: Emma L. D. Lieker, 2026-12-08, Version 1.0.0
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont
_HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(_HERE, "..", "..", "action_photos", "high_res")
OUT = sys.argv[2] if len(sys.argv) > 2 else _HERE
S = 2                                   # render scale (crisp on retina)
W, H, DOG_H, STEP = 560, 200, 180, 2    # card size (1x), dog height, keep every STEP-th frame
INK, MUTED, LINE, BG, ACC = (30, 33, 40), (110, 116, 128), (205, 210, 218), (255, 255, 255), (40, 110, 200)
LAT = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
LATR = "/usr/share/fonts/opentype/inter/Inter-Regular.otf"
JA = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
CMDS = [  # (file, action, EN, (JA, romaji), DE)
    ("sit_down", "Sit Down", "sit", ("おすわり", "osuwari"), "Sitz"),
    ("love", "Love", "show me love", ("だいすき", "daisuki"), "Hab dich lieb"),
    ("shake_hands", "Shake Hands", "shake hands", ("おて して", "ote shite"), "Pfote"),
    ("damping", "Damping (soft e-stop)", "down", ("ダウン", "daun"), "Platz"),
]
f = lambda p, s: ImageFont.truetype(p, s * S)

def card(cmd, dog):
    _, action, en, (ja, ro), de = cmd
    im = Image.new("RGB", (W * S, H * S), BG); d = ImageDraw.Draw(im)
    # speech bubble
    bx0, by0, bx1, by1 = 14 * S, 22 * S, 250 * S, 150 * S
    d.rounded_rectangle((bx0, by0, bx1, by1), 18 * S, fill=(244, 247, 252), outline=LINE, width=2 * S)
    d.polygon([(40 * S, by1 - S), (64 * S, by1 - S), (34 * S, 176 * S)], fill=(244, 247, 252))
    d.line([(40 * S, by1), (34 * S, 176 * S), (64 * S, by1)], fill=LINE, width=2 * S)
    rows = [("EN", en, LAT, None), ("JA", ja, JA, ro), ("DE", de, LAT, None)]
    for i, (tag, word, font, sub) in enumerate(rows):
        y = by0 + (14 + 38 * i) * S
        d.rounded_rectangle((bx0 + 12 * S, y + 4 * S, bx0 + 42 * S, y + 22 * S), 5 * S, fill=ACC)
        d.text((bx0 + 27 * S, y + 13 * S), tag, font=f(LAT, 11), fill=BG, anchor="mm")
        d.text((bx0 + 52 * S, y + 13 * S), f"“{word}”" if font == LAT else word,
               font=f(font, 20), fill=INK, anchor="lm")
        if sub:
            tw = d.textlength(word, font=f(font, 20))
            d.text((bx0 + 58 * S + tw, y + 14 * S), sub, font=f(LATR, 13), fill=MUTED, anchor="lm")
    # arrow + action label
    ax0, ax1, ay = 262 * S, 312 * S, 86 * S
    d.line([(ax0, ay), (ax1, ay)], fill=MUTED, width=3 * S)
    d.polygon([(ax1 + 10 * S, ay), (ax1 - 2 * S, ay - 7 * S), (ax1 - 2 * S, ay + 7 * S)], fill=MUTED)
    d.text((W * S - 14 * S, (H - 12) * S), action, font=f(LAT, 13), fill=INK, anchor="rm")
    # dog
    dw = round(dog.width * DOG_H * S / dog.height)
    if dw > 220 * S:
        dog = dog.resize((220 * S, round(dog.height * 220 * S / dog.width)), Image.LANCZOS)
    else:
        dog = dog.resize((dw, DOG_H * S), Image.LANCZOS)
    x = (W - 14) * S - dog.width - (220 * S - dog.width) // 2
    im.paste(dog, (x, (H * S - 24 * S - dog.height) // 2 + 4 * S), dog)
    return im

def frames(name):
    g = Image.open(f"{SRC}/{name}.gif"); out = []
    for i in range(0, g.n_frames, STEP):
        g.seek(i); out.append(g.convert("RGBA"))
    return out, g.info.get("duration", 60) * STEP

stills = []
for cmd in CMDS:
    fr, dur = frames(cmd[0])
    cards = [card(cmd, x) for x in fr]
    half = [c.resize((W, H), Image.LANCZOS) for c in cards]           # README size, 1x
    half[0].save(f"{OUT}/voice_{cmd[2].replace(' ', '_')}.gif", save_all=True, append_images=half[1:],
                 duration=dur, loop=0, optimize=True)
    pick = {"sit_down": len(cards) - 1, "damping": len(cards) - 1}.get(cmd[0], len(cards) // 2)
    stills.append(cards[pick])
# static overview PNG (2 x 2) with title
TW, TH = W * 2 + 20, H * 2 + 90
ov = Image.new("RGB", (TW * S, TH * S), BG); d = ImageDraw.Draw(ov)
d.text((TW * S // 2, 30 * S), "Say a command in English, Japanese or German", font=f(LAT, 22), fill=INK, anchor="mm")
d.text((TW * S // 2, 58 * S), "offline speech recognition (Vosk)  →  virtual remote press over Wi-Fi  →  the Go2 acts",
       font=f(LATR, 14), fill=MUTED, anchor="mm")
for k, c in enumerate(stills):
    x, y = (5 + (k % 2) * (W + 10)) * S, (80 + (k // 2) * H) * S
    ov.paste(c, (x, y))
d.line([(TW * S // 2, 84 * S), (TW * S // 2, (TH - 8) * S)], fill=LINE, width=S)
d.line([(10 * S, (80 + H) * S), ((TW - 10) * S, (80 + H) * S)], fill=LINE, width=S)
ov.save(f"{OUT}/voice_concept.png", optimize=True)
print("done")
