"""
go2_voice.py - drive the Unitree Go2 with spoken commands ("sit" -> it sits), with the same
safety MODES and action table as go2_keyboard.py / go2_gesture.py.

Audio from the laptop (Mac) microphone (default) or, experimentally, the dog's own microphone
over WebRTC (MIC_SOURCE; does NOT work on the Go2 Air: no audio in the 2026-12-11 test) goes to Vosk, an offline recogniser. Vosk runs with a restricted
grammar: it can only output the phrases in COMMANDS, or "[unk]" for anything else.
Several languages can listen at once (LANGUAGES, e.g. ["en", "jp"]): each gets its own
model and recogniser on the same audio, and a command in any of them fires.
A command fires only when a whole utterance is exactly one phrase and every word reaches
MIN_CONF (MIN_CONF_SHORT for short phrases). If several languages hear a command within
ARBITRATE_S, the one with the highest confidence wins (a near tie sends nothing). It is then sent as a virtual remote press on rt/wirelesscontroller (or via the
Sport / light API), like the action menu.

Commands: COMMANDS[language] maps each phrase -> an action label from ACTIONS (reference
table below the master block). Add, remove or reword phrases freely. A phrase with a word
the model does not know is dropped with a warning at start-up, so spelling variants
(e.g. お座り / おすわり) can be listed and the model keeps the ones it knows.
Japanese, Chinese and Korean phrases are matched with spaces ignored ("電気 つけ て" ==
"電気つけて"); with AUTO_SPLIT a phrase the model does not know as one word is split into
words it knows. List only ONE spelling per pronunciation: two spellings of the same sound
(大好き / だいすき) split the confidence (0.50 each) and neither fires.

Language switching (LANG_SWITCH): the dog starts listening to all LANGUAGES (LANG_START).
"i speak english" / "ich spreche deutsch" / にほんご はなします (nihongo hanashimasu) ...
(LANG_WORDS) switches to that language only, until another "I speak ..." phrase or key l.
While locked, the other languages really listen only for their "I speak ..." phrase (LOCKED_OTHERS
"switch", 1.7.7): they can no longer fire commands or stops (English speech heard as Japanese
ダウン -> Damping). "switch_stop" also keeps their stop phrases, "off" = only key l switches back.
The window always shows the language at the top and the phrases allowed right now.

Walking (move mode): "move forward" / "move backward" walk until "stop" (or WALK_MAX_M),
always starting at the slowest of WALK_SPEEDS_MPS; "faster" / "slower" change the step.
While walking or turning only stop, down, the turns and the walks are taken.
Default mapping: "down" -> Soft emergency stop (Damping, the dog collapses),
"stop" -> Halt (Sport API StopMove), both ignore busy and cooldown.
"stand up" / "reset" -> Reset (L2+X), "sit" / "sit down" -> Sit,
"shake hands" / "paw" -> Shake Hands, "hello" -> Greet, "show me love" -> Love, "stretch" -> Stretch,
"dance", "pounce" / "high five", "jump forward", "turn left", "turn right", "move forward", "move backward", "faster", "slower"
(move mode), "light on" / "light off".
The other languages use their usual dog commands (e.g. sitz / platz / pfote; おすわり / おて して).
Phrases other than English, German and Japanese are first drafts: have a native speaker check them.

Japanese cheat sheet (kanji for reading; the script listens for the kana form; romaji = pronunciation)
  ダウン                 daun              -> Soft emergency stop (Damping, collapses)
  止まれ / ストップ      tomare / sutoppu  -> Halt (StopMove)
  立って                 tatte             -> Stand up / Reset
  お座り                 osuwari           -> Sit
  お手して               ote shite         -> Shake hands / paw
  こんにちは             konnichiwa        -> Greet
  大好き                 daisuki           -> Love
  伸び                   nobi              -> Stretch
  ダンス                 dansu             -> Dance (move mode)
  とびかかれ / ジャンプ  tobikakare / janpu -> Pounce / Jump forward (move mode)
  すすめ                 susume            -> Walk forward (move mode)
  さがれ                 sagare            -> Walk backward (move mode)
  はやく / ゆっくり      hayaku / yukkuri  -> Faster / slower (while walking)
  左回り                 hidari-mawari     -> Turn left in place (move mode)
  右回り                 migi-mawari       -> Turn right in place (move mode)
  電気つけて             denki tsukete     -> Head light on
  電気消して             denki keshite     -> Head light off
  にほんご はなします    nihongo hanashimasu -> 日本語だけ聞く (listen to Japanese only)

Modes (as in the action menu, go2_keyboard.py)
  stationary : moves IN PLACE (no walking/jumping), plus everything in freeze.
  move       : walking, jumping, dancing, turns. Sent straight away: choosing move mode
               (m, then y) is the safety step (CONFIRM_MOVE = True adds a y per command).
  risky      : flips, handstand, two-leg moves. Only as DEFAULT_MODE, only with
               ALLOW_RISKY = True, approved in the terminal by typing
               RISKY_CONFIRM_WORD; key m never switches into it. Risky commands also
               wait for key y. No voice phrases are mapped to risky actions.
  freeze     : NO body motion. Only light, obstacle avoidance and buzzer.
  The start mode is approved in the terminal by typing 'yes'.
  Actions not allowed in the current mode are shown as "blocked" and not sent.

Keys (status window must be focused; keys send even in DRY_RUN)
  0 = DAMPING (L2+B, soft e-stop)   1 = Reset / Stand up from a fall (L2+X)   2 = Sit
  m = pick next mode, then y to approve   y = confirm   l = language (all -> each)   q / Esc = quit

Safety: clear area, nobody near the dog, physical remote in hand (L2+B = soft stop).
Voice is not an emergency stop: key 0 and the physical remote are. "stop" halts a turn
(StopMove) but cannot interrupt a remote-button action such as Dance.
Unitree app closed (only one WebRTC client at a time). DRY_RUN = True sends no voice commands.

Sources
  Vosk (offline ASR, grammar, per-word conf): https://alphacephei.com/vosk/
  Vosk small models (one per language, see MODELS): https://alphacephei.com/vosk/models
  Robot link + dog microphone (live_recv_audio.py: 48 kHz, 16-bit):
    https://github.com/legion1581/unitree_webrtc_connect

ACTIONS lists every action we know of (same table as go2_keyboard.py). Rows that
are commented out have NOT been tested on our Go2 Air (firmware V1.1.11).
Not yet tested on our Go2 Air (update after testing on a padded, clear area):
  move   : walking/running/stair/endurance modes; the in-place turns and voice walking
           (mapped, active, but not yet tried on the dog); all Sport API gaits
  stationary (API): Balance stand, Stand up, Rise from sit, Content, Scrape,
           Wiggle hips, Dance 2
  risky  : Front, left, right and back flip, Handstand, Walk upright, Stand out, Free jump
  freeze : Avoidance on/off, Buzzer
Sport API numbers depend on the dog's motion mode ("normal" / "mcf"), read once
at start with the read-only motion_switcher CheckMode request (api 1001).

Requires: pip install unitree_webrtc_connect vosk sounddevice opencv-python numpy pillow
Run:      python go2_voice.py        (digital twin: python run_with_twin.py; macOS or Windows)

Author: Emma L. D. Lieker, 2026-12-10 (1.6.9-1.7.1: 2026-12-11, 1.7.2: 2026-12-13; 1.7.3-1.7.6: 2026-12-17; 1.7.7: 2026-12-18), Version 1.7.7
"""

# =============================================================================
# MASTER VALUES  (edit only this block; the ACTIONS reference table follows below it)
# =============================================================================
CONN_METHOD    = "LocalSTA"     # "LocalSTA" (home Wi-Fi) or "LocalAP"
ROBOT_IP       = None           # None = auto-discover; or "192.168.x.y"
SERIAL_NUMBER  = None           # optional, if several robots are on the network
DISCOVERY_S    = 3
ROBOT_CONNECT  = True           # False = test recognition with the laptop mic, no robot (nothing is sent)

MIC_SOURCE     = "laptop"       # (user, 2026-12-11) "laptop" = the computer's default input; 0, 1, ... = input
                                # device number (list: python3 -m sounddevice); "dog" = dog mic via WebRTC
                                # (EXPERIMENTAL, does NOT work on the Go2 Air: no audio in the 2026-12-11
                                # test; possibly Pro/EDU only, unconfirmed)
MIC_SILENT_S   = 2.0            # status window shows the mic in red "(no audio)" after this long without sound
LANGUAGES      = ["en", "jp", "de", "fr", "pl1"] # one or more keys of MODELS; each adds a recogniser (~300 MB RAM)
# "all"
# ["en", "de", "jp", "nl"]
# ["en", "de", "jp", "fr", "es", "it", "nl", "pt", "pl", "ru", "zh", "ko", "hi"]
# Only the models of the languages in LANGUAGES are downloaded (once, to ~/.cache/vosk).
MODELS         = {"en": "vosk-model-small-en-us-0.15",   # English            40 MB
                  "de": "vosk-model-small-de-0.15",      # German             45 MB
                  "jp": "vosk-model-small-ja-0.22",      # Japanese           48 MB
                  "fr": "vosk-model-small-fr-0.22",      # French             41 MB
                  "es": "vosk-model-small-es-0.42",      # Spanish            39 MB
                  "it": "vosk-model-small-it-0.22",      # Italian            48 MB
                  "nl": "vosk-model-small-nl-0.22",      # Dutch              39 MB
                  "pt": "vosk-model-small-pt-0.3",       # Portuguese (BR)    31 MB
                  "pl": "vosk-model-small-pl-0.22",      # Polish             50 MB
                  "ru": "vosk-model-small-ru-0.22",      # Russian            45 MB
                  "zh": "vosk-model-small-cn-0.22",      # Chinese (Mandarin) 42 MB
                  "ko": "vosk-model-small-ko-0.22",      # Korean             82 MB
                  "hi": "vosk-model-small-hi-0.22"}      # Hindi              42 MB
MIN_CONF       = 0.6            # every word of a command must reach this Vosk confidence (0..1)
MIN_CONF_SHORT = 0.85           # stricter for short phrases (e.g. "sit", ダウン): easier to mishear
SHORT_PHRASE_CHARS = 3          # a phrase with at most this many letters (spaces ignored) is "short"
ARBITRATE_S    = 0.4            # >1 language heard a command within this time: the highest confidence wins
ARBITRATE_TIE  = 0.05           # different commands closer than this in confidence: none is sent
ARBITRATE_SKIP = ["Halt"]       # sent at once, never delayed (a false Halt only stops the dog)
AUTO_SPLIT     = True           # jp / zh / ko: split a phrase the model does not know as one word into
                                # words it knows (電気つけて -> 電気 つけ て) instead of dropping it
PRINT_HEARD    = True           # print every final result (incl. rejected ones) with confidence

# Language switching: say "I speak <language>" in that language (user, 2026-12-10)
LANG_SWITCH    = True           # False = always listen to all LANGUAGES
LANG_START     = "all"          # "all" = every language in LANGUAGES at once, or one code from LANGUAGES
LOCKED_OTHERS  = "switch"       # locked to one language, the others hear: "switch" = only their "I speak ..."
                                # phrase | "switch_stop" = + their stop phrases | "off" = nothing (key l only)
LANG_KEY       = "l"            # key: cycle all -> each language -> all
LANG_WORDS = {                  # switch phrases (lower case); only languages in LANGUAGES are used
    "en": ["i speak english"],
    "de": ["ich spreche deutsch"],
    "jp": ["にほんご はなします"],                      # nihongo hanashimasu
    "fr": ["je parle français"],                     # 
    "es": ["hablo español"],
    "it": ["parlo italiano"],
    "nl": ["ik spreek nederlands"],
    "pt": ["falo português"],
    "pl": ["mówię po polsku"],
    "ru": ["я говорю по русски"],
    "zh": ["我说中文"],                               # wo shuo zhongwen
    "ko": ["한국어로 말해요"],                           # hangugeo-ro malhaeyo
    "hi": ["मैं हिंदी बोलता हूँ", "मैं हिंदी बोलती हूँ"],           # male / female form
}
LANG_SWITCH_TEXT = {            # shown after a switch phrase, in that language (drafts except en / de / jp)
    "en": "listen to English only", "de": "nur Deutsch hören", "jp": "日本語だけ聞く",
    "fr": "écouter seulement le français", "es": "escuchar solo español", "it": "ascoltare solo italiano",
    "nl": "alleen Nederlands luisteren", "pt": "ouvir só português", "pl": "słuchać tylko po polsku",
    "ru": "слушать только русский", "zh": "只听中文", "ko": "한국어만 듣기", "hi": "केवल हिंदी सुनें",
}
LANG_NAMES = {"en": "ENGLISH", "de": "DEUTSCH", "jp": "JAPANESE", "fr": "FRANCAIS", "es": "ESPANOL",
              "it": "ITALIANO", "nl": "NEDERLANDS", "pt": "PORTUGUES", "pl": "POLSKI", "ru": "RUSSIAN",
              "zh": "CHINESE", "ko": "KOREAN", "hi": "HINDI"}

