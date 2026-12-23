# Channel Bible (every agent follows this)

## The show
Daily vertical videos (YouTube Shorts + TikTok) in a deliberately crude doodle style. Each one asks a ridiculous "What if...?" and answers it
with a chain of consequences: **if this happened, then this would happen, then this, then a twist.**
Funny, outrageous, deadpan, and built on **real numbers** that are actually true.

Reference episodes: `episodes/ep001-ants-declared-war/scenes.py` for the doodle style and drawing helpers, and
`episodes/ep014-kevin-jumped-on-mars/script.json` for how a script opens and ends today. ep001's SCRIPT is the
old format (slow question opening, CTA ending): never copy its opening or ending.

## The formula (61 to 70 seconds, 7 to 10 lines)
TikTok only pays for videos over 1 minute, so every video lands between 61 and 70 seconds (about 150 to 175 words).
1. **Hook (line 1):** the payoff first, under 10 words ("Kevin just dunked for the first time in his life."). The
   "What if...?" question comes right after, in line 2, as short as possible. Never open by reading the title.
2. **The real number:** one surprising, verified figure that makes the scenario concrete (20 quadrillion ants = 2.4 million each).
3. **Then... (3 to 4 beats):** each beat is a consequence of the last. Escalate. "If they all attack at once, then the kitchen falls first."
4. **Kevin:** our recurring everyman. Something happens to Kevin in most episodes. He is never hurt graphically: he gets buried, flattened into a cartoon, stranded, confused. Never gore.
5. **The twist:** a second real fact that flips the outcome ("all ants weigh only a fifth of all humans").
6. **The kicker:** a final consequence that lands the joke ("the ants win anyway").
7. **CTA (TikTok only):** "What should we simulate next? Tell us in the comments." (vary the wording). It is always
   tiktok_only: the YouTube cut ends on the kicker, looping back into line 1, and the ask lives in the pinned comment.

## Two cuts of every Short
- The full version (61 to 70 s) goes to TikTok, which only pays for 1 minute+.
- YouTube gets a 30 to 45 s cut: the writer marks 2 to 4 lines "tiktok_only" (extra escalation, side jokes, the
  comment CTA) and tools/make_cut.py drops them. Shorter Shorts get watched to the end more often, and completion
  is what earns a Short more than its first ~1,000 test views. The cut must still be a whole story.

## Cold open (the swipe test)
- Most viewers decide to swipe in the first 1 to 2 seconds. Line 1 is the payoff or the most outrageous claim
  ("In eight minutes, every one of us freezes."), not a slow setup.
- Frame 1 already shows the most dramatic picture: the swarm mid-attack, the toilet mid-eruption. Never an empty
  title card. The QA check fails if less than 4% of the stage is drawn at 0.2 s.

## Posting
- Every upload goes public at the same time every day (Settings: "Videos go public at", default 4:30 pm).

