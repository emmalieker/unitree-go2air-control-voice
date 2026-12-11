"""
make_command_table.py - writes the README's "All commands" table from COMMANDS in go2_voice.py,
so the README always lists exactly the phrases the script listens for. One row per action:
Latin-script languages | other scripts (Japanese with romaji) | action GIF.

Run: python3 docs/make_command_table.py   (rewrites README.md between the COMMANDS-TABLE markers)

Author: Emma L. D. Lieker, 2026-12-10, Version 1.2.1
"""
import ast
import os
import re

# ---- Master values ------------------------------------------------------------
LEFT_LANGS  = ["en", "de", "it", "es", "fr", "nl", "pt", "pl"]   # Latin script
RIGHT_LANGS = ["jp", "zh", "ko", "ru", "hi"]                     # other scripts
LANG_NAMES  = {"en": "EN", "de": "DE", "it": "IT", "es": "ES", "fr": "FR", "nl": "NL", "pt": "PT",
               "pl": "PL", "jp": "JA", "zh": "ZH", "ko": "KO", "ru": "RU", "hi": "HI"}
GIFS        = {"Soft emergency stop": "damping.gif", "Reset / Stand up from a fall": "stand_up.gif",
               "Sit Down": "sit_down.gif", "Locking Posture / prone": "lock_posture.gif",
               "Shake Hands": "shake_hands.gif", "Greet": "greet.gif", "Love": "love.gif",
               "Stretch": "stretch.gif", "Dance": "dance.gif",
               "Pounce": "pounce.gif", "Jump Forward": "jump_forward.gif",
               "Turn left in place": "turn_left.gif", "Turn right in place": "turn_right.gif",
               "Walk forward": "walk_forward.gif", "Walk backward": "walk_backward.gif",
               "Head light ON (API)": "head_light_on.png",
               "Head light OFF (API)": "head_light_off.png"}   # in docs/actions/; others: no GIF
GIF_HEIGHT  = 110
NOTES       = {"Soft emergency stop": "soft e-stop: the dog collapses", "Halt": "ends a turn or walking",
               "Dance": "move mode", "Jump Forward": "move mode",
               "Pounce": "move mode; may not work over Wi-Fi (so far only from the physical remote)",
               "Turn left in place": "move mode",
               "Turn right in place": "move mode", "Walk forward": "move mode, until stop",
               "Walk backward": "move mode, until stop", "Faster": "while walking", "Slower": "while walking",
               "Switch language": "listen to this language only"}
START, END  = "<!-- COMMANDS-TABLE:START -->", "<!-- COMMANDS-TABLE:END -->"
# ---------------------------------------------------------------------------------
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
src = open(os.path.join(_ROOT, "go2_voice.py"), encoding="utf-8").read()
cmds = next(ast.literal_eval(n.value) for n in ast.walk(ast.parse(src))
            if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "COMMANDS")
jp_block = src[src.index('    "jp": {'):]
romaji = {m.group(1): re.split(r"[,:]", m.group(2))[0].strip()
          for m in re.finditer(r'^\s+"([^"]+)":\s+"[^"]+",\s*#\s*(.+)$', jp_block[:jp_block.index("\n    },")], re.M)}
switch = next((ast.literal_eval(n.value) for n in ast.walk(ast.parse(src))
               if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "LANG_WORDS"), {})
for lang, ps in switch.items():                     # "I speak ..." phrases as one more action row
    cmds.setdefault(lang, {}).update({p: "Switch language" for p in ps})
romaji.update({"にほんご はなします": "nihongo hanashimasu"})
actions = list(dict.fromkeys(cmds["en"].values()))
for lang in cmds:                                   # actions only some languages have
    actions += [a for a in cmds[lang].values() if a not in actions]


def phrases(lang, action):
    ps = [p for p, a in cmds.get(lang, {}).items() if a == action]
    if lang == "jp":                               # group spellings that share a romaji
        groups = {}
        for p in ps:
            groups.setdefault(romaji.get(p, ""), []).append(p)
        return [" / ".join(g) + (f" <i>{r}</i>" if r else "") for r, g in groups.items()]
    return ps


def cell(langs, action):
    lines = [f"<b>{LANG_NAMES[l]}</b> " + " · ".join(phrases(l, action)) for l in langs if phrases(l, action)]
    return "<br>".join(lines)


rows = ["<table>",
        "<tr><th>Latin script</th><th>Other scripts (Japanese with romaji)</th><th>Action</th></tr>"]
for a in actions:
    gif = (f'<img src="docs/actions/{GIFS[a]}" height="{GIF_HEIGHT}" alt="{a}"><br>' if a in GIFS else "")
    note = f"<br><sub>{NOTES[a]}</sub>" if a in NOTES else ""
    rows.append(f'<tr><td>{cell(LEFT_LANGS, a)}</td><td>{cell(RIGHT_LANGS, a)}</td>'
                f'<td align="center">{gif}<b>{a}</b>{note}</td></tr>')
rows.append("</table>")
table = "\n".join(rows)

readme = os.path.join(_ROOT, "README.md")
text = open(readme, encoding="utf-8").read()
if START not in text:
    raise SystemExit(f"Add the markers {START} and {END} to README.md first.")
text = text[:text.index(START) + len(START)] + "\n" + table + "\n" + text[text.index(END):]
open(readme, "w", encoding="utf-8").write(text)
print(f"README.md: {len(actions)} actions x {len(cmds)} languages")