# Walking ("move forward" / "move backward" until "stop"; "faster" / "slower"), move mode only
WALK_SPEEDS_MPS      = [0.3, 0.6, 0.9]   # forward speed steps; "move forward" always starts at the first
WALK_BACK_SPEEDS_MPS = [0.2, 0.3, 0.4]   # backward speed steps
WALK_MAX_M     = 3.0            # auto-stop after this distance since the last walk / faster / slower
                                # command (estimated from speed x time, no odometry)
MOVE_SEND_HZ   = 10             # Move commands per second while walking

# Status window ("Go2 voice control")
SHOW_COMMANDS  = True           # list the phrases allowed in the current mode and language
SHOW_ROMAJI    = True           # Japanese phrases with romaji (taken from the # comments in COMMANDS)
CMD_COL_W_PX   = 420            # width of one language column
CMD_COLS_PER_ROW = 4            # more active languages wrap into a second block
SAY_RGB        = (80, 220, 80)  # colour of the words to say (green); the action after "->" keeps its colour
FONT_PX        = 16             # text size in the command list (Pillow; pip install pillow)
# Command list (1.7.5, user): one row per action (all its phrases: "sit" / "sit down"), the same row in
# every language, a twin render left of each row and no action text.
CMD_GROUPS     = [("Walk forward", "Walk backward"), ("Turn left in place", "Turn right in place"),
                  ("Head light ON (API)", "Head light OFF (API)"), ("Faster", "Slower")]   # actions sharing one row
CMD_ROW_AFTER  = {"Halt": "Faster"}   # row placed right under another row (user: move, faster/slower, stop)
SHOW_THUMBS    = True           # twin render left of each row
THUMB_PX       = 34             # row height = render height (px); every render sits in a box 2 x THUMB_PX wide
THUMB_AREA_PX  = 1000           # every render scaled to about this many px of dog (about the Shake Hands size, user)
THUMB_NONE     = ("Faster",)    # rows without a render (text stays aligned; user: obvious, render confusing)
THUMB_KEEP_SCALE = ("Greet", "Love")   # unusual upright poses: keep the true scale instead (THUMB_STAND_FRAC)
THUMB_STAND_FRAC = 0.80         # true scale: a standing dog is this share of THUMB_PX tall
THUMB_DIR      = "docs/actions" # renders: <name>.gif (one frame) or <name>.png, relative to this script
THUMB_FILES    = {              # action -> (file name without extension, frame: "first" | "mid" | "last" | frame number)
    "Soft emergency stop": ("damping", "last"), "Halt": ("stand_up", "last"),
    "Reset / Stand up from a fall": ("stand_up", "mid"), "Sit Down": ("sit_down", "last"),
    "Stretch": ("stretch", "mid"), "Shake Hands": ("shake_hands", "mid"), "Greet": ("greet", "mid"),
    "Love": ("love", "mid"), "Pounce": ("pounce", 20), "Jump Forward": ("jump_forward", "mid"),
    "Dance": ("dance", "mid"), "Turn left in place": ("walk_forward", "first"),   # 3/4 view + floor ring
    "Walk forward": ("turn_left", "first"),                                       # side view + arrow
    "Head light ON (API)": ("head_light_on", "first")}
THUMB_ARROWS   = {"Walk forward": "fwd_back", "Turn left in place": "turn",
                  "Head light ON (API)": "beam", "Jump Forward": "jump"}   # jump = curved arrow over the dog   # fwd_back = double arrow under the feet, turn = ring
                                                   # around the feet, beam = light from the head lamp
THUMB_ARROW_RGB = (255, 200, 0)
THUMB_BEAM_RGBA = (255, 230, 60, 150)   # light beam colour (translucent yellow)
THUMB_BEAM_PX  = (14, 4, 6)    # beam length, half-width up and down at its end (px; user: smaller)
THUMB_LAMP_FRAC = (0.94, 0.31)  # head lamp position in head_light_on.png, as a share of the dog's bounding box
FONT_FILES = {                  # first file that exists is used: macOS, Windows, then Linux
    "default": ["/System/Library/Fonts/Supplemental/Arial Unicode.ttf", "/Library/Fonts/Arial Unicode.ttf",
                "/System/Library/Fonts/Helvetica.ttc",
                "C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf",
                "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"],
    "jp": ["/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc", "/System/Library/Fonts/Hiragino Sans GB.ttc",
           "C:/Windows/Fonts/YuGothM.ttc", "C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/msgothic.ttc",
           "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"],
    "zh": ["/System/Library/Fonts/Hiragino Sans GB.ttc", "/System/Library/Fonts/PingFang.ttc",
           "C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simsun.ttc",
           "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"],
    "ko": ["/System/Library/Fonts/AppleSDGothicNeo.ttc", "C:/Windows/Fonts/malgun.ttf", "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"],
    "hi": ["/System/Library/Fonts/Kohinoor.ttc",
           "/System/Library/Fonts/Supplemental/Devanagari Sangam MN.ttc",
           "C:/Windows/Fonts/Nirmala.ttc", "C:/Windows/Fonts/Nirmala.ttf"],
}

DRY_RUN        = False          # True = recognise + display only; commands send nothing (keys still send)
DEFAULT_MODE   = "stationary"   # "stationary" | "move" | "risky" | "freeze"
ALLOW_RISKY    = False          # False = risky mode cannot be chosen at all
RISKY_CONFIRM_WORD = "FLIP"     # typed at start to approve risky mode
CHECK_MOTION_MODE  = True       # read the motion mode once at start (read-only, api 1001)
MOTION_MODE_FALLBACK = "normal" # used if the read fails: "normal" | "mcf"
CONFIRM_MOVE   = False          # True = each move-class command also waits for key y (user, 2026-12-09: off)
CONFIRM_RISKY  = True           # each risky command waits for key y
CONFIRM_WINDOW_S = 5.0          # time to press y (move actions and mode changes)
COOLDOWN_S     = 0.5            # safety margin after an action has finished (measured, see MEASURED_FINISH_S)
# MEASURED_FINISH_S: seconds from the START of the press until the dog has finished
# (last body motion), max of 2 recordings per action on the Go2 Air, 2026-12-03
# (unitree-go2air-digital-twin/data/actions, 20 Hz sportmodestate). They replace
# duration_s in ACTIONS: duration_s = finish - (PRESS_S + NEUTRAL_TAIL_S), i.e. counted
# from the end of sending. Actions not listed keep the duration_s in ACTIONS (fallback).
MEASURED_FINISH_S = {
    "Sit Down":                     1.2,
    "Reset / Stand up from a fall": 1.2,
    "Soft emergency stop": 1.5,
    # "Locking Posture / prone":      0.3,   # barely moves on the Air  # REMOVED 2026-12-11: no visible effect on our Go2 Air
    "Stretch":                      3.8,
    "Shake Hands":                  4.5,
    "Love":                         5.9,
    "Greet":                        6.7,
    "Pounce":                       3.9,
    "Jump Forward":                 4.9,
    "Dance":                       15.0,   # PROVISIONAL: still moving when the 12 s recording ended
}
STOP_IN_DRY_RUN = True          # the stop phrases ("down" / "stop" ...) are sent even in DRY_RUN

