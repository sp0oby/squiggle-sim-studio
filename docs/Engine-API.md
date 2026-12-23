# Engine API (for the Director)

An episode is two files in `episodes/<id>/`:
- `script.json`: the lines (the Writer), facts (the Fact Checker), header, music, extra sound effects.
- `scenes.py`: one Python function per line key that draws that part of the video (the Director).

Copy the structure of `episodes/ep001-ants-declared-war/scenes.py`. Start every scenes.py with:
```python
from engine.kit import *
```
End it with `SCENES = {"hook": hook, ...}` covering every line key in script.json.

## Commands (run from the project folder)
```
.venv\Scripts\python.exe -m engine.audio voice episodes/<id>              voice + word timings (run first, and after any line change)
.venv\Scripts\python.exe -m engine.video episodes/<id> --sheet 3,10,20     quick stills at those seconds -> renders/sheet.png (LOOK at it)
.venv\Scripts\python.exe -m engine.video episodes/<id>                     full picture -> renders/silent.mp4 + renders/events.json
.venv\Scripts\python.exe -m engine.audio mix episodes/<id>                 music + effects + voice -> renders/final.mp4
.venv\Scripts\python.exe tools/qa_check.py episodes/<id>                    automated checks + frames for review -> qa/
```

## script.json
```json
{"id": "ep002-...", "question": "What if ...?", "header": "what if ...?   (lowercase, under 30 characters)",
 "look": "deranged", "voice": "bm_lewis", "speed": 0.9, "music": "eerie | epic | tension | none",
 "lines": [{"key": "hook", "text": "caption text", "say": "optional respelling for the voice"}],
 "sfx": [{"sfx": "skitter", "line": "kevin", "at": 0.3, "dur": 6}, {"sfx": "whistle", "line": "kevin", "cue": "did"}],
 "facts": [{"claim": "...", "status": "verified", "source": "https://..."}]}
```
"look": "deranged" (today's format) gives the old sickly paper, crawling grain and dark vignette (the engine draws
them; scenes just draw on the paper). "music": "eerie" is a low hum with a slightly broken music box.
Line keys are short lowercase names (hook, count, kitchen...). The header is hidden on the first line (the hook shows the question big).

## Voice pacing
Each sentence and clause is spoken as one piece and any stray stop inside it is closed up (the voice model sometimes
pauses mid-phrase, like "driver ants ... can hold"). Pauses come only from punctuation: about 0.3 s at a comma or
dash, 0.45 s at a period or between lines. A line can add a beat after itself with "pause": 0.6 (seconds). Word
timings come from Whisper listening to the finished voice, so c.cue("word") lands when the word is spoken.

## Shorts: tiktok_only lines and the YouTube cut
A line with "tiktok_only": true is in the full video (TikTok) but not in the YouTube cut. After the mix:
    .venv\Scripts\python.exe tools/make_cut.py EP     -> EP/yt/ (spliced voice, same scenes, rendered, mixed, QA-checked)
Because lines get dropped, a scene must never cue a word from another line (c.cue(..., key=...)) or depend on
another scene's state.

## Long videos ("format": "long" in script.json)
Same stage, same scene functions. The engine puts the stage on the left of a 1920 x 1080 frame and draws a side
panel itself: the title (header), a chapter card, a board and the captions. Line fields:
    "chapter": "step 3: one week later"   shown from this line on, and becomes a YouTube chapter
    "board": ["item", ...]                3 to 10 short items (steps, ranking, rounds), usually set on line 1
    "board_at": 2                          which item is current (earlier ones get a check mark)