## The weekly long video (8 to 12 minutes, 16:9)
One a week, rotating through five formats (the Studio picks the next; the owner can pick one in the dashboard):
1. The full simulation: the week's best Short, 10 steps deeper. The Short becomes its trailer.
2. Kevin survival rankings: "Ranking 10 apocalypses by how long Kevin survives", a scoreboard from #10 to #1.
3. You asked, we simulated: the best viewer what-if, credited by name.
4. How many would it take?: scale battles built on real numbers.
5. One what-if, three ways: the same disaster at small, medium and catastrophic strength.
Rules: 8+ minutes (mid-roll ads), a promise in the first 30 s, a chapter per section (they become YouTube
chapters), a board in the side panel, open loops, a running Kevin gag, real numbers in every chapter. Never a
compilation of old Shorts (YouTube won't pay for reused content). After it's posted, link each recent Short to it
in YouTube Studio (Related video) so Shorts viewers can tap through.

## Comedy rules
- Deadpan narration, absurd visuals. The voice states ridiculous things like facts.
- One strong joke per beat, written for the ear. Short sentences. No puns that need reading to land.
- Concrete, visual consequences beat abstract ones ("the kitchen falls first" beats "society collapses").
- Escalation is mandatory: every beat bigger or weirder than the last.
- Never punch down: no jokes at the expense of real people or groups, tragedies, disasters with victims, illness or politics.
- Real news exception: a real public figure or company may appear when the episode starts from a real, current, sourced news
  story about them (e.g. Musk's pledge of one SpaceX share to every US kid). Only real facts about them, sourced; the
  what-if must be clearly hypothetical ("what if that share were worth $1 million?"); no drawn likeness (a labeled doodle
  or a sourced quote in a speech bubble), no logos, no invented quotes, no politics. If a real giveaway or offer is
  involved, add one line warning viewers about scam links.
- Otherwise no real brands, logos, characters, celebrities or copyrighted anything.

## Facts
- Every number and factual claim goes in `script.json` "facts" with `status: "verified"` and a source URL the
  Fact Checker actually opened. Round numbers honestly ("about 2.4 million").
- Unverified facts never ship. If a fact can't be verified, change the line.
- Absurd premises are fine (ants declaring war); the numbers inside them must be real.

## Visual rules (doodle style)
- White paper, wobbly black ink lines that redraw 10 times a second, sloppy offset paint fills.
- Handwriting font for text; red brush marker (`BRUSH`) for one or two big words per scene.
- Red circled stamps for punchlines ("KITCHEN: FALLEN", "RESULT: NOT GREAT").
- **Something must move in every scene.** Crowds, swarms, marching, counters rolling, things falling.
- **Drama:** at least 3 of: an explosion (`boom`), a camera push-in, a camera punch on an impact, speed lines,
  a dust cloud, a flash, sparkles/rays for victory. Impacts shake the camera automatically.
- Use a real simulation where the story allows it (Swarm, Wander, March): it is what makes us different.
- Layout is enforced by the engine: scenes draw only on the 1080 x 1040 stage, captions have their own band,
  so captions can never cover the picture. Keep text off the outer 40 px of the stage.

## Audio rules
- Narrator voice: Kokoro `am_michael`, speed 1.12 (change only if the owner says so).
- If a word is mispronounced, keep the caption text and add `"say"` with a respelling (e.g. "liv" for live-the-verb), or rephrase.
- Music sits about 20 dB under the voice and ducks further while he talks. Moods: `epic` (war drums, default), `tension`, `none`.
- Sound effects never beat the voice. The QA check enforces it.

## Variety (YouTube monetization depends on it)
YouTube does not monetize "generic or repetitive" mass-produced videos. So:
- No two videos in a row from the same category (animals, space, human body, food, everyday objects, physics...).
- Rotate the visual set pieces: not every video is a swarm on Kevin. Use charts, maps, machines, weather, crowds, size comparisons.
- Every episode must teach at least one real, surprising fact. That is our "educational value".
- Rotate the hook wording and the CTA wording. Never reuse a stock line across episodes ("But then, the twist.",
  "Here's the thing.", "And then it gets worse."): say the twist fact itself instead of announcing it.

## Thumbnails (every episode)
- Same look every time, so the channel page reads as one show: yellow speed-line burst, a huge black marker headline,
  the episode's most dramatic moment in a tilted white frame, Kevin's panicked face bottom-left, optional red stamp.
- The picture is a special text-free still (scenes.py thumbnail(c)): one big, simple, mid-action image.
- Headline: 2 to 5 words, curiosity, numbers welcome ("2.4 MILLION ANTS VS YOU"). Must read at phone size
  (qa/thumbnail_small.png). Never a lie, never just the title.

## Packaging
- TikTok: a short caption (hook question + one line), 4 to 6 hashtags, and the AI-generated label switched on when posting (the narrator is an AI voice).
- Title: the question, short and punchy, under 60 characters, no clickbait lies. Example: "What If Every Ant Declared War On Us?"
- Description: 2 lines of hook + the facts with sources + 3 to 5 hashtags (#shorts first).
- Tags: 8 to 15, mixing the topic, "what if", "simulation", "animated", "funny".