# COMMANDS: language -> {spoken phrase (exact, lower case) -> action label from ACTIONS (below)}.
# Only the languages in LANGUAGES are loaded. Unknown words drop the phrase (warning at start-up).
# fr ... hi are DRAFTS (2026-12-09): to be checked by native speakers.
COMMANDS = {
    "en": {
        "down":        "Soft emergency stop",           # Damping: the dog collapses
        "stop":        "Halt",                          # StopMove: ends a turn / walking
        "stand up":    "Reset / Stand up from a fall",
        "reset":       "Reset / Stand up from a fall",
        "sit":         "Sit Down",
        "sit down":    "Sit Down",                      # listed so "sit down" is not heard as "down"
        # "lie down":    "Locking Posture / prone",       # likewise  # REMOVED 2026-12-11
        "shake hands": "Shake Hands",
        "paw":         "Shake Hands",
        "hello":       "Greet",
        "show me love": "Love",       # 1.5.1: longer phrase, avoids short-word misfires
        "stretch":     "Stretch",
        "dance":       "Dance",                         # move mode
        "pounce":      "Pounce",  # move mode; may only work from the physical remote (see README)
        "high five":   "Pounce",  # 1.7.6 (user): second English phrase
        "jump forward":"Jump Forward",  # move mode, 1.6.8
        "turn left":   "Turn left in place",            # move mode
        "turn right":  "Turn right in place",           # move mode
        "move forward": "Walk forward",  # move mode
        "move backward": "Walk backward",  # move mode
        "faster":     "Faster",  # while walking
        "slower":     "Slower",  # while walking
        "light on":    "Head light ON (API)",
        "light off":   "Head light OFF (API)",
    },
    "de": {
        "platz":         "Soft emergency stop",          # Damping: the dog collapses (user, 2026-12-09)
        "stopp":         "Halt",
        "halt":          "Halt",
        "steh auf":      "Reset / Stand up from a fall",
        "aufstehen":     "Reset / Stand up from a fall",
        "sitz":          "Sit Down",
        # "leg dich":      "Locking Posture / prone",  # REMOVED 2026-12-11
        # "hinlegen":      "Locking Posture / prone",  # REMOVED 2026-12-11
        "pfote":         "Shake Hands",
        "gib pfote":     "Shake Hands",
        "hallo":         "Greet",
        "hab dich lieb": "Love",       # 1.5.1 (was "liebe")
        "strecken":      "Stretch",
        "tanzen":        "Dance",                        # move mode
        "schnapp":       "Pounce",  # move mode, 1.6.8
        "spring":        "Jump Forward",  # move mode, 1.6.8
        "links drehen":  "Turn left in place",           # move mode
        "rechts drehen": "Turn right in place",          # move mode
        "vorwärts":            "Walk forward",  # move mode
        "rückwärts":           "Walk backward",  # move mode
        "schneller":           "Faster",  # while walking
        "langsamer":           "Slower",  # while walking
        "licht an":      "Head light ON (API)",
        "licht aus":     "Head light OFF (API)",
    },
    "jp": {
        "ダウン":         "Soft emergency stop",           # daun: Damping, the dog collapses
        # 1.5.3: kanji twins commented out - same sound as the kana line splits the
        # recogniser confidence (大好き/だいすき both scored 0.50 < MIN_CONF).
        # "止まれ":         "Halt",                          # tomare
        "とまれ":         "Halt",                          # tomare
        "ストップ":       "Halt",                           # sutoppu
        # "立って":         "Reset / Stand up from a fall",  # tatte
        "たって":         "Reset / Stand up from a fall",  # tatte
        # "お座り":         "Sit Down",                      # osuwari
        "おすわり":       "Sit Down",                       # osuwari
        # "伏せ":           "Locking Posture / prone",      # fuse
        # "ふせ":           "Locking Posture / prone",      # fuse  # REMOVED 2026-12-11
        # "お手":           "Shake Hands",                  # ote
        # "おて":           "Shake Hands",                  # ote (too short: rarely heard, user 2026-12-10)
        "おて して":      "Shake Hands",                  # ote shite, "do paw" like "gib Pfote", 1.6.2
        "こんにちは":     "Greet",                           # konnichiwa
        # "大好き":         "Love",                          # daisuki
        "だいすき":       "Love",                           # daisuki
        # "伸び":           "Stretch",                      # nobi
        "のび":           "Stretch",                      # nobi
        "ダンス":         "Dance",                         # dansu, move mode
        "とびかかれ":       "Pounce",  # tobikakare, move mode, 1.6.8
        "ジャンプ":         "Jump Forward",  # janpu, move mode, 1.6.8
        "左回り":         "Turn left in place",            # hidari-mawari, move mode
        "右回り":         "Turn right in place",           # migi-mawari, move mode
        "すすめ":                 "Walk forward",  # susume, move mode
        "さがれ":                 "Walk backward",  # sagare, move mode
        "はやく":                 "Faster",  # hayaku, while walking
        "ゆっくり":                "Slower",  # yukkuri, while walking
        "電気つけて":     "Head light ON (API)",             # denki tsukete
        "電気消して":     "Head light OFF (API)",            # denki keshite
    },
    "fr": {   # French (draft)
        "à terre":              "Soft emergency stop",
        "stop":                 "Halt",
        "arrête":               "Halt",
        "debout":               "Reset / Stand up from a fall",
        "assis":                "Sit Down",
        # "couché":               "Locking Posture / prone",  # REMOVED 2026-12-11
        "la patte":             "Shake Hands",
        "donne la patte":       "Shake Hands",
        "bonjour":              "Greet",
        "câlin":                "Love",
        "étire toi":            "Stretch",
        "danse":                "Dance",
        "bondis":               "Pounce",  # move mode, 1.6.8
        "saute":                "Jump Forward",  # move mode, 1.6.8
        "tourne à gauche":      "Turn left in place",
        "tourne à droite":      "Turn right in place",
        "avance":              "Walk forward",  # move mode
        "recule":              "Walk backward",  # move mode
        "plus vite":           "Faster",  # while walking
        "moins vite":          "Slower",  # while walking
        "allume la lumière":    "Head light ON (API)",
        "éteins la lumière":    "Head light OFF (API)",
    },
    "es": {   # Spanish (draft)
        "abajo":                "Soft emergency stop",
        "para":                 "Halt",
        "alto":                 "Halt",
        "arriba":               "Reset / Stand up from a fall",
        "levántate":            "Reset / Stand up from a fall",
        "sentado":              "Sit Down",
        "siéntate":             "Sit Down",
        # "échate":               "Locking Posture / prone",  # REMOVED 2026-12-11
        "la pata":              "Shake Hands",
        "dame la pata":         "Shake Hands",
        "hola":                 "Greet",
        "te quiero":            "Love",
        "estírate":             "Stretch",
        "baila":                "Dance",
        "abalánzate":           "Pounce",  # move mode, 1.6.8
        "salta":                "Jump Forward",  # move mode, 1.6.8
        "gira a la izquierda":  "Turn left in place",
        "gira a la derecha":    "Turn right in place",
        "adelante":            "Walk forward",  # move mode
        "atrás":               "Walk backward",  # move mode
        "más rápido":          "Faster",  # while walking
        "más despacio":        "Slower",  # while walking
        "enciende la luz":      "Head light ON (API)",
        "apaga la luz":         "Head light OFF (API)",
    },
    "it": {   # Italian (draft)
        "giù":                  "Soft emergency stop",
        "fermo":                "Halt",
        "stop":                 "Halt",
        "in piedi":             "Reset / Stand up from a fall",
        "alzati":               "Reset / Stand up from a fall",
        "seduto":               "Sit Down",
        # "a terra":              "Locking Posture / prone",  # REMOVED 2026-12-11
        # "cuccia":               "Locking Posture / prone",  # REMOVED 2026-12-11
        "zampa":                "Shake Hands",
        "dammi la zampa":       "Shake Hands",
        "ciao":                 "Greet",
        "ti voglio bene":       "Love",
        "stiracchiati":         "Stretch",
        "balla":                "Dance",
        "balza":                "Pounce",  # move mode, 1.6.8
        "salta":                "Jump Forward",  # move mode, 1.6.8
        "gira a sinistra":      "Turn left in place",
        "gira a destra":        "Turn right in place",
        "avanti":              "Walk forward",  # move mode
        "indietro":            "Walk backward",  # move mode
        "più veloce":          "Faster",  # while walking
        "più piano":           "Slower",  # while walking
        "accendi la luce":      "Head light ON (API)",
        "spegni la luce":       "Head light OFF (API)",
    },
    "nl": {   # Dutch (draft)
        "plat":                 "Soft emergency stop",
        "stop":                 "Halt",
        "halt":                 "Halt",
        "sta op":               "Reset / Stand up from a fall",
        "opstaan":              "Reset / Stand up from a fall",
        "zit":                  "Sit Down",
        # "lig":                  "Locking Posture / prone",  # REMOVED 2026-12-11
        # "af":                   "Locking Posture / prone",  # REMOVED 2026-12-11
        "poot":                 "Shake Hands",
        "geef poot":            "Shake Hands",
        "hallo":                "Greet",
        "knuffel":              "Love",
        "rekken":               "Stretch",
        "dansen":               "Dance",
        "duik":                 "Pounce",  # move mode; 1.7.0: "bespring" is not in the small Dutch model (other tries: "pak", "aanval")
        "spring":               "Jump Forward",  # move mode, 1.6.8
        "draai links":          "Turn left in place",
        "draai rechts":         "Turn right in place",
        "vooruit":             "Walk forward",  # move mode
        "achteruit":           "Walk backward",  # move mode
        "sneller":             "Faster",  # while walking
        "langzamer":           "Slower",  # while walking
        "licht aan":            "Head light ON (API)",
        "licht uit":            "Head light OFF (API)",
    },
    "pt": {   # Portuguese (draft)
        "abaixa":               "Soft emergency stop",
        "para":                 "Halt",
        "pare":                 "Halt",
        "levanta":              "Reset / Stand up from a fall",
        "senta":                "Sit Down",
        # "deita":                "Locking Posture / prone",  # REMOVED 2026-12-11
        "pata":                 "Shake Hands",
        "dá a pata":            "Shake Hands",
        "olá":                  "Greet",
        "oi":                   "Greet",
        "te amo":               "Love",
        "espreguiça":           "Stretch",
        "dança":                "Dance",
        "dá o bote":            "Pounce",  # move mode, 1.6.8
        "pula":                 "Jump Forward",  # move mode, 1.6.8
        "vira à esquerda":      "Turn left in place",
        "vira à direita":       "Turn right in place",
        "para frente":         "Walk forward",  # move mode
        "para trás":           "Walk backward",  # move mode
        "mais rápido":         "Faster",  # while walking
        "mais devagar":        "Slower",  # while walking
        "acende a luz":         "Head light ON (API)",
        "apaga a luz":          "Head light OFF (API)",
    },
    "pl": {   # Polish (draft)
        "padnij":               "Soft emergency stop",
        "stop":                 "Halt",
        "stój":                 "Halt",
        "wstań":                "Reset / Stand up from a fall",
        "siad":                 "Sit Down",
        # "waruj":                "Locking Posture / prone",  # REMOVED 2026-12-11
        # "leżeć":                "Locking Posture / prone",  # REMOVED 2026-12-11
        "łapa":                 "Shake Hands",
        "daj łapę":             "Shake Hands",
        "cześć":                "Greet",
        "kocham cię":           "Love",
        "przeciągnij się":      "Stretch",
        "tańcz":                "Dance",
        "rzuć się": "Pounce",  # move mode, 1.6.8
        "skacz": "Jump Forward",  # move mode, 1.6.8
        "w lewo":               "Turn left in place",
        "w prawo":              "Turn right in place",
        "naprzód":             "Walk forward",  # move mode
        "do tyłu":             "Walk backward",  # move mode
        "szybciej":            "Faster",  # while walking
        "wolniej":             "Slower",  # while walking
        "zapal światło":        "Head light ON (API)",
        "zgaś światło":         "Head light OFF (API)",
    },
    "ru": {   # Russian (draft)
        "падай":                "Soft emergency stop",
        "стоп":                 "Halt",
        "встань":               "Reset / Stand up from a fall",
        "сидеть":               "Sit Down",
        # "лежать":               "Locking Posture / prone",  # REMOVED 2026-12-11
        "лапу":                 "Shake Hands",
        "дай лапу":             "Shake Hands",
        "привет":               "Greet",
        "люблю":                "Love",
        "потянись":             "Stretch",
        "танцуй":               "Dance",
        "набросься":            "Pounce",  # move mode, 1.6.8
        "прыгай":               "Jump Forward",  # move mode, 1.6.8
        "налево":               "Turn left in place",
        "направо":              "Turn right in place",
        "вперед":              "Walk forward",  # move mode
        "назад":               "Walk backward",  # move mode
        "быстрее":             "Faster",  # while walking
        "медленнее":           "Slower",  # while walking
        "включи свет":          "Head light ON (API)",
        "выключи свет":         "Head light OFF (API)",
    },
    "zh": {   # Chinese (draft)
        "倒下":                   "Soft emergency stop",
        "停":                    "Halt",
        "停下":                   "Halt",
        "站起来":                  "Reset / Stand up from a fall",
        "坐下":                   "Sit Down",
        # "趴下":                   "Locking Posture / prone",  # REMOVED 2026-12-11
        "握手":                   "Shake Hands",
        "你好":                   "Greet",
        "我爱你":                  "Love",
        "伸懒腰":                  "Stretch",
        "跳舞":                   "Dance",
        "扑":                     "Pounce",  # pu, move mode, 1.6.8
        "跳":                     "Jump Forward",  # tiao, move mode, 1.6.8
        "左转":                   "Turn left in place",
        "右转":                   "Turn right in place",
        "前进":                  "Walk forward",  # move mode
        "后退":                  "Walk backward",  # move mode
        "快点":                  "Faster",  # while walking
        "慢点":                  "Slower",  # while walking
        "开灯":                   "Head light ON (API)",
        "关灯":                   "Head light OFF (API)",
    },
    "ko": {   # Korean (draft)
        "쓰러져":                  "Soft emergency stop",
        "멈춰":                   "Halt",
        "정지":                   "Halt",
        "일어나":                  "Reset / Stand up from a fall",
        "앉아":                   "Sit Down",
        # "엎드려":                  "Locking Posture / prone",  # REMOVED 2026-12-11
        "손":                    "Shake Hands",
        "안녕":                   "Greet",
        "사랑해":                  "Love",
        "스트레칭":                 "Stretch",
        "춤춰":                   "Dance",
        "덮쳐":                     "Pounce",  # deopchyeo, move mode, 1.6.8
        "점프":                     "Jump Forward",  # jeompeu, move mode, 1.6.8
        "왼쪽으로 돌아":              "Turn left in place",
        "오른쪽으로 돌아":             "Turn right in place",
        "앞으로":                 "Walk forward",  # move mode
        "뒤로":                  "Walk backward",  # move mode
        "빨리":                  "Faster",  # while walking
        "천천히":                 "Slower",  # while walking
        "불 켜":                  "Head light ON (API)",
        "불 꺼":                  "Head light OFF (API)",
    },
    "hi": {   # Hindi (draft)
        "नीचे":                 "Soft emergency stop",
        "रुको":                 "Halt",
        "खड़े हो":              "Reset / Stand up from a fall",
        "उठो":                  "Reset / Stand up from a fall",
        "बैठो":                 "Sit Down",
        # "लेट जाओ":              "Locking Posture / prone",  # REMOVED 2026-12-11
        "हाथ मिलाओ":            "Shake Hands",
        "नमस्ते":               "Greet",
        "प्यार":                "Love",
        "अंगड़ाई":              "Stretch",
        "नाचो":                 "Dance",
        "झपटो":               "Pounce",  # move mode, 1.6.8
        "कूदो":                "Jump Forward",  # move mode, 1.6.8
        "बाएं घूमो":            "Turn left in place",
        "दाएं घूमो":            "Turn right in place",
        "आगे":                 "Walk forward",  # move mode
        "पीछे":                "Walk backward",  # move mode
        "तेज":                 "Faster",  # while walking
        "धीरे":                "Slower",  # while walking
        "लाइट चालू":            "Head light ON (API)",
        "लाइट बंद":             "Head light OFF (API)",
    },
}
# DECOY_PHRASES: in the recogniser grammar but mapped to nothing ("ignored"), so that
# e.g. "lie down" is not heard as "down" (= Damping) now that Lie down is not mapped.
DECOY_PHRASES  = {"en": ["lie down"]}
STOP_ACTIONS   = ["Soft emergency stop", "Halt"]   # ignore busy / cooldown / mode
ESTOP_KEY, ESTOP_ACTION = "0", "Soft emergency stop"
RESET_KEY, RESET_ACTION = "1", "Reset / Stand up from a fall"
SIT_KEY,   SIT_ACTION   = "2", "Sit Down"         # obeys the mode (blocked in freeze)

