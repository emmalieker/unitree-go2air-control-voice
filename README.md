# Unitree Go2 Air Control (Voice) – spoken commands for the Go2 Air robot dog

Control a **Unitree Go2 robot dog** with **spoken commands** ("sit" → it sits) in **13 languages** (English, Japanese, German and more), recognised **offline** on the laptop. There is a safety mode that limits which actions can be sent. This is the voice version of [unitree-go2air-control-keyboard](https://github.com/emmalieker/unitree-go2air-control-keyboard) and [unitree-go2air-control-gestures](https://github.com/emmalieker/unitree-go2air-control-gestures), and it uses the same action table and safety modes.

[Vosk](https://alphacephei.com/vosk/) (offline speech recognition, [models](https://alphacephei.com/vosk/models)) runs with a **restricted grammar**: it can only output the phrases in `COMMANDS`, or `[unk]` for anything else. A command fires only when a whole utterance is exactly one phrase and every word reaches `MIN_CONF` (`MIN_CONF_SHORT` for short phrases such as "sit" or ダウン). If several languages hear a command at once, the one with the highest confidence wins (`ARBITRATE_S`), and a near tie sends nothing. It is then sent as a *virtual remote-control button press* on the `rt/wirelesscontroller` WebRTC topic, or via the Sport/light API, through [unitree_webrtc_connect](https://github.com/legion1581/unitree_webrtc_connect).

![Say a command in English, Japanese, German or many other languages and the Go2 acts](docs/voice_concept.png)

<table>
<tr><td><img src="docs/voice_sit.gif" width="400" alt="sit / おすわり / Sitz -> Sit Down"></td><td><img src="docs/voice_show_me_love.gif" width="400" alt="show me love / だいすき / Hab dich lieb -> Love"></td></tr>
<tr><td><img src="docs/voice_shake_hands.gif" width="400" alt="shake hands / おて して / Pfote -> Shake Hands"></td><td><img src="docs/voice_down.gif" width="400" alt="down / ダウン / Platz -> Damping"></td></tr>
</table>

> **Status:** v1.7.2 (1.7.2 adds Windows fonts and a UTF-8 log; not yet run on Windows). **English, German, Dutch and Japanese** tested live by the author with the Mac's built-in microphone and the real Vosk models (2026-12-10). French, Spanish and Italian are next. The phrases for Portuguese, Polish, Russian, Chinese, Korean and Hindi are unverified first drafts. Voice walking, the turns, Pounce and Jump Forward are not yet tested by voice on the real dog. The microphone is the Mac's by default (`MIC_SOURCE = "laptop"`). The dog's own microphone (`MIC_SOURCE = "dog"`, received over WebRTC as in the library's `live_recv_audio.py` example) is **experimental and does not work on the Go2 Air** (no audio arrived in our test on 2026-12-11); it may need a Pro/EDU model (unconfirmed).

## Languages

`LANGUAGES` (master value) selects one or more languages, default `["en", "de", "jp"]`. Each selected language gets its own Vosk model and recogniser (about 300 MB of RAM each), all listening to the same microphone, and a command in any of them fires. **Only the selected languages are downloaded** (once, to `~/.cache/vosk`, about 40–50 MB each): `vosk.Model(model_name=...)` fetches a model the first time it is used.

| Code | Model | Example phrases |
|---|---|---|
| `"en"` | `vosk-model-small-en-us-0.15` | sit, show me love, shake hands, down |
| `"jp"` | `vosk-model-small-ja-0.22` | おすわり *osuwari*, だいすき *daisuki*, おて して *ote shite*, ダウン *daun* |
| `"de"` | `vosk-model-small-de-0.15` | Sitz, Hab dich lieb, Pfote, Platz |
| `"fr"` | `vosk-model-small-fr-0.22` | assis, câlin, donne la patte, à terre |
| `"es"` | `vosk-model-small-es-0.42` | siéntate, te quiero, dame la pata, abajo |
| `"it"` | `vosk-model-small-it-0.22` | seduto, ti voglio bene, dammi la zampa, giù |
| `"nl"` | `vosk-model-small-nl-0.22` | zit, knuffel, geef poot, plat |
| `"pt"` | `vosk-model-small-pt-0.3` | senta, te amo, dá a pata, abaixa |
| `"pl"` | `vosk-model-small-pl-0.22` | siad, kocham cię, daj łapę, padnij |
| `"ru"` | `vosk-model-small-ru-0.22` | сидеть, люблю, дай лапу, падай |
| `"zh"` | `vosk-model-small-cn-0.22` | 坐下, 我爱你, 握手, 倒下 |
| `"ko"` | `vosk-model-small-ko-0.22` (82 MB) | 앉아, 사랑해, 손, 쓰러져 |
| `"hi"` | `vosk-model-small-hi-0.22` | बैठो, प्यार, हाथ मिलाओ, नीचे |

Tested live with the Mac's built-in microphone: English, German, Dutch and Japanese. The other phrases are first drafts and still need checking by native speakers.

The full phrase lists are in `COMMANDS` (one dict per language), and the script header has a Japanese cheat sheet with romaji. At start-up, any phrase with a word the model does not know is dropped with a warning. For Japanese, Chinese and Korean, a phrase the model does not know as one word is first split into words it knows (`AUTO_SPLIT`, e.g. 電気つけて → 電気 つけ て). **List only one spelling per pronunciation:** two spellings of the same sound (大好き / だいすき) split the recogniser's confidence (0.50 each), so neither fires.

### Switching the listening language

The dog starts listening to all `LANGUAGES` at once (`LANG_START = "all"`). Saying **"I speak …" in a language** switches it to that language only, until another "I speak …" phrase (or key `l`): "i speak english", "ich spreche deutsch", にほんご はなします *nihongo hanashimasu* (all 13 phrases are in `LANG_WORDS`). While it is locked to one language, the other languages really listen only for their own "I speak …" phrase (`LOCKED_OTHERS = "switch"`), so they can no longer fire commands or stops by mishearing (e.g. English speech heard as Japanese ダウン → Damping). `"switch_stop"` also keeps their stop phrases; `"off"` makes them deaf (switch back with key `l` only). The locked language keeps its own stop phrases, and key `0` always works. The window lists every available switch phrase (with romaji for Japanese) and what it does, in that language: e.g. "にほんご はなします" ("nihongo hanashimasu") → 日本語だけ聞く (switch to JAPANESE). Set `LANG_SWITCH = False` to always listen to all languages.

### Status window

The **Go2 voice control** window always shows the listening language (top banner), the mode, the microphone in use (`MIC_SOURCE` and the device name; red "(no audio)" when nothing arrives for `MIC_SILENT_S` = 2 s), the last phrase each language heard, and **the list of phrases allowed right now**: it gets longer in move mode and short in freeze mode. Each action is one row with all its phrases ("sit" / "sit down") and a twin render on the left (`docs/actions/`, all at the same scale; a double arrow under the feet for walking, a ring around the feet for turning, a light beam for the head light). "faster" / "slower" share one row without a render (`THUMB_NONE`) right under walking, followed by "stop" (`CMD_ROW_AFTER`), on the same row in every language column. The words to say are green and in quotation marks; stop actions are red. Pillow draws the text in every script with the fonts macOS ships (`FONT_FILES`); without Pillow the window falls back to ASCII text without the list. Running several languages adds CPU load, and a word in one language can occasionally be heard as a short command in another: test with `ROBOT_CONNECT = False` first.

## All commands in every language

Every phrase the script listens for, per action. Say the phrase exactly as written (case does not matter). Only the languages in `LANGUAGES` are active. Phrases a model does not know are dropped at start-up, and the script prints which ones.

<!-- COMMANDS-TABLE:START -->
<table>
<tr><th>Latin script</th><th>Other scripts (Japanese with romaji)</th><th>Action</th></tr>
<tr><td><b>EN</b> down<br><b>DE</b> platz<br><b>IT</b> giù<br><b>ES</b> abajo<br><b>FR</b> à terre<br><b>NL</b> plat<br><b>PT</b> abaixa<br><b>PL</b> padnij</td><td><b>JA</b> ダウン <i>daun</i><br><b>ZH</b> 倒下<br><b>KO</b> 쓰러져<br><b>RU</b> падай<br><b>HI</b> नीचे</td><td align="center"><img src="docs/actions/damping.gif" height="110" alt="Soft emergency stop"><br><b>Soft emergency stop</b><br><sub>soft e-stop: the dog collapses</sub></td></tr>
<tr><td><b>EN</b> stop<br><b>DE</b> stopp · halt<br><b>IT</b> fermo · stop<br><b>ES</b> para · alto<br><b>FR</b> stop · arrête<br><b>NL</b> stop · halt<br><b>PT</b> para · pare<br><b>PL</b> stop · stój</td><td><b>JA</b> とまれ <i>tomare</i> · ストップ <i>sutoppu</i><br><b>ZH</b> 停 · 停下<br><b>KO</b> 멈춰 · 정지<br><b>RU</b> стоп<br><b>HI</b> रुको</td><td align="center"><b>Halt</b><br><sub>ends a turn or walking</sub></td></tr>
<tr><td><b>EN</b> stand up · reset<br><b>DE</b> steh auf · aufstehen<br><b>IT</b> in piedi · alzati<br><b>ES</b> arriba · levántate<br><b>FR</b> debout<br><b>NL</b> sta op · opstaan<br><b>PT</b> levanta<br><b>PL</b> wstań</td><td><b>JA</b> たって <i>tatte</i><br><b>ZH</b> 站起来<br><b>KO</b> 일어나<br><b>RU</b> встань<br><b>HI</b> खड़े हो · उठो</td><td align="center"><img src="docs/actions/stand_up.gif" height="110" alt="Reset / Stand up from a fall"><br><b>Reset / Stand up from a fall</b></td></tr>
<tr><td><b>EN</b> sit · sit down<br><b>DE</b> sitz<br><b>IT</b> seduto<br><b>ES</b> sentado · siéntate<br><b>FR</b> assis<br><b>NL</b> zit<br><b>PT</b> senta<br><b>PL</b> siad</td><td><b>JA</b> おすわり <i>osuwari</i><br><b>ZH</b> 坐下<br><b>KO</b> 앉아<br><b>RU</b> сидеть<br><b>HI</b> बैठो</td><td align="center"><img src="docs/actions/sit_down.gif" height="110" alt="Sit Down"><br><b>Sit Down</b></td></tr>
<tr><td><b>EN</b> shake hands · paw<br><b>DE</b> pfote · gib pfote<br><b>IT</b> zampa · dammi la zampa<br><b>ES</b> la pata · dame la pata<br><b>FR</b> la patte · donne la patte<br><b>NL</b> poot · geef poot<br><b>PT</b> pata · dá a pata<br><b>PL</b> łapa · daj łapę</td><td><b>JA</b> おて して <i>ote shite</i><br><b>ZH</b> 握手<br><b>KO</b> 손<br><b>RU</b> лапу · дай лапу<br><b>HI</b> हाथ मिलाओ</td><td align="center"><img src="docs/actions/shake_hands.gif" height="110" alt="Shake Hands"><br><b>Shake Hands</b></td></tr>
<tr><td><b>EN</b> hello<br><b>DE</b> hallo<br><b>IT</b> ciao<br><b>ES</b> hola<br><b>FR</b> bonjour<br><b>NL</b> hallo<br><b>PT</b> olá · oi<br><b>PL</b> cześć</td><td><b>JA</b> こんにちは <i>konnichiwa</i><br><b>ZH</b> 你好<br><b>KO</b> 안녕<br><b>RU</b> привет<br><b>HI</b> नमस्ते</td><td align="center"><img src="docs/actions/greet.gif" height="110" alt="Greet"><br><b>Greet</b></td></tr>
<tr><td><b>EN</b> show me love<br><b>DE</b> hab dich lieb<br><b>IT</b> ti voglio bene<br><b>ES</b> te quiero<br><b>FR</b> câlin<br><b>NL</b> knuffel<br><b>PT</b> te amo<br><b>PL</b> kocham cię</td><td><b>JA</b> だいすき <i>daisuki</i><br><b>ZH</b> 我爱你<br><b>KO</b> 사랑해<br><b>RU</b> люблю<br><b>HI</b> प्यार</td><td align="center"><img src="docs/actions/love.gif" height="110" alt="Love"><br><b>Love</b></td></tr>
<tr><td><b>EN</b> stretch<br><b>DE</b> strecken<br><b>IT</b> stiracchiati<br><b>ES</b> estírate<br><b>FR</b> étire toi<br><b>NL</b> rekken<br><b>PT</b> espreguiça<br><b>PL</b> przeciągnij się</td><td><b>JA</b> のび <i>nobi</i><br><b>ZH</b> 伸懒腰<br><b>KO</b> 스트레칭<br><b>RU</b> потянись<br><b>HI</b> अंगड़ाई</td><td align="center"><img src="docs/actions/stretch.gif" height="110" alt="Stretch"><br><b>Stretch</b></td></tr>
<tr><td><b>EN</b> dance<br><b>DE</b> tanzen<br><b>IT</b> balla<br><b>ES</b> baila<br><b>FR</b> danse<br><b>NL</b> dansen<br><b>PT</b> dança<br><b>PL</b> tańcz</td><td><b>JA</b> ダンス <i>dansu</i><br><b>ZH</b> 跳舞<br><b>KO</b> 춤춰<br><b>RU</b> танцуй<br><b>HI</b> नाचो</td><td align="center"><img src="docs/actions/dance.gif" height="110" alt="Dance"><br><b>Dance</b><br><sub>move mode</sub></td></tr>
<tr><td><b>EN</b> pounce / high five<br><b>DE</b> schnapp<br><b>IT</b> balza<br><b>ES</b> abalánzate<br><b>FR</b> bondis<br><b>NL</b> duik<br><b>PT</b> dá o bote<br><b>PL</b> rzuć się</td><td><b>JA</b> とびかかれ <i>tobikakare</i><br><b>ZH</b> 扑<br><b>KO</b> 덮쳐<br><b>RU</b> набросься<br><b>HI</b> झपटो</td><td align="center"><img src="docs/actions/pounce.gif" height="110" alt="Pounce"><br><b>Pounce</b><br><sub>move mode; may not work over Wi-Fi (so far only from the physical remote)</sub></td></tr>
<tr><td><b>EN</b> jump forward<br><b>DE</b> spring<br><b>IT</b> salta<br><b>ES</b> salta<br><b>FR</b> saute<br><b>NL</b> spring<br><b>PT</b> pula<br><b>PL</b> skacz</td><td><b>JA</b> ジャンプ <i>janpu</i><br><b>ZH</b> 跳<br><b>KO</b> 점프<br><b>RU</b> прыгай<br><b>HI</b> कूदो</td><td align="center"><img src="docs/actions/jump_forward.gif" height="110" alt="Jump Forward"><br><b>Jump Forward</b><br><sub>move mode</sub></td></tr>
<tr><td><b>EN</b> turn left<br><b>DE</b> links drehen<br><b>IT</b> gira a sinistra<br><b>ES</b> gira a la izquierda<br><b>FR</b> tourne à gauche<br><b>NL</b> draai links<br><b>PT</b> vira à esquerda<br><b>PL</b> w lewo</td><td><b>JA</b> 左回り <i>hidari-mawari</i><br><b>ZH</b> 左转<br><b>KO</b> 왼쪽으로 돌아<br><b>RU</b> налево<br><b>HI</b> बाएं घूमो</td><td align="center"><img src="docs/actions/turn_left.gif" height="110" alt="Turn left in place"><br><b>Turn left in place</b><br><sub>move mode</sub></td></tr>
<tr><td><b>EN</b> turn right<br><b>DE</b> rechts drehen<br><b>IT</b> gira a destra<br><b>ES</b> gira a la derecha<br><b>FR</b> tourne à droite<br><b>NL</b> draai rechts<br><b>PT</b> vira à direita<br><b>PL</b> w prawo</td><td><b>JA</b> 右回り <i>migi-mawari</i><br><b>ZH</b> 右转<br><b>KO</b> 오른쪽으로 돌아<br><b>RU</b> направо<br><b>HI</b> दाएं घूमो</td><td align="center"><img src="docs/actions/turn_right.gif" height="110" alt="Turn right in place"><br><b>Turn right in place</b><br><sub>move mode</sub></td></tr>
<tr><td><b>EN</b> move forward<br><b>DE</b> vorwärts<br><b>IT</b> avanti<br><b>ES</b> adelante<br><b>FR</b> avance<br><b>NL</b> vooruit<br><b>PT</b> para frente<br><b>PL</b> naprzód</td><td><b>JA</b> すすめ <i>susume</i><br><b>ZH</b> 前进<br><b>KO</b> 앞으로<br><b>RU</b> вперед<br><b>HI</b> आगे</td><td align="center"><img src="docs/actions/walk_forward.gif" height="110" alt="Walk forward"><br><b>Walk forward</b><br><sub>move mode, until stop</sub></td></tr>
<tr><td><b>EN</b> move backward<br><b>DE</b> rückwärts<br><b>IT</b> indietro<br><b>ES</b> atrás<br><b>FR</b> recule<br><b>NL</b> achteruit<br><b>PT</b> para trás<br><b>PL</b> do tyłu</td><td><b>JA</b> さがれ <i>sagare</i><br><b>ZH</b> 后退<br><b>KO</b> 뒤로<br><b>RU</b> назад<br><b>HI</b> पीछे</td><td align="center"><img src="docs/actions/walk_backward.gif" height="110" alt="Walk backward"><br><b>Walk backward</b><br><sub>move mode, until stop</sub></td></tr>
<tr><td><b>EN</b> faster<br><b>DE</b> schneller<br><b>IT</b> più veloce<br><b>ES</b> más rápido<br><b>FR</b> plus vite<br><b>NL</b> sneller<br><b>PT</b> mais rápido<br><b>PL</b> szybciej</td><td><b>JA</b> はやく <i>hayaku</i><br><b>ZH</b> 快点<br><b>KO</b> 빨리<br><b>RU</b> быстрее<br><b>HI</b> तेज</td><td align="center"><b>Faster</b><br><sub>while walking</sub></td></tr>
<tr><td><b>EN</b> slower<br><b>DE</b> langsamer<br><b>IT</b> più piano<br><b>ES</b> más despacio<br><b>FR</b> moins vite<br><b>NL</b> langzamer<br><b>PT</b> mais devagar<br><b>PL</b> wolniej</td><td><b>JA</b> ゆっくり <i>yukkuri</i><br><b>ZH</b> 慢点<br><b>KO</b> 천천히<br><b>RU</b> медленнее<br><b>HI</b> धीरे</td><td align="center"><b>Slower</b><br><sub>while walking</sub></td></tr>
<tr><td><b>EN</b> light on<br><b>DE</b> licht an<br><b>IT</b> accendi la luce<br><b>ES</b> enciende la luz<br><b>FR</b> allume la lumière<br><b>NL</b> licht aan<br><b>PT</b> acende a luz<br><b>PL</b> zapal światło</td><td><b>JA</b> 電気つけて <i>denki tsukete</i><br><b>ZH</b> 开灯<br><b>KO</b> 불 켜<br><b>RU</b> включи свет<br><b>HI</b> लाइट चालू</td><td align="center"><img src="docs/actions/head_light_on.png" height="110" alt="Head light ON (API)"><br><b>Head light ON (API)</b></td></tr>
<tr><td><b>EN</b> light off<br><b>DE</b> licht aus<br><b>IT</b> spegni la luce<br><b>ES</b> apaga la luz<br><b>FR</b> éteins la lumière<br><b>NL</b> licht uit<br><b>PT</b> apaga a luz<br><b>PL</b> zgaś światło</td><td><b>JA</b> 電気消して <i>denki keshite</i><br><b>ZH</b> 关灯<br><b>KO</b> 불 꺼<br><b>RU</b> выключи свет<br><b>HI</b> लाइट बंद</td><td align="center"><img src="docs/actions/head_light_off.png" height="110" alt="Head light OFF (API)"><br><b>Head light OFF (API)</b></td></tr>
<tr><td><b>EN</b> i speak english<br><b>DE</b> ich spreche deutsch<br><b>IT</b> parlo italiano<br><b>ES</b> hablo español<br><b>FR</b> je parle français<br><b>NL</b> ik spreek nederlands<br><b>PT</b> falo português<br><b>PL</b> mówię po polsku</td><td><b>JA</b> にほんご はなします <i>nihongo hanashimasu</i><br><b>ZH</b> 我说中文<br><b>KO</b> 한국어로 말해요<br><b>RU</b> я говорю по русски<br><b>HI</b> मैं हिंदी बोलता हूँ · मैं हिंदी बोलती हूँ</td><td align="center"><b>Switch language</b><br><sub>listen to this language only</sub></td></tr>
</table>
<!-- COMMANDS-TABLE:END -->

## Default commands (English)

| Say | Action | Sent as | Mode class |
|---|---|---|---|
| "down" | **Soft emergency stop (Damping)**: the dog collapses | L2+B | always allowed |
| "stop" | **Halt**: ends a turn or walking | Sport API StopMove | always allowed |
| "stand up" / "reset" | Reset / Stand up from a fall | L2+X | always allowed |
| "sit" / "sit down" | Sit Down | R1+B | stationary |
| "shake hands" / "paw" | Shake Hands | R2+B | stationary |
| "hello" | Greet | L1+A | stationary |
| "show me love" | Love | R2+Y | stationary |
| "stretch" | Stretch | R2+A | stationary |
| "dance" | Dance | L1+B | move |
| "pounce" / "high five" | Pounce (may not work over Wi-Fi: so far it worked only from the physical remote) | R1+X | move |
| "jump forward" | Jump Forward | R1+A | move |
| "turn left" / "turn right" | Turn 360° in place | Sport API Move | move |
| "move forward" / "move backward" | Walk until "stop" (auto-stop after `WALK_MAX_M` = 3 m) | Sport API Move | move |
| "faster" / "slower" | Next / previous speed step while walking (forward 0.3 / 0.6 / 0.9 m/s, backward 0.2 / 0.3 / 0.4 m/s); "move forward" always starts at the slowest | – | move |
| "light on" / "light off" | Head light | light API | freeze |

"down" and "stop" ignore the cooldown and are sent even in `DRY_RUN`. "sit down" is a separate grammar phrase, so the recogniser picks the whole phrase instead of "down". "lie down" is kept in the grammar as a decoy (`DECOY_PHRASES`) that does nothing: Locking Posture / prone (L2+A) was removed in 1.6.9 because it did nothing visible on our Go2 Air. Add, remove or reword phrases in `COMMANDS`. Words the model does not know are reported at start-up.

`DRY_RUN = False` is the default: voice commands are sent to the dog (or the twin). Set `DRY_RUN = True` to only listen and show what was heard (the stop phrases and the keys 0/1/2 still send).

While the dog walks or turns, only "stop", "down", the turns and the walks are taken (a turn command switches from walking to turning). A new command is accepted once the previous action has finished plus `COOLDOWN_S` (default 0.5 s; after a turn or walk only `COOLDOWN_S`). Action durations come from `MEASURED_FINISH_S`: the time from the button press until the dog stopped moving, measured on a Go2 Air (2 recordings per action, 20 Hz body state). Dance is provisional (15 s; the 12 s recording ended mid-dance).

### What the actions look like

Rendered in a MuJoCo digital twin of the Go2 from joint motions recorded on a real Go2 Air. The turns and walks are rendered from the twin's own gait (the turn is one full 360° turn; the walks loop).

<table>
<tr><td align="center"><img src="docs/actions/damping.gif" height="120" alt="Damping (soft e-stop)"><br><code>"down"</code> Damping (soft e-stop)</td><td align="center"><img src="docs/actions/stand_up.gif" height="120" alt="Stand up / reset"><br><code>"stand up"</code> Stand up / reset</td><td align="center"><img src="docs/actions/sit_down.gif" height="120" alt="Sit Down"><br><code>"sit"</code> Sit Down</td><td align="center"><img src="docs/actions/stretch.gif" height="120" alt="Stretch"><br><code>"stretch"</code> Stretch</td></tr>
<tr><td align="center"><img src="docs/actions/shake_hands.gif" height="120" alt="Shake Hands"><br><code>"shake hands"</code> Shake Hands</td><td align="center"><img src="docs/actions/greet.gif" height="120" alt="Greet"><br><code>"hello"</code> Greet</td><td align="center"><img src="docs/actions/love.gif" height="120" alt="Love"><br><code>"show me love"</code> Love</td></tr>
<tr><td align="center"><img src="docs/actions/pounce.gif" height="120" alt="Pounce"><br><code>"pounce"</code> / <code>"high five"</code> Pounce<br><sub>may not work over Wi-Fi</sub></td><td align="center"><img src="docs/actions/jump_forward.gif" height="120" alt="Jump Forward"><br><code>"jump forward"</code> Jump Forward</td><td align="center"><img src="docs/actions/dance.gif" height="120" alt="Dance"><br><code>"dance"</code> Dance</td></tr>
<tr><td align="center"><img src="docs/actions/turn_left.gif" height="120" alt="Turn left in place"><br><code>"turn left"</code> Turn left (360°)</td><td align="center"><img src="docs/actions/turn_right.gif" height="120" alt="Turn right in place"><br><code>"turn right"</code> Turn right (360°)</td><td align="center"><img src="docs/actions/walk_forward.gif" height="120" alt="Walk forward"><br><code>"move forward"</code> Walk forward</td><td align="center"><img src="docs/actions/walk_backward.gif" height="120" alt="Walk backward"><br><code>"move backward"</code> Walk backward</td></tr>
<tr><td align="center"><img src="docs/actions/head_light_off.png" height="120" alt="Head light off"><br><code>"light off"</code> Head light off</td><td align="center"><img src="docs/actions/head_light_on.png" height="120" alt="Head light on"><br><code>"light on"</code> Head light on</td></tr>
</table>

## Safety modes

| Mode | What can be sent |
|---|---|
| `stationary` (default) | Moves in place: sit, stretch, shake hands, greet, love, plus everything in `freeze` |
| `move` | Dancing, pounce, jump forward, the turns and walking, plus everything in `stationary`. Sent straight away: choosing move mode (`m`, then `y`) is the safety step (`CONFIRM_MOVE = True` adds a `y` per command) |
| `risky` | Everything, including flips, handstand and two-leg moves. **Locked** unless `ALLOW_RISKY = True`; can only be the start mode, approved by typing `FLIP`; `m` never switches into it. No voice phrases are mapped to risky actions. Padded clear area only. |
| `freeze` | No body motion: head light |

The `ACTIONS` table lists every action we know of (the same table as the keyboard menu). **Rows that are commented out have not yet been tested on our Go2 Air** (firmware V1.1.11); the script header lists them. The turns and voice walking are mapped but not yet tried on the dog. **Pounce** has so far worked only from the physical remote (R1+X); over Wi-Fi it may do nothing. Sport API actions use the number for the dog's motion mode (`normal` or `mcf`), read once at start with the read-only `motion_switcher` CheckMode request.

**Voice is not an emergency stop.** Keep the physical remote in hand (L2+B) and use key `0`. "stop" cannot interrupt a button action such as Dance.

## Keys (status window focused)

| Key | Function |
|---|---|
| `0` | Soft emergency stop (L2+B), every mode |
| `1` | Reset / Stand up from a fall (L2+X), every mode |
| `2` | Sit Down (stationary and move) |
| `m`, then `y` | Pick the next mode, then approve it |
| `y` | Approve a mode change (and a risky command) |
| `l` | Listening language: all → each language → all |
| `q` / Esc | Quit |

## Test in the digital twin (MuJoCo)

```bash
python run_with_twin.py      # macOS and Windows: starts the twin if none is running, then this script
```
Use your venv's Python, e.g. `~/.venvs/go2/bin/python run_with_twin.py` (macOS) or `..\.venv\Scripts\python run_with_twin.py` (Windows).

The script is unchanged; the twin replaces the robot connection, and your laptop microphone still does the listening.

## Setup

```bash
brew install portaudio        # macOS only; needed by sounddevice and unitree_webrtc_connect
pip install -r requirements.txt
python3 go2_voice.py
```

Put the robot and the laptop on the same Wi-Fi network and **close the Unitree app**. The robot is found automatically. If that fails, set `ROBOT_IP` or `SERIAL_NUMBER`. The Vosk model of each selected language is downloaded once to `~/.cache/vosk`. On macOS, allow microphone access for your terminal (System Settings > Privacy & Security > Microphone).

To test recognition without the robot, set `ROBOT_CONNECT = False`. Every result is printed with its confidence (`PRINT_HEARD`), which helps you tune `MIN_CONF`.

## Configuration

Everything is set in the **MASTER VALUES** block at the top of `go2_voice.py`: connection, microphone source, `LANGUAGES` and `MODELS`, confidence thresholds and arbitration, language switching (`LANG_*`), walking speeds (`WALK_*`), status window (`SHOW_COMMANDS`, fonts), dry run, default mode, cooldown, and the `COMMANDS` mapping. The `ACTIONS` reference table sits directly below it. Everything heard and sent is logged to `logs/` (git-ignored).

## Author

Emma L. D. Lieker, 2026-12-18, version 1.7.7

## Acknowledgements

Thanks to ARAYA Inc., Tokyo, Japan, for letting me use their Unitree Go2 Air to develop and test these scripts.

## License and citation

[MIT](LICENSE). If you use this in your work, please cite it using [CITATION.cff](CITATION.cff).

## ⚠️ Disclaimer

Use at your own risk. Speech recognition can misfire. Always keep a clear area around the robot and keep the physical remote in hand as an independent stop (L2+B). This project is not affiliated with Unitree Robotics.