Several keys may share one scene builder in SCENES. Stills are quick (only each still's scene is played):
    .venv\Scripts\python.exe -m engine.video EP --sheet 20,95,180,300,420
The Studio does the full render itself:  -m engine.video EP --workers N  (parallel, split at scene boundaries).

## The scene function
```python
def kitchen(c):
    c.t        # seconds since this scene started
    c.T        # this scene's length in seconds
    c.cue("falls")   # seconds into this scene when that word is spoken (first word starting with it)
    c.at(when, dur=0.3)   # 0..1 progress of something starting at `when`
    c.d, c.img # PIL ImageDraw / Image of the STAGE (1080 x 1040). Origin top-left.
    c.state    # dict that persists across frames of this scene: build swarms/marchers once with setdefault
    c.once("name", "thud")   # play a sound effect the first frame this runs (returns True that frame)
    c.flash("name", (255,255,255))   # a quick screen flash
    c.camera(zoom=1.4, focus=(540, 500))   # this frame's camera (default: slow push-in to 1.05)
```
Frames are drawn in order, 30 per second, so state carries over naturally.

## Drawing kit (all wobbly, all hand-drawn)
| Call | What |
|---|---|
| `wline(d, [(x,y),...], w=9, col=INK, key="id", closed=False)` | hand-drawn line or outline |
| `wblob(d, cx, cy, rx, ry, fill=None, w=8, key="id")` | wobbly ellipse (paint fill slightly offset) |
| `wrect(d, x0, y0, x1, y1, fill=None, w=8, key="id")` | wobbly box |
| `wpoly(d, pts, fill=None, key="id")` | wobbly filled polygon |
| `text(d, x, y, "words", size, col=INK, face=HAND or BRUSH)` | handwriting, centred |
| `fit("words", max_w, size)` | largest size that fits a width |
| `arrow(d, x0, y0, x1, y1, col=RED)` · `bubble(d, x, y, "text", size)` | arrows, speech bubbles |
| `starburst(d, cx, cy, r, k)` · `speedlines(d, cx, cy, r0, r1, n)` · `sparkle(d, x, y, r)` · `rays(d, cx, cy, t)` | drama |
| `flag(d, x, y, t, key, h)` · `crown(d, cx, cy, k)` · `dust(d, cx, cy, g)` | props |
Always give each shape a unique `key` (keeps its wobble stable between redraws).
Colours: `INK RED YEL GOLD BLUE SKY GREEN BROWN TAN SKIN PINK ORANGE PURPLE GREY LIGHT WHITE SICK PAPER_DERANGED`.
Easing: `ease(x)`, `back(x)` (pop with overshoot), `ease_in_out(x)`, `clamp`, `lerp`. `np` and `math` are imported.

## Components with built-in sound
| Call | What | Sound |
|---|---|---|
| `pop(c, "text", x, y, size, at=0, col=INK, face=HAND, sfx="pop")` | text pops in at local time `at` | pop |
| `stamp(c, "TEXT", x, y, size=90, at=0, ang=-7)` | red circled marker word slammed on | thud + shake |
| `boom(c, x, y, r=200, at=0)` | explosion | boom + flash + shake |
| `counter(c, x, y, value, at=0, dur=2.6, size=120)` | number rolls up to value | ticking |
| `bars(c, [(label, value, colour)], base=880, top=300, at=0)` | bar chart to scale, returns grow 0..1 | whoosh |
| `checklist(c, [(label, at)], x, y, gap, mark="x" or "tick")` | rows with X or tick | bonk / ding |

## Critters, crowds and Kevin
```python
ANT = ant_sprites(30)                       # ready-made ant sprite set (size in px)
def chicken(d, cx, cy, L, var):             # make ANY critter: draw it FACING RIGHT, about L px long
    wblob(d, cx, cy, L*0.35, L*0.28, fill=WHITE, key=f"ch{var}")   # body
    ...
CHICKEN = make_sprite(chicken, 40)          # build once at the top of scenes.py
put(c.img, CHICKEN, x, y, vx, vy)           # one critter facing its direction of travel

Wander(n, sprites, box=(x0,y0,x1,y1), seed=1).draw(c.img)          # milling crowd
March(n, sprites, x, y, gap=46, speed=6, direction=-1).draw(c.img, c.t, extra=fn)   # a column walking
Swarm(sprites, targets, start=0.3, end=4, seed=3).draw(c.img, c.t)  # pour in from the edges onto targets
   .arrived_frac(), .arrived_count()     # for counters ("ants on kevin: 1,771,000")

k = StickPerson(x, y, scale=1.0, name="kevin")   # (x, y) = centre of his head; he is ~550 px tall at scale 1
k.draw(c.d, mood="stare|grin|calm|happy|worried|panic|dead|smug", arms="down|up|wave|point", t=c.t)
#   stare: huge round eyes, pin-prick pupils, tiny mouth (the default for the deranged look). grin: far too wide a smile.
k.targets(n, seed)    # points on his body for a Swarm
k.name_tag(c.d)       # red "kevin" label with an arrow
```
Several Kevins (or other stick people) are fine: give each a different `name`.

## Layout rules
- Stage is 1080 wide x 1040 tall. Keep important things between x 60..1020 and y 30..1010.
- Big title words: 100 to 200 px. Body text: 60 to 90 px. Nothing smaller than 40 px.
- One focal point per moment. Don't stack two pops at the same time.
- Time things to the voice with `c.cue("word")`: the picture should land on the word.
- Avoid huge solid black areas (the swarm is the exception).

## Checking your work
1. `--sheet` at 3 to 8 moments, then Read the PNG and look: overlaps, text cut off, empty scenes, unreadable bits.
2. Fix, repeat. Then the full render, the mix and qa_check.
3. Python errors print a traceback: fix scenes.py and rerun. Never edit the engine to make an episode work;
   if the engine is missing something, draw it in scenes.py.