PRESS_S        = 0.5            # normal press duration
LONG_PRESS_S   = 3.5            # for "long press" actions
TAP_S          = 0.15           # duration of each tap in multi-tap actions
TAP_GAP_S      = 0.25           # pause between taps
SEND_HZ        = 20             # frames per second (real remote ~20 Hz)
NEUTRAL_LEAD_S = 0.3            # neutral frames before an action
NEUTRAL_TAIL_S = 0.5            # neutral frames after an action
LIGHT_ON_LEVEL = 10             # 0..10 for the light-API actions
TURN_YAW_RATE  = 0.8            # rad/s for the in-place turns (0.8 -> ~7.9 s for 360 deg); max 1.5
TURN_DEG       = 360            # how far one turn action rotates the dog
TURN_USE_IMU   = True           # stop when the dog's IMU yaw has turned TURN_DEG; False = timed only
TURN_TIMEOUT_X = 1.5            # IMU mode: give up after this x the nominal turn time
TURN_SEND_HZ   = 10             # Move commands per second while turning
ASR_RATE       = 16000          # Hz fed to Vosk (the small models are trained on 16 kHz)
BLOCK_S        = 0.25           # audio chunk length
LOG_DIR        = "logs"         # relative = next to this script
# =============================================================================


# =============================================================================
# ACTIONS - every action the robot offers via the remote (from the action menu).
#   (label, buttons, mode class, how, duration_s)
#   buttons    : names from KEYS_BITMAP ([] for API actions)
#   class      : "always" | "stationary" | "move" | "risky" | "freeze"
#   how        : "press" | "long" | "taps:N" | "light:LEVEL" | "turn:+1" (left) / "turn:-1" (right)
#                | "walk:+1" (forward) / "walk:-1" (backward) | "speed:+1" / "speed:-1" (while walking)
#                | "stopmove" (Sport API StopMove) | "api:<SPORT_ID name>"
#   Commented-out rows: NOT yet tested on our Go2 Air. Un-comment after testing.
#   duration_s : how long the dog needs to FINISH the action after the press ends
# =============================================================================
ACTIONS = [
    # --- always available -------------------------------------------------------
    ("Soft emergency stop",            ["L2", "B"],        "always",     "press",  2.0),  # Damping
    ("Halt",                           [],                 "always",     "stopmove", 0.3),
    ("Reset / Stand up from a fall",   ["L2", "X"],        "always",     "press",  1.5),
    # --- stationary: moves in place ---------------------------------------------
    ("Sit Down",                       ["R1", "B"],        "stationary", "press",  1.0),
    ("Stretch",                        ["R2", "A"],        "stationary", "press",  4.0),
    ("Shake Hands",                    ["R2", "B"],        "stationary", "press",  4.0),
    ("Greet",                          ["L1", "A"],        "stationary", "press",  7.0),
    ("Love",                           ["R2", "Y"],        "stationary", "press",  5.5),
    # ("Locking Posture / prone",        ["L2", "A"],        "stationary", "press",  1.0),  # tested: no visible effect on our Air (removed 2026-12-11)
    # --- move: the dog can leave its spot ------------------------------------------
    ("Pounce",                         ["R1", "X"],        "move",       "press",  3.0),   # so far worked only from the physical remote
    ("Jump Forward",                   ["R1", "A"],        "move",       "press",  3.0),
    ("Dance",                          ["L1", "B"],        "move",       "press", 10.0),
    ("Turn left in place",             [],                 "move",       "turn:+1", TURN_DEG / 57.29578 / TURN_YAW_RATE),  # mapped; UNTESTED on the dog
    ("Turn right in place",            [],                 "move",       "turn:-1", TURN_DEG / 57.29578 / TURN_YAW_RATE),  # mapped; UNTESTED on the dog
    ("Walk forward",                   [],                 "move",       "walk:+1", 0.0),   # until "stop" / WALK_MAX_M; UNTESTED on the dog
    ("Walk backward",                  [],                 "move",       "walk:-1", 0.0),   # mapped; UNTESTED on the dog
    ("Faster",                         [],                 "move",       "speed:+1", 0.0),  # next WALK_*_SPEEDS_MPS step while walking
    ("Slower",                         [],                 "move",       "speed:-1", 0.0),
    # ("Unlock / Walking Mode",          ["Start"],          "move",       "press",  1.0),
    # ("Keep Walking Mode (double tap)", ["Start"],          "move",       "taps:2", 1.0),
    # ("Running Mode",                   ["L2", "Start"],    "move",       "press",  1.0),
    # ("Stair Climbing Mode 1",          ["Right", "Start"], "move",       "press",  1.0),
    # ("Stair Climbing Mode 2",          ["Left", "Start"],  "move",       "press",  1.0),
    # ("Endurance Mode",                 ["L1", "Select"],   "move",       "press",  1.0),
    # ("Economic gait (API)",            [],                 "move",       "api:EconomicGait", 1.0),
    # ("Free walk (API)",                [],                 "move",       "api:FreeWalk",     1.0),
    # ("Cross step (API)",               [],                 "move",       "api:CrossStep",    5.0),
    # ("Moon walk (API, normal)",        [],                 "move",       "api:MoonWalk",     5.0),
    # ("Bound gait (API)",               [],                 "move",       "api:Bound",        5.0),
    # ("Wallow / roll over (API)",       [],                 "move",       "api:Wallow",       5.0),
    # --- stationary, Sport API (NOT yet tested) ------------------------------------
    # ("Balance stand (API)",            [],                 "stationary", "api:BalanceStand", 1.5),
    # ("Stand up (API)",                 [],                 "stationary", "api:StandUp",      1.5),
    # ("Rise from sit (API)",            [],                 "stationary", "api:RiseSit",      1.5),
    # ("Content (API)",                  [],                 "stationary", "api:Content",      5.0),
    # ("Scrape (API)",                   [],                 "stationary", "api:Scrape",       5.0),
    # ("Wiggle hips (API)",              [],                 "stationary", "api:WiggleHips",   5.0),
    # ("Dance 2 (API)",                  [],                 "stationary", "api:Dance2",      15.0),
    # --- risky: ALLOW_RISKY + risky mode; padded clear area only (NOT yet tested) -
    # ("Front flip",                     [],                 "risky",      "api:FrontFlip",    5.0),
    # ("Left flip",                      [],                 "risky",      "api:LeftFlip",     5.0),
    # ("Right flip (normal only)",       [],                 "risky",      "api:RightFlip",    5.0),
    # ("Back flip",                      [],                 "risky",      "api:BackFlip",     5.0),
    # ("Handstand (Air: reported N/A)",  [],                 "risky",      "api:HandStand",    5.0),
    # ("Walk upright / back stand",      [],                 "risky",      "api:WalkUpright",  5.0),
    # ("Stand out (normal only)",        [],                 "risky",      "api:StandOut",     5.0),
    # ("Free jump (mcf)",                [],                 "risky",      "api:FreeJump",     5.0),
    # --- freeze: no body motion --------------------------------------------------
    ("Head light ON (API)",            [],                 "freeze",     f"light:{LIGHT_ON_LEVEL}", 0.3),
    ("Head light OFF (API)",           [],                 "freeze",     "light:0", 0.3),
    # ("Searchlight switch",             ["L2", "Select"],   "freeze",     "press",  0.5),
    # ("Avoidance ON",                   ["X"],              "freeze",     "press",  0.5),
    # ("Avoidance OFF (long press)",     ["Y"],              "freeze",     "long",   0.5),
    # ("Buzzer switch (3 taps)",         ["F1"],             "freeze",     "taps:3", 1.0),
]
# Sport API name -> number in each motion mode (None = not in that mode's list).
# normal = unitree_webrtc_connect SPORT_CMD; mcf = unitree_sdk2 / SPORT_CMD_MCF.
SPORT_ID = {
    "BalanceStand": {"normal": 1002, "mcf": 1002}, "StandUp":      {"normal": 1004, "mcf": 1004},
    "RiseSit":      {"normal": 1010, "mcf": 1010}, "Content":      {"normal": 1020, "mcf": 1020},
    "Wallow":       {"normal": 1021, "mcf": None}, "Dance2":       {"normal": 1023, "mcf": 1023},
    "Scrape":       {"normal": 1029, "mcf": 1029}, "FrontFlip":    {"normal": 1030, "mcf": 1030},
    "WiggleHips":   {"normal": 1033, "mcf": None}, "EconomicGait": {"normal": 1035, "mcf": 1063},
    "StandOut":     {"normal": 1039, "mcf": None}, "LeftFlip":     {"normal": 1042, "mcf": 2041},
    "RightFlip":    {"normal": 1043, "mcf": None}, "BackFlip":     {"normal": 1044, "mcf": 2043},
    "FreeWalk":     {"normal": 1045, "mcf": 2045}, "HandStand":    {"normal": 1301, "mcf": 2044},
    "CrossStep":    {"normal": 1302, "mcf": 2051}, "Bound":        {"normal": 1304, "mcf": 2046},
    "MoonWalk":     {"normal": 1305, "mcf": None}, "FreeJump":     {"normal": None, "mcf": 2047},
    "WalkUpright":  {"normal": None, "mcf": 2050},
}
API_PARAMS     = {"HandStand": {"data": True}, "WalkUpright": {"data": True},
                  "EconomicGait": {"data": True}, "FreeWalk": {"data": True},
                  "CrossStep": {"data": True}, "Bound": {"data": True}, "FreeJump": {"data": True}}
MODE_TEXT = {
    "risky":      "EVERYTHING, including flips, handstand and two-leg moves. Only on a large "
                  "PADDED clear area. Each risky command waits for key y.",
    "freeze":     "NO body motion. Only the light, obstacle avoidance and buzzer can be "
                  "sent. The dog will not move its legs or body.",
    "stationary": "Moves IN PLACE only: stand up, sit, stretch, shake hands, greet, love. "
                  "No walking, jumping or dancing. The body and legs WILL move.",
    "move":       "ALL actions enabled, including Dance, the turns and walking. The dog can leave "
                  "its spot. Use only in a large clear area. Commands are sent straight away.",
}
KEYS_BITMAP    = ["R1", "L1", "Start", "Select", "R2", "L2", "F1", "F2",
                  "A", "B", "X", "Y", "Up", "Right", "Down", "Left"]  # bits 0..15
# =============================================================================

import os
import sys
import csv
import json
import math
import time
import queue
import re
import asyncio
import logging
import threading
from datetime import datetime

import cv2

_WIN_RECT = os.environ.get("GO2_WIN_RECT")   # demo launcher: "x,y,w,h" (screen points) for this script's window
if _WIN_RECT:   # every frame is letterboxed to the slot, so the window opens at exactly that size (no refit)
    _WX, _WY, _WW, _WH = map(int, _WIN_RECT.split(",")); _WH = max(_WH - 28, 100)   # 28 pt title bar
    _imshow0, _placed = cv2.imshow, set()
    def _imshow_fit(name, img):
        ih, iw = img.shape[:2]; s = min(_WW / iw, _WH / ih)
        img = cv2.resize(img, (max(1, int(iw * s)), max(1, int(ih * s))))
        py, px = _WH - img.shape[0], _WW - img.shape[1]
        _imshow0(name, cv2.copyMakeBorder(img, py // 2, py - py // 2, px // 2, px - px // 2, cv2.BORDER_CONSTANT, value=0))
        if name not in _placed: _placed.add(name); cv2.moveWindow(name, _WX, _WY)
    cv2.imshow = _imshow_fit
import numpy as np
import vosk
try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:                                     # window falls back to ASCII text
    Image = None
from unitree_webrtc_connect import UnitreeWebRTCConnection, WebRTCConnectionMethod, discover_ip_sn

# ---- Derived values ---------------------------------------------------------
logging.basicConfig(level=logging.FATAL)
vosk.SetLogLevel(-1)
_HERE      = os.path.dirname(os.path.abspath(__file__))
_LOG_DIR   = LOG_DIR if os.path.isabs(LOG_DIR) else os.path.join(_HERE, LOG_DIR)
_LOG_PATH  = os.path.join(_LOG_DIR, f"go2_voice_{datetime.now():%Y%m%d_%H%M%S}.csv")
_TOPIC_WC  = "rt/wirelesscontroller"
_TOPIC_VUI = "rt/api/vui/request"
_TOPIC_SPORT = "rt/api/sport/request"   # Sport API: Move 1008, StopMove 1003
_TOPIC_STATE = "rt/lf/sportmodestate"   # imu_state.rpy[2] = yaw (rad)
_MODES     = ["freeze", "stationary", "move", "risky"]  # increasing permission
_MODE_CYCLE = ["stationary", "move", "freeze"]          # key m (never into risky)
_CLASSES   = ["always"] + _MODES
_motion    = {"mode": MOTION_MODE_FALLBACK, "source": "fallback"}
_NEUTRAL   = {"lx": 0.0, "ly": 0.0, "rx": 0.0, "ry": 0.0, "keys": 0}
_DT        = 1.0 / SEND_HZ
_BLOCK     = int(ASR_RATE * BLOCK_S)
_DOG_MIC   = MIC_SOURCE == "dog"
_mic       = {"label": "dog (experimental, not working on Go2 Air)" if _DOG_MIC else str(MIC_SOURCE), "last": 0.0}
_NO_SPACE  = {"jp", "zh", "ko"}                       # match these with spaces ignored
_GREEN, _RED, _YEL, _WHITE = (0, 200, 0), (0, 0, 255), (0, 200, 255), (255, 255, 255)


def keys_mask(names):
    return sum(1 << KEYS_BITMAP.index(n) for n in names)


# Measured finish times -> duration_s (counted from the end of sending).
_UNKNOWN = set(MEASURED_FINISH_S) - {r[0] for r in ACTIONS}
if _UNKNOWN:
    sys.exit(f"MEASURED_FINISH_S: labels not in ACTIONS: {sorted(_UNKNOWN)}")
ACTIONS = [r[:-1] + (round(max(0.0, MEASURED_FINISH_S[r[0]] - PRESS_S - NEUTRAL_TAIL_S), 2),)
           if r[0] in MEASURED_FINISH_S else r for r in ACTIONS]

# Validate the tables once at start-up and build lookups (labels are case-insensitive).
_BY_LABEL = {}
for _row in ACTIONS:
    _lab, _btn, _cls, _how, _dur = _row
    if _how.startswith("api:") and _how[4:] not in SPORT_ID:
        sys.exit(f"Action {_lab!r}: {_how!r} is not a name in SPORT_ID")
    if _cls not in _CLASSES:
        sys.exit(f"Action {_lab!r}: unknown class {_cls!r}")
    if set(_btn) - set(KEYS_BITMAP):
        sys.exit(f"Action {_lab!r}: unknown button(s) {_btn}. Use names from KEYS_BITMAP.")
    _BY_LABEL[_lab.lower()] = _row
if not LANGUAGES or set(LANGUAGES) - set(MODELS) or set(LANGUAGES) - set(COMMANDS):
    sys.exit(f"LANGUAGES {LANGUAGES}: each must be in MODELS and COMMANDS ({sorted(MODELS)})")


def norm(lang, text):
    """Phrase key used for matching: lower case; no spaces for Japanese."""
    t = " ".join(text.lower().split())
    return t.replace(" ", "") if lang in _NO_SPACE else t


for _lang in LANGUAGES:
    for _p, _lab in COMMANDS[_lang].items():
        if _p != _p.lower().strip() or _lab.lower() not in _BY_LABEL:
            sys.exit(f"COMMANDS[{_lang!r}]: {_p!r} -> {_lab!r}: phrase must be lower case and the label in ACTIONS")
for _lab in [ESTOP_ACTION, RESET_ACTION] + STOP_ACTIONS:
    if _lab.lower() not in _BY_LABEL or _BY_LABEL[_lab.lower()][2] != "always":
        sys.exit(f"{_lab!r} must be an 'always' row in ACTIONS")
if SIT_ACTION.lower() not in _BY_LABEL:
    sys.exit(f"SIT_ACTION {SIT_ACTION!r} is not in ACTIONS")
if not 0 < TURN_YAW_RATE <= 1.5:
    sys.exit("TURN_YAW_RATE must be between 0 and 1.5 rad/s")
if not (WALK_SPEEDS_MPS and WALK_BACK_SPEEDS_MPS and WALK_MAX_M > 0
        and all(0 < v <= 1.5 for v in WALK_SPEEDS_MPS + WALK_BACK_SPEEDS_MPS)):
    sys.exit("WALK_*_SPEEDS_MPS need at least one speed each, all 0 < v <= 1.5 m/s; WALK_MAX_M > 0")
if LANG_START != "all" and LANG_START not in LANGUAGES:
    sys.exit(f"LANG_START must be 'all' or one of LANGUAGES {LANGUAGES}")
for _lang in LANGUAGES:
    for _p in LANG_WORDS.get(_lang, []) if LANG_SWITCH else []:
        if _p != _p.lower().strip() or norm(_lang, _p) in {norm(_lang, q) for q in COMMANDS[_lang]}:
            sys.exit(f"LANG_WORDS[{_lang!r}]: {_p!r} must be lower case and not also a command")
for _lab in ARBITRATE_SKIP:
    if _lab.lower() not in _BY_LABEL:
        sys.exit(f"ARBITRATE_SKIP: {_lab!r} is not in ACTIONS")
if DEFAULT_MODE not in _MODES:
    sys.exit(f"DEFAULT_MODE must be one of {_MODES}")
if DEFAULT_MODE == "risky" and not ALLOW_RISKY:
    sys.exit("DEFAULT_MODE is 'risky' but ALLOW_RISKY is False.")
if not (_DOG_MIC or MIC_SOURCE == "laptop" or isinstance(MIC_SOURCE, int)):
    sys.exit('MIC_SOURCE must be "laptop", "dog" or an input device number')
if _DOG_MIC and not ROBOT_CONNECT:
    sys.exit('MIC_SOURCE = "dog" needs ROBOT_CONNECT = True')
_ESTOP, _RESET, _SIT = (_BY_LABEL[x.lower()] for x in (ESTOP_ACTION, RESET_ACTION, SIT_ACTION))
_STOPS = [_BY_LABEL[x.lower()] for x in STOP_ACTIONS]
if LOCKED_OTHERS not in ("switch", "switch_stop", "off"):
    sys.exit(f"LOCKED_OTHERS must be 'switch', 'switch_stop' or 'off', not {LOCKED_OTHERS!r}")
STOPS_ANY_LANGUAGE = LOCKED_OTHERS == "switch_stop"   # other languages' stops work while locked
_listen = {"active": "all"}     # language the main loop listens to; read by the recogniser thread
_KEYMAP = {ord(ESTOP_KEY): _ESTOP, ord(RESET_KEY): _RESET, ord(SIT_KEY): _SIT}


def allowed(cls, mode):
    if cls == "always":
        return True
    if mode == "freeze":
        return cls == "freeze"
    if cls == "risky" and not ALLOW_RISKY:
        return False
    return _MODES.index(cls) <= _MODES.index(mode)


# ---- Speech recognition (own thread) ----------------------------------------
def min_conf_for(lang, phrase):
    """Short phrases (few letters) need MIN_CONF_SHORT, others MIN_CONF."""
    return MIN_CONF_SHORT if len(norm(lang, phrase).replace(" ", "")) <= SHORT_PHRASE_CHARS else MIN_CONF


def recogniser(audio_q, heard_q, recs):
    """Feed 16 kHz mono int16 chunks to every recogniser in recs; for every final result put
    (lang, text, conf, row or None, switch language or None) on heard_q. row / switch are set
    only for an exact phrase of that language whose every word reaches its threshold."""
    while True:
        data = audio_q.get()
        if data is None:
            return
        active = _listen["active"]
        for r in recs:
            lang = r["lang"]
            use = "rec" if active in ("all", lang) else "rec_small"   # locked: others hear only a few phrases
            rec = r[use]
            if rec is None:
                continue
            if r.get("using") != use:                          # switched: start the recogniser clean
                rec.Reset() if hasattr(rec, "Reset") else None
                r["using"] = use
            if not rec.AcceptWaveform(data):
                continue
            res = json.loads(rec.Result())
            text = res.get("text", "").strip()
            if not text:
                continue
            conf = min((w.get("conf", 0.0) for w in res.get("result", [])), default=0.0)
            key = norm(lang, text)
            ok = conf >= min_conf_for(lang, text)
            row = r["pmap"].get(key) if ok else None
            switch = lang if ok and key in r["smap"] else None
            heard_q.put((lang, text, conf, row, switch))


def split_known(model, lang, phrase):
    """Return the phrase as words the model knows (space separated), or None.
    jp / zh / ko with AUTO_SPLIT: an unknown word is split into the fewest known pieces."""
    known = lambda w: model.vosk_model_find_word(w) >= 0
    out = []
    for word in phrase.split():
        if known(word):
            out.append(word)
            continue
        if not (AUTO_SPLIT and lang in _NO_SPACE):
            return None
        best = [[]] + [None] * len(word)                    # best[i] = fewest pieces for word[:i]
        for e in range(1, len(word) + 1):
            for b in range(max(0, e - 8), e):
                if best[b] is not None and known(word[b:e]) and (best[e] is None or len(best[b]) + 1 < len(best[e])):
                    best[e] = best[b] + [word[b:e]]
        if best[-1] is None:
            return None
        out += best[-1]
    return " ".join(out)


def build_recognisers():
    """Load each language's model; keep the phrases it can say (split or drop the others).
    Returns [{"lang", "rec", "pmap", "smap", "cmds", "switch"}]."""
    recs = []
    for lang in LANGUAGES:
        print(f"Loading Vosk model {MODELS[lang]} for {lang!r} (downloaded once)...")
        model = vosk.Model(model_name=MODELS[lang])
        grammar, cmds, switch, dropped, split, small = [], [], [], [], [], []
        words = list(COMMANDS[lang].items()) + [(p, None) for p in (LANG_WORDS.get(lang, []) if LANG_SWITCH else [])]
        for p, lab in words:
            g = split_known(model, lang, p)
            if g is None:
                dropped.append(p)                              # a word the model does not know
                continue
            if g != p:
                split.append(f"{p} -> {g}")
            grammar.append(g)
            (cmds.append((p, _BY_LABEL[lab.lower()])) if lab else switch.append(p))
            if LOCKED_OTHERS != "off" and (not lab or (STOPS_ANY_LANGUAGE and _BY_LABEL[lab.lower()] in _STOPS)):
                small.append(g)                                # heard while another language is locked
        for p in DECOY_PHRASES.get(lang, []):                 # heard, but does nothing
            g = split_known(model, lang, p)
            if g is not None:
                grammar.append(g)
        if dropped:
            print(f"  [{lang}] dropped (not in the model vocabulary): {', '.join(dropped)}")
        if split:
            print(f"  [{lang}] split into known words: {'; '.join(split)}")
        if not cmds:
            sys.exit(f"No usable phrase for {lang!r}. Change COMMANDS[{lang!r}].")
        for lab in STOP_ACTIONS:
            if _BY_LABEL[lab.lower()] not in [r for _, r in cmds]:
                print(f"  WARNING [{lang}] no phrase left for {lab!r}: use key {ESTOP_KEY} / the remote")
        if LANG_SWITCH and not switch and len(LANGUAGES) > 1:
            print(f"  WARNING [{lang}] no 'I speak ...' phrase left: use key {LANG_KEY} to switch")
        rec = vosk.KaldiRecognizer(model, ASR_RATE, json.dumps(sorted(set(grammar)) + ["[unk]"], ensure_ascii=False))
        rec.SetWords(True)                                     # per-word "conf" in the result
        rec_small = None
        if small and LANG_SWITCH and len(LANGUAGES) > 1:      # same model, tiny grammar (no extra RAM)
            rec_small = vosk.KaldiRecognizer(model, ASR_RATE, json.dumps(sorted(set(small)) + ["[unk]"], ensure_ascii=False))
            rec_small.SetWords(True)
        recs.append({"lang": lang, "rec": rec, "rec_small": rec_small, "cmds": cmds, "switch": switch,
                     "pmap": {norm(lang, p): r for p, r in cmds},
                     "smap": {norm(lang, p) for p in switch}})
        print(f"  [{lang}] {len(cmds)} phrases: {', '.join(p for p, _ in cmds)}"
              + (f" | switch: {', '.join(switch)}" if switch else ""))
    return recs


def to_asr_rate(samples, rate):
    """int16 mono at `rate` -> int16 mono bytes at ASR_RATE (linear interpolation)."""
    n = int(len(samples) * ASR_RATE / rate)
    out = np.interp(np.linspace(0, len(samples) - 1, n), np.arange(len(samples)), samples)
    return out.astype(np.int16).tobytes()


# ---- Sending (runs in the asyncio thread) ------------------------------------
class Sender:
    def __init__(self, conn, log, state):
        self.ps, self.log, self.state = conn.datachannel.pub_sub, log, state

    def sport(self, api_id, param, note):
        """Fire-and-forget Sport API request (same format as publish_request_new)."""
        req = {"header": {"identity": {"id": int(time.time() * 1000) % 2147483648, "api_id": api_id}},
               "parameter": json.dumps(param)}
        self.ps.publish_without_callback(_TOPIC_SPORT, req, "req")
        self.log.writerow([datetime.now().isoformat(timespec="milliseconds"),
                           _TOPIC_SPORT, json.dumps({"api_id": api_id, **param}), note])

    async def turn(self, label, sign):
        """Rotate in place by TURN_DEG (sign +1 = left), then StopMove. Stops on IMU yaw
        if available, else after the nominal time. Cancelling still sends StopMove."""
        target, nominal = math.radians(TURN_DEG), math.radians(TURN_DEG) / TURN_YAW_RATE
        use_imu = TURN_USE_IMU and self.state["yaw"] is not None
        prev, turned, t0, el = self.state["yaw"], 0.0, time.monotonic(), 0.0
        try:
            while True:
                el = time.monotonic() - t0
                if use_imu:
                    yaw = self.state["yaw"]
                    turned += abs((yaw - prev + math.pi) % (2 * math.pi) - math.pi)  # unwrapped
                    prev = yaw
                    if turned >= target or el >= nominal * TURN_TIMEOUT_X:
                        break
                elif el >= nominal:
                    break
                self.sport(1008, {"x": 0.0, "y": 0.0, "z": sign * TURN_YAW_RATE}, label)
                await asyncio.sleep(1.0 / TURN_SEND_HZ)
        finally:
            self.sport(1003, {}, "StopMove")

    async def walk(self, label, sign):
        """Walk forward (+1) / backward (-1) until cancelled ("stop", another command) or
        WALK_MAX_M since the last walk / faster / slower command, then StopMove.
        state["walk"] holds direction, speed step and distance; faster / slower change it."""
        w = self.state["walk"]
        w.update(dir=sign, step=0, dist=0.0)
        speeds = WALK_SPEEDS_MPS if sign > 0 else WALK_BACK_SPEEDS_MPS
        dt, t = 1.0 / MOVE_SEND_HZ, time.monotonic()
        try:
            while w["dist"] < WALK_MAX_M:
                v = speeds[w["step"]]
                self.sport(1008, {"x": sign * v, "y": 0.0, "z": 0.0}, f"{label} {v} m/s")
                await asyncio.sleep(dt)
                now = time.monotonic()
                w["dist"] += v * (now - t)
                t = now
        finally:
            w["dir"] = 0
            self.sport(1003, {}, "StopMove")

    async def hold(self, keys, seconds, note):
        frame = {**_NEUTRAL, "keys": keys}
        for _ in range(max(1, round(seconds * SEND_HZ))):
            self.ps.publish_without_callback(_TOPIC_WC, frame)
            self.log.writerow([datetime.now().isoformat(timespec="milliseconds"),
                               _TOPIC_WC, json.dumps(frame), note])
            await asyncio.sleep(_DT)

    async def run(self, row):
        label, buttons, _, how, _ = row
        if how == "stopmove":
            return self.sport(1003, {}, label)
        if how.startswith("light:"):
            req = {"api_id": 1005, "parameter": {"brightness": int(how.split(":")[1])}}
            self.log.writerow([datetime.now().isoformat(timespec="milliseconds"),
                               _TOPIC_VUI, json.dumps(req), label])
            return await asyncio.wait_for(self.ps.publish_request_new(_TOPIC_VUI, req), timeout=5)
        if how.startswith("turn:"):
            return await self.turn(label, int(how.split(":")[1]))
        if how.startswith("walk:"):
            return await self.walk(label, int(how.split(":")[1]))
        if how.startswith("api:"):
            api_id = SPORT_ID[how[4:]].get(_motion["mode"])
            if api_id is None:
                self.log.writerow([datetime.now().isoformat(timespec="milliseconds"), "-", "-",
                                   f"{label}: no Sport API number in motion mode {_motion['mode']}, not sent"])
                return
            return self.sport(api_id, API_PARAMS.get(how[4:], {}), label)
        mask = keys_mask(buttons)
        await self.hold(0, NEUTRAL_LEAD_S, "neutral")
        if how == "press":
            await self.hold(mask, PRESS_S, label)
        elif how == "long":
            await self.hold(mask, LONG_PRESS_S, label)
        elif how.startswith("taps:"):
            for _ in range(int(how.split(":")[1])):
                await self.hold(mask, TAP_S, label)
                await self.hold(0, TAP_GAP_S, "neutral")
        await self.hold(0, NEUTRAL_TAIL_S, "neutral")


def resolve_ip():
    if CONN_METHOD != "LocalSTA" or ROBOT_IP:
        return ROBOT_IP
    found = discover_ip_sn(timeout=DISCOVERY_S, device_type="Go2", sn=SERIAL_NUMBER) or {}
    if SERIAL_NUMBER in found:
        return found[SERIAL_NUMBER]
    if len(found) == 1 and not SERIAL_NUMBER:
        return next(iter(found.values()))
    sys.exit(f"Robot not found uniquely ({found}). Set ROBOT_IP or SERIAL_NUMBER.")


# ---- Status window (Pillow draws all scripts; OpenCV shows it and reads the keys) ----
def _short(label):
    return re.split(r" / | \(", label)[0]


def _romaji_from_source():
    """Japanese phrase -> romaji, from the # comments next to the phrases in this file."""
    out = {}
    try:
        lines = open(os.path.abspath(__file__), encoding="utf-8").read().splitlines()
    except OSError:
        return out
    for line in lines:
        code, _, com = line.partition("#")
        if com and code.strip():
            for p in re.findall(r'"([^"]+)"', code):
                if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", p):
                    out[p] = re.split(r"[,:(]", com)[0].strip()
    return out


class StatusWindow:
    BG, WHITE, GREY, RED, GREEN, YEL = (30, 30, 30), (240, 240, 240), (140, 140, 140), (255, 80, 80), (80, 220, 80), (255, 200, 0)
    LANG_BG = {"all": (90, 90, 90), "one": (25, 90, 200)}

    def __init__(self, recs):
        self.recs = {r["lang"]: r for r in recs}
        self.romaji = _romaji_from_source() if SHOW_ROMAJI else {}
        self.pil = Image is not None
        self.fonts, self._panel_key, self._panel, self._thumbs = {}, None, None, {}
        if self.pil:
            self.fonts["default"] = self._font("default", FONT_PX)
            self.fonts["big"] = self._font("default", 30)
            for lang in LANGUAGES:
                self.fonts[lang] = self._font(lang, FONT_PX) or self.fonts["default"]
            self.pil = self.fonts["default"] is not None
        if not self.pil:
            print("Status window: Pillow or a font is missing (pip install pillow); "
                  "showing ASCII text only, without the command list.")

    @staticmethod
    def _font(key, px):
        for f in FONT_FILES.get(key, []) + (FONT_FILES["default"] if key != "default" else []):
            if os.path.exists(f):
                try:
                    return ImageFont.truetype(f, px)
                except OSError:
                    pass
        return None

    def _fit(self, d, text, font, width):
        if d.textlength(text, font=font) <= width:
            return text
        while text and d.textlength(text + "...", font=font) > width:
            text = text[:-1]
        return text + "..."

    def _say_line(self, d, xy, text, font, colour, width):
        """Draw 'words to say  ->  action': the words in SAY_RGB, the rest in colour."""
        say, arrow, rest = text.partition("  ->  ")
        if not arrow:
            return d.text(xy, self._fit(d, text, font, width), font=font, fill=colour)
        say = self._fit(d, say, font, width)
        d.text(xy, say, font=font, fill=SAY_RGB)
        x = xy[0] + d.textlength(say, font=font)
        d.text((x, xy[1]), self._fit(d, arrow + rest, font, max(0, width - (x - xy[0]))), font=font, fill=colour)

    def _slots(self, mode, langs):
        """Rows shared by all language columns: [(labels, colour)], stops first, then ACTIONS order."""
        group_of = {lab: g for g in CMD_GROUPS for lab in g}
        used = {row[0] for l in langs for _, row in self.recs[l]["cmds"]}
        slots, seen = [], set()
        for row in ACTIONS:
            lab = row[0]
            if lab not in used or lab in seen or not (row in _STOPS or allowed(row[2], mode)):
                continue
            g = tuple(x for x in group_of.get(lab, (lab,)) if x in used)
            seen.update(g)
            slots.append((g, self.RED if row in _STOPS else self.WHITE))
        slots.sort(key=lambda sl: sl[1] != self.RED)                # stops first (stable)
        for lab, after in CMD_ROW_AFTER.items():                    # move rows under another row
            mine = [sl for sl in slots if lab in sl[0]]
            if mine and any(after in sl[0] for sl in slots):
                slots.remove(mine[0])
                i = next(i for i, sl in enumerate(slots) if after in sl[0])
                slots.insert(i + 1, mine[0])
        return slots

    def _column(self, lang, slots, locked=None):
        """[(text, colour, thumb label or None)] for one language, one entry per slot (may be empty)."""
        r = self.recs[lang]
        q = lambda p: f'"{p}"' + (f" ({self.romaji[p]})" if lang == "jp" and p in self.romaji else "")
        out = [(f"{lang.upper()}  {LANG_NAMES.get(lang, '')}", self.YEL, None)]
        for labs, col in slots:
            ps = [p for lab in labs for p, row in r["cmds"] if row[0] == lab]
            out.append((" / ".join(q(p) for p in ps), SAY_RGB if col == self.WHITE else col, labs[0]))
        if LANG_SWITCH and len(LANGUAGES) > 1 and locked is None:
            out += [(t, c, None) for p in r["switch"] for t, c in self._switch_rows(lang, p)]
        return out

    @staticmethod
    def _floor_ring(d, cx, cy, rx, ry, a0, a1, c, lw):
        """Part of a floor ellipse (degrees, 0 = right, 90 = towards the viewer)."""
        d.arc([cx - rx, cy - ry, cx + rx, cy + ry], a0, a1, fill=c, width=lw)

    def _thumb(self, label):
        """Twin render on a fixed 2*THUMB_PX x THUMB_PX canvas, feet on one line, standing height
        THUMB_STAND_FRAC * THUMB_PX in every render, plus arrows (cached; None if missing)."""
        if label in self._thumbs:
            return self._thumbs[label]
        if label in THUMB_NONE:
            self._thumbs[label] = None
            return None
        out = None
        name, which = THUMB_FILES.get(label, (re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_"), "mid"))
        folder = THUMB_DIR if os.path.isabs(THUMB_DIR) else os.path.join(_HERE, THUMB_DIR)
        for ext in (".gif", ".png"):
            path = os.path.join(folder, name + ext)
            if not os.path.exists(path):
                continue
            try:
                g = Image.open(path)
                n = getattr(g, "n_frames", 1)
                ref = g.convert("RGBA").getchannel("A").getbbox()      # frame 0 = standing: sets the scale
                g.seek(min(which, n - 1) if isinstance(which, int) else {"first": 0, "last": n - 1}.get(which, n // 2))
                im = g.convert("RGBA")
                box = im.getchannel("A").getbbox() or (0, 0, im.width, im.height)
                im = im.crop(box)
                W, H, foot = 2 * THUMB_PX, THUMB_PX, THUMB_PX - 5
                k = THUMB_STAND_FRAC * THUMB_PX / max(1, ref[3] - ref[1])
                if label not in THUMB_KEEP_SCALE:                         # same visual size for all
                    k = math.sqrt(THUMB_AREA_PX / max(1, im.width * im.height))
                if THUMB_ARROWS.get(label) == "jump":
                    k *= 0.8                                              # room for the arrow above
                k = min(k, (foot - 1) / im.height, (W - 4) / im.width)  # tall poses still fit
                im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
                kind = THUMB_ARROWS.get(label)
                x = (W - im.width) // 2                                   # centred like every render
                xy = (x, foot - im.height)
                extra = {"beam": THUMB_BEAM_PX[0], "jump": 6}.get(kind, 0)   # may reach into the text gap
                out = Image.new("RGBA", (W + extra, H), (0, 0, 0, 0))
                d = ImageDraw.Draw(out)
                c, lw = THUMB_ARROW_RGB + (255,), max(2, H // 14)
                cx, rx, ry = x + im.width / 2, min(W / 2 - 2, im.width * 0.62), 4
                if kind == "turn":                                       # back half of the ring
                    self._floor_ring(d, cx, foot - 1, rx, ry, 180, 360, c, lw)
                out.alpha_composite(im, xy)
                d = ImageDraw.Draw(out)
                if kind == "turn":                                       # front half + arrowheads
                    self._floor_ring(d, cx, foot - 1, rx, ry, 0, 70, c, lw)
                    self._floor_ring(d, cx, foot - 1, rx, ry, 110, 180, c, lw)
                    for ang, sgn in ((70, 1), (110, -1)):
                        t = math.radians(ang)
                        px, py = cx + rx * math.cos(t), foot - 1 + ry * math.sin(t)
                        d.polygon([(px - sgn * 6, py - 3), (px - sgn * 6, py + 4), (px + sgn * 1, py)], fill=c)
                elif kind == "fwd_back":                                 # double arrow under the feet
                    y, a = foot + 2, 5
                    x0, x1 = max(1, xy[0] - 2), min(W - 2, xy[0] + im.width + 2)
                    d.line([(x0 + a, y), (x1 - a, y)], fill=c, width=lw)
                    d.polygon([(x0, y), (x0 + a + 1, y - 3), (x0 + a + 1, y + 3)], fill=c)
                    d.polygon([(x1, y), (x1 - a - 1, y - 3), (x1 - a - 1, y + 3)], fill=c)
                elif kind == "jump":                                     # curved arrow: up over the dog, down in front
                    top = xy[1]
                    p0 = (xy[0] + im.width * 0.1, top - 1)
                    p2 = (xy[0] + im.width + 5, top + im.height * 0.4)
                    p1 = ((p0[0] + p2[0]) / 2 - 2, top - 13)
                    pts = [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                            (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
                           for t in (i / 16 for i in range(17))]
                    d.line(pts[:-2], fill=c, width=lw, joint="curve")
                    (ax, ay), (bx, by) = pts[-3], pts[-1]
                    L = math.hypot(bx - ax, by - ay) or 1
                    ux, uy = (bx - ax) / L, (by - ay) / L
                    d.polygon([(bx, by), (bx - 6 * ux - 3.5 * uy, by - 6 * uy + 3.5 * ux),
                               (bx - 6 * ux + 3.5 * uy, by - 6 * uy - 3.5 * ux)], fill=c)
                elif kind == "beam":                                     # light cone from the head lamp
                    lx = xy[0] + THUMB_LAMP_FRAC[0] * im.width
                    ly = xy[1] + THUMB_LAMP_FRAC[1] * im.height
                    beam = Image.new("RGBA", out.size, (0, 0, 0, 0))
                    ImageDraw.Draw(beam).polygon([(lx, ly), (lx + THUMB_BEAM_PX[0], ly - THUMB_BEAM_PX[1]),
                                                  (lx + THUMB_BEAM_PX[0], ly + THUMB_BEAM_PX[2])],
                                                 fill=THUMB_BEAM_RGBA)
                    out.alpha_composite(beam)
                    ImageDraw.Draw(out).ellipse([lx - 1.5, ly - 1.5, lx + 1.5, ly + 1.5], fill=(255, 255, 220, 255))
            except Exception as e:
                print(f"Status window: render '{name}' failed: {e}")
                out = None
            break
        if out is None:
            print(f"Status window: no render for '{label}' ({name}.gif/.png in {THUMB_DIR})")
        self._thumbs[label] = out
        return out

    def _switch_rows(self, lang, p):
        """Two rows: '"phrase" ("romaji")' (green), then '->  explanation (switch to NAME)'."""
        rom = f' ("{self.romaji[p]}")' if p in self.romaji else ""
        expl = LANG_SWITCH_TEXT.get(lang, "")
        return [(f'"{p}"{rom}', SAY_RGB),
                (f'      ->  {expl + " " if expl else ""}(switch to {LANG_NAMES.get(lang, lang)})', self.GREY)]

    def _others(self, active):
        """Locked to one language: the other languages' switch (and with switch_stop, stop) phrases."""
        out = []
        if LOCKED_OTHERS == "off":
            return out
        for lang in LANGUAGES:
            if lang == active:
                continue
            r = self.recs[lang]
            stops = [p for p, row in r["cmds"] if row in _STOPS] if STOPS_ANY_LANGUAGE else []
            if stops:
                out.append((" / ".join(f'"{p}"' for p in stops) + f"  ->  stop ({lang.upper()})", self.RED, lang))
            out += [(t, c, lang) for p in r["switch"] for t, c in self._switch_rows(lang, p)]
        return out

    def _panel_img(self, mode, active, width):
        key = (mode, active, width)
        if key == self._panel_key:
            return self._panel
        langs = LANGUAGES if active == "all" else [active]
        slots = self._slots(mode, langs)
        cols = [(l, [(t, c, th, l) for t, c, th in self._column(l, slots, None if active == "all" else l)])
                for l in langs]
        if active != "all":
            cols[0][1].extend([("", self.GREY, None, active)] + [(t, c, None, fl) for t, c, fl in self._others(active)])
        thumbs = SHOW_THUMBS and Image is not None
        tw = 2 * THUMB_PX if thumbs else 0                         # render column width
        lh_txt = FONT_PX + 6
        lh_row = max(lh_txt, THUMB_PX + 4) if thumbs else lh_txt
        heights = lambda col: [lh_row if th else lh_txt for _, _, th, _ in col]
        blocks = [cols[i:i + CMD_COLS_PER_ROW] for i in range(0, len(cols), CMD_COLS_PER_ROW)]
        h = 34 + sum(max(sum(heights(c)) for _, c in b) + 10 for b in blocks)
        img = Image.new("RGB", (width, h), (40, 40, 40))
        d = ImageDraw.Draw(img)
        d.text((10, 6), f"Say (allowed in {mode.upper()} mode):", font=self.fonts["default"], fill=self.GREY)
        y = 34
        for b in blocks:
            for k, (lang, col) in enumerate(b):
                x0, yy = 10 + k * CMD_COL_W_PX, y
                for (t, c, th, fl), rh in zip(col, heights(col)):
                    tx, ty = x0, yy + (rh - lh_txt) // 2
                    if th and thumbs:
                        im = self._thumb(th)
                        if im is not None:
                            img.paste(im, (x0, yy + 2), im)
                        tx = x0 + tw + 6
                    if t:
                        self._say_line(d, (tx, ty), t, self.fonts[fl], c, CMD_COL_W_PX - 16 - (tx - x0))
                    yy += rh
            y += max(sum(heights(c)) for _, c in b) + 10
        self._panel_key, self._panel = key, img
        return img

    def render(self, mode, active, heard, msg, msg_ok, pending, walk, footer):
        n = len(LANGUAGES) if active == "all" else 1
        width = max(900, min(n, CMD_COLS_PER_ROW) * CMD_COL_W_PX + 20)
        lang_txt = (f"LANGUAGE: ALL ({' + '.join(l.upper() for l in LANGUAGES)})" if active == "all"
                    else f"LANGUAGE: {LANG_NAMES.get(active, active.upper())} ONLY")
        if not self.pil:
            return self._render_cv(mode, lang_txt, heard, msg, msg_ok, pending, walk, footer)
        panel = self._panel_img(mode, active, width) if SHOW_COMMANDS else None
        lh = FONT_PX + 8
        top = 60 + 40 + lh * len(LANGUAGES) + 3 * lh
        h = top + (panel.height if panel else 0) + 40
        img = Image.new("RGB", (width, h), self.BG)
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, width, 56], fill=self.LANG_BG["all" if active == "all" else "one"])
        d.text((12, 10), lang_txt, font=self.fonts["big"], fill=self.WHITE)
        d.text((12, 64), f"MODE: {mode.upper()}" + ("    [DRY RUN]" if DRY_RUN else ""),
               font=self.fonts["big"], fill=self.YEL)
        live = time.monotonic() - _mic["last"] < MIC_SILENT_S
        mic_txt = f"MIC: {_mic['label']}" + ("" if live else "  (no audio)")
        d.text((width - 12, 72), self._fit(d, mic_txt, self.fonts["default"], width // 2), anchor="ra",
               font=self.fonts["default"], fill=self.GREEN if live else self.RED)
        y = 104
        for lang in LANGUAGES:
            t = heard.get(lang)
            fresh = t and time.monotonic() - t[3] < 5
            pre = f"[{lang}] "
            d.text((12, y), pre, font=self.fonts[lang], fill=self.WHITE if fresh else self.GREY)
            x = 12 + d.textlength(pre, font=self.fonts[lang])
            if t and not fresh:                         # older than 5 s: all grey
                d.text((x, y), self._fit(d, f'"{t[0]}"  conf {t[1]:.2f}  ->  {t[2]}', self.fonts[lang], width - 24 - x),
                       font=self.fonts[lang], fill=self.GREY)
            elif t:                                     # the heard words in green
                q = self._fit(d, f'"{t[0]}"', self.fonts[lang], width - 24 - x)
                d.text((x, y), q, font=self.fonts[lang], fill=SAY_RGB)
                x += d.textlength(q, font=self.fonts[lang])
                d.text((x, y), self._fit(d, f"  conf {t[1]:.2f}  ->  {t[2]}", self.fonts[lang], max(0, width - 24 - x)),
                       font=self.fonts[lang], fill=self.WHITE)
            else:
                d.text((x, y), "-", font=self.fonts[lang], fill=self.GREY)
            y += lh
        if msg:
            d.text((12, y), msg, font=self.fonts["default"], fill=self.GREEN if msg_ok else self.RED)
        y += lh
        if pending:
            d.text((12, y), pending, font=self.fonts["default"], fill=self.YEL)
        y += lh
        if walk:
            d.text((12, y), walk, font=self.fonts["default"], fill=self.GREEN)
        y += lh
        if panel:
            img.paste(panel, (0, y))
            y += panel.height
        d.text((12, y + 10), footer, font=self.fonts["default"], fill=self.WHITE)
        return np.asarray(img)[:, :, ::-1].copy()

    def _render_cv(self, mode, lang_txt, heard, msg, msg_ok, pending, walk, footer):
        view = np.full((330, 900, 3), 30, np.uint8)
        put = lambda t, y, c, s=0.7, w=2: cv2.putText(view, t.encode("ascii", "replace").decode(), (10, y),
                                                      cv2.FONT_HERSHEY_SIMPLEX, s, c, w)
        put(lang_txt, 35, (255, 160, 40), 0.9)
        put(f"MODE: {mode.upper()}" + ("   [DRY RUN]" if DRY_RUN else ""), 75, _YEL, 0.9)
        put(f"MIC: {_mic['label']}", 290, _WHITE, 0.5, 1)
        y = 110
        for lang in LANGUAGES:
            t = heard.get(lang)
            put(f"[{lang}] " + (f"{t[0] if t[0].isascii() else ''} conf {t[1]:.2f} -> {t[2]}" if t else "-"), y, _WHITE, 0.6, 1)
            y += 26
        if msg:
            put(msg, y + 10, _GREEN if msg_ok else _RED)
        if pending:
            put(pending, y + 45, _YEL)
        if walk:
            put(walk, y + 80, _GREEN)
        put(footer, 315, _WHITE, 0.55, 1)
        return view


# ---- Main -------------------------------------------------------------------
def main():
    mode = DEFAULT_MODE
    print(f"\n=== MODE: {mode.upper()} ===\n{MODE_TEXT[mode]}")
    word = RISKY_CONFIRM_WORD if mode == "risky" else "yes"
    ans = input(f"Type '{word}' to approve mode '{mode}': ").strip()
    if (ans.lower() if word == "yes" else ans) != word:
        sys.exit("Mode not approved. Nothing was sent.")
    recs = build_recognisers()
    os.makedirs(_LOG_DIR, exist_ok=True)

    # WebRTC runs in a background asyncio loop; OpenCV stays on the main thread (macOS).
    loop = asyncio.new_event_loop()
    threading.Thread(target=loop.run_forever, daemon=True).start()
    audio_q, heard_q = queue.Queue(maxsize=200), queue.Queue()
    state = {"yaw": None, "walk": {"dir": 0, "step": 0, "dist": 0.0}}

    def on_state(msg):
        try:
            state["yaw"] = float(msg["data"]["imu_state"]["rpy"][2])
        except (KeyError, IndexError, TypeError, ValueError):
            pass

    async def on_audio(frame):                                # dog mic: 48 kHz stereo int16
        _mic["last"] = time.monotonic()
        ch = len(frame.layout.channels)
        mono = frame.to_ndarray().reshape(-1, ch).mean(axis=1)
        try:
            audio_q.put_nowait(to_asr_rate(mono, frame.sample_rate))
        except queue.Full:
            pass

    conn = stream = None
    if ROBOT_CONNECT:
        ip = resolve_ip()
        print(f"Connecting via {CONN_METHOD} to {ip}...")
        conn = UnitreeWebRTCConnection(getattr(WebRTCConnectionMethod, CONN_METHOD), ip=ip)

        async def setup():
            await conn.connect()
            if CHECK_MOTION_MODE:                     # read-only: never changes the mode
                try:
                    resp = await asyncio.wait_for(conn.datachannel.pub_sub.publish_request_new(
                        "rt/api/motion_switcher/request", {"api_id": 1001}), timeout=5)
                    name = json.loads(resp["data"]["data"]).get("name")
                    if name:
                        _motion.update(mode=name, source="read from dog")
                except Exception as e:
                    print(f"Motion mode could not be read ({type(e).__name__}); using '{MOTION_MODE_FALLBACK}'.")
                print(f"Motion mode: {_motion['mode']} ({_motion['source']})")
            if TURN_USE_IMU:
                conn.datachannel.pub_sub.subscribe(_TOPIC_STATE, on_state)
            if _DOG_MIC:
                conn.audio.switchAudioChannel(True)
                conn.audio.add_track_callback(on_audio)
        asyncio.run_coroutine_threadsafe(setup(), loop).result(timeout=30)
    if not _DOG_MIC:
        import sounddevice as sd

        def on_mic(indata, frames, t, status):
            _mic["last"] = time.monotonic()
            try:
                audio_q.put_nowait(bytes(indata))
            except queue.Full:
                pass
        stream = sd.RawInputStream(samplerate=ASR_RATE, blocksize=_BLOCK, dtype="int16", channels=1,
                                   device=None if MIC_SOURCE == "laptop" else MIC_SOURCE,
                                   callback=on_mic)
        stream.start()                                         # macOS: allow microphone access
        try:
            name = sd.query_devices(None if MIC_SOURCE == "laptop" else MIC_SOURCE, "input")["name"]
        except Exception:
            name = "?"
        _mic["label"] = (f"laptop default: {name}" if MIC_SOURCE == "laptop" else f"device {MIC_SOURCE}: {name}")
    print(f"Microphone: {_mic['label']}")
    threading.Thread(target=recogniser, args=(audio_q, heard_q, recs), daemon=True).start()

    fh = open(_LOG_PATH, "w", newline="", encoding="utf-8")   # UTF-8 on Windows too (Japanese, Hindi ...)
    log = csv.writer(fh)
    log.writerow(["wall_time", "topic", "data_json", "note"])
    sender = Sender(conn, log, state) if conn else None
    stamp = lambda: datetime.now().isoformat(timespec="milliseconds")
    log.writerow([stamp(), "-", "-", f"mode approved: {mode}; mic: {MIC_SOURCE}; languages: {LANGUAGES}"])
    run_row = lambda row: asyncio.run_coroutine_threadsafe(sender.run(row), loop)
    win = StatusWindow(recs)
    walk = state["walk"]

    busy, busy_how, busy_dur, cool_until = None, "", 0.0, 0.0
    pending = None                               # ("action", row, until) or ("mode", m, until)
    active = LANG_START if LANG_SWITCH else "all"   # "all" or one language code
    _listen["active"] = active
    cands = []                                   # (time, lang, conf, row) waiting for arbitration
    heard, msg, msg_until = {}, "", 0.0          # heard: lang -> (text, conf, result, time)
    print(f"Listening ({MIC_SOURCE} mic){'' if ROBOT_CONNECT else ', NO ROBOT'}. "
          f"{'DRY RUN - voice sends nothing. ' if DRY_RUN else ''}Languages: {', '.join(LANGUAGES)}"
          f" (listening to: {active})\n"
          f"Keys: {ESTOP_KEY} = EMERGENCY STOP, {RESET_KEY} = RESET, {SIT_KEY} = SIT, m = mode, "
          f"{LANG_KEY} = language, y = confirm, q = quit. Log: {_LOG_PATH}")

    def dispatch(row, now, force=False):
        """Send one ACTIONS row (or pretend to). force = key press or stop command."""
        nonlocal busy, busy_how, busy_dur
        if sender is None:
            log.writerow([stamp(), "-", "-", f"no robot: {row[0]}"])
            return f"NO ROBOT: would send {row[0]}"
        if DRY_RUN and not force:
            log.writerow([stamp(), "-", "-", f"dry run: {row[0]}"])
            return f"DRY RUN: would send {row[0]}"
        if busy is not None:
            busy.cancel()                                # ends a turn / walk (sends StopMove)
        # turns and walks have already finished when their task ends: only COOLDOWN_S after them
        busy, busy_how = run_row(row), row[3]
        busy_dur = 0.0 if row[3].startswith(("turn:", "walk:")) else row[4]
        return f"SENT: {row[0]}"

    def set_language(lang, how):
        nonlocal active, cands
        active, cands = lang, []
        _listen["active"] = lang                         # recogniser thread: others get the tiny grammar
        log.writerow([stamp(), "-", "-", f"language: {lang} ({how})"])
        return f"listening to: {'ALL ' + '+'.join(LANGUAGES) if lang == 'all' else LANG_NAMES.get(lang, lang)}"

    def act(row, now):
        """Decide what to do with one accepted voice command; returns the message."""
        nonlocal pending
        moving = busy is not None and busy_how.startswith(("walk:", "turn:"))
        if row in _STOPS:                                # no busy / cooldown / mode checks
            pending = None
            return dispatch(row, now, force=STOP_IN_DRY_RUN)
        if not allowed(row[2], mode):
            return f"{row[0]} blocked in {mode}"
        if row[3].startswith("speed:"):
            if not (busy is not None and walk["dir"]):
                return f"{row[0]}: only while walking"
            speeds = WALK_SPEEDS_MPS if walk["dir"] > 0 else WALK_BACK_SPEEDS_MPS
            walk["step"] = min(max(walk["step"] + int(row[3][6:]), 0), len(speeds) - 1)
            walk["dist"] = 0.0                           # WALK_MAX_M counts again from here
            log.writerow([stamp(), "-", "-", f"{row[0]}: {speeds[walk['step']]} m/s"])
            return f"{row[0]}: {speeds[walk['step']]} m/s (step {walk['step'] + 1}/{len(speeds)})"
        if moving and row[3].startswith(("walk:", "turn:")):
            return dispatch(row, now)                    # switch between walking and turning
        if moving:
            return f"{row[0]} ignored while moving (say stop first)"
        if busy is not None or now < cool_until or pending:
            return f"{row[0]} ignored (busy / cooldown)"
        if (row[2] == "move" and CONFIRM_MOVE) or (row[2] == "risky" and CONFIRM_RISKY):
            pending = ("action", row, now + CONFIRM_WINDOW_S)
            return ""
        return dispatch(row, now)

    def show(m):
        nonlocal msg, msg_until
        if m:
            msg, msg_until = m, time.monotonic() + 3.0
            print(m)

    try:
        while True:
            now = time.monotonic()
            if busy is not None and busy.done():
                busy, busy_how, cool_until = None, "", now + busy_dur + COOLDOWN_S
            try:
                lang, text, conf, row, switch = heard_q.get_nowait()
            except queue.Empty:
                text = None
            if text:
                result = (f"switch to {LANG_NAMES.get(switch, switch)}" if switch and LANG_SWITCH
                          else row[0] if row else "ignored")
                if text != "[unk]":                      # "[unk]" = not one of the phrases: not shown
                    heard[lang] = (text, conf, result, now)
                if PRINT_HEARD:
                    print(f'heard: [{lang}] "{text}"  conf {conf:.2f} -> {result}')
                log.writerow([stamp(), "-", "-", f'heard: [{lang}] "{text}" conf {conf:.2f} -> {result}'])
                if switch and LANG_SWITCH:
                    show(set_language(switch, "voice"))
                elif row is not None:
                    other = active != "all" and lang != active
                    if other and not (STOPS_ANY_LANGUAGE and row in _STOPS):
                        show(f"{row[0]} ignored: listening to {LANG_NAMES.get(active, active)} only")
                    elif (row[0] in ARBITRATE_SKIP or ARBITRATE_S <= 0 or active != "all"
                          or len(LANGUAGES) == 1):
                        show(act(row, now))
                    else:
                        cands.append((now, lang, conf, row))
            if cands and now - cands[0][0] >= ARBITRATE_S:  # several languages: best confidence wins
                best = max(cands, key=lambda c: c[2])
                rivals = [c for c in cands if c[3] is not best[3] and best[2] - c[2] < ARBITRATE_TIE]
                if rivals:
                    show(f"unclear: {best[3][0]} ({best[1]}) vs {rivals[0][3][0]} ({rivals[0][1]}): nothing sent")
                else:
                    if len(cands) > 1:
                        log.writerow([stamp(), "-", "-", f"arbitration: {best[1]} {best[3][0]} wins of "
                                      + ", ".join(f"{c[1]} {c[3][0]} {c[2]:.2f}" for c in cands)])
                    show(act(best[3], now))
                cands = []
            if pending and now > pending[2]:
                pending = None
                show("confirmation timed out")

            # Status window (also receives the keys)
            status = ("SENDING..." if busy is not None else
                      f"COOLDOWN {cool_until - now:.1f}s" if now < cool_until else "listening")
            walk_txt = ""
            if busy is not None and walk["dir"]:
                speeds = WALK_SPEEDS_MPS if walk["dir"] > 0 else WALK_BACK_SPEEDS_MPS
                walk_txt = (f"WALKING {'FORWARD' if walk['dir'] > 0 else 'BACKWARD'} {speeds[walk['step']]} m/s "
                            f"(step {walk['step'] + 1}/{len(speeds)}), {walk['dist']:.1f} / {WALK_MAX_M} m")
            pend_txt = ""
            if pending:
                what = (f"Press y to send {pending[1][0]}" if pending[0] == "action"
                        else f"Press y to approve mode {pending[1].upper()}")
                pend_txt = f"{what} ({pending[2] - now:.0f}s)"
            cv2.imshow("Go2 voice control", win.render(
                mode, active, heard, msg if now < msg_until else "", not any(w in msg for w in ("blocked", "ignored", "unclear", "timed out", "only while")),
                pend_txt, walk_txt,
                f"{status}    {ESTOP_KEY}=STOP {RESET_KEY}=RESET {SIT_KEY}=SIT m=mode {LANG_KEY}=language q=quit"))

            key = cv2.waitKey(30) & 0xFF
            now = time.monotonic()
            if key in _KEYMAP:
                row, pending = _KEYMAP[key], None
                show(dispatch(row, now, force=True) if allowed(row[2], mode) else f"{row[0]} blocked in {mode}")
            elif key == ord(LANG_KEY) and LANG_SWITCH and len(LANGUAGES) > 1:
                order = ["all"] + LANGUAGES
                show(set_language(order[(order.index(active) + 1) % len(order)], "key"))
            elif key == ord("m"):
                nxt = _MODE_CYCLE[(_MODE_CYCLE.index(mode) + 1) % len(_MODE_CYCLE)] \
                    if mode in _MODE_CYCLE else _MODE_CYCLE[-1]
                pending = ("mode", nxt, now + CONFIRM_WINDOW_S)
                print(f"\nMode {nxt.upper()}: {MODE_TEXT[nxt]}\nPress y in the status window to approve.")
            elif key == ord("y") and pending and now <= pending[2]:
                if pending[0] == "mode":
                    mode = pending[1]
                    log.writerow([stamp(), "-", "-", f"mode approved: {mode}"])
                    if busy is not None and busy_how.startswith(("walk:", "turn:")) and not allowed("move", mode):
                        busy.cancel()                    # leaving move mode ends walking / turning
                    p, pending = pending, None
                    show(f"mode approved: {p[1]}")
                else:
                    p, pending = pending, None
                    show(dispatch(p[1], now))
            elif key in (ord("q"), 27):
                break
    finally:
        cv2.destroyAllWindows()
        if stream is not None:
            stream.stop()
            stream.close()
        audio_q.put(None)
        try:
            if busy is not None and not busy.done():           # e.g. a turn: stop it first
                busy.cancel()
                time.sleep(0.3)
            if conn is not None:
                asyncio.run_coroutine_threadsafe(conn.disconnect(), loop).result(timeout=5)
        except Exception:
            pass
        fh.close()
        print(f"Log saved: {_LOG_PATH}")


if __name__ == "__main__":
    main()
