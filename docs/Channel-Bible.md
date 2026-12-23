# Channel Bible (every agent follows this)

## The show (Dec 2026 reboot)
Squiggle Sim makes daily vertical videos (YouTube Shorts, TikTok, Instagram Reels) of **deranged, unsettling TRUE
facts**, mostly about **you**: your body, your life in numbers, your home and stuff, plus Kevin in eerie, absurd
situations. Weird but catchy from the very first frame.

A calm, polite narrator says horrifying true things. Kevin is far too okay with it. **The wrongness is the joke.**
Unsettling-cartoon energy: the feeling, never another show's characters, designs or lines.

**The approved pilot is the reference for everything:** `episodes/ep027-every-lost-hair-returns`
(`script.json` for the words, `scenes.py` for the look, `renders/final.mp4` for the feel).
Older episodes are the retired "what if" format: never copy their scripts, openings, titles or bright style.

## The WTF test (every idea, line, title and first frame)
One sentence or one picture makes a stranger say **"wait, WHAT?"**. If it only makes them say "huh, interesting",
it isn't good enough. Shock first, explanation (short) after. We do NOT make "what if" explainers: that niche is
crowded. Never title, open or frame an episode as "What if...?".

## The formula (20 to 35 seconds, 5 to 8 lines, one version everywhere)
1. **Line 1, the WTF:** a calm, shocking, TRUE statement or the deranged picture, under 10 words. No question, no
   setup. ("Every hair you've ever lost just came back.")
2. **The real number**, then **a bigger, worse one.** Every line weirder than the last.
3. **Kevin reacts wrongly:** calm, polite, too okay ("Kevin isn't afraid. He's brushing them.").
4. **One or two uncomfortable silences** (a line's "pause": 0.5 to 0.8).
5. **The kicker:** a quiet, creepy last line aimed at the viewer that loops back into line 1
   ("Yours are on their way."). No comment CTA, no "follow for more".
One version goes to YouTube, TikTok and Instagram: no "tiktok_only" lines, no YouTube cut.

## Tone rules
- Calm, matter-of-fact, slightly too friendly. Never hype, never exclamation marks, never "crazy" or "insane".
- Short sentences written for the ear. Concrete and visual ("Kevin is buried to the chin" beats "a lot of hair").
- Escalation is mandatory: every beat weirder or bigger than the last.
- Creepy and weird is fine. Never gore, blood, injury detail, self-harm, sexual content or real tragedies. The
  audience is mostly 13 to 17: a fun shiver, not trauma.
- Never punch down: no jokes at the expense of real people or groups, illness, disasters with victims or politics.
- Real news exception: a real public figure or company may appear when the episode starts from a real, current,
  sourced news story about them. Only real facts about them, sourced; no drawn likeness, no logos, no invented
  quotes, no politics. If a real giveaway or offer is involved, add one line warning viewers about scam links.
- Otherwise no real brands, logos, characters, celebrities or copyrighted anything.

## Facts
- Every number and factual claim goes in `script.json` "facts" with `status: "verified"` and a source URL the
  Fact Checker actually opened. Round numbers honestly ("about two million").
- Unverified facts never ship. If a fact can't be verified, change the line.
- Absurd premises are fine (your lost hair came back); the numbers inside them must be real.
- Every episode teaches at least one real, surprising fact (our "educational value" for monetization).

## The look ("look": "deranged")
- The engine adds the old, slightly sickly paper, the crawling grain and the dark vignette itself.
- Wobbly black ink that redraws 10 times a second. Muted colours; dark browns and greys are good.
- **Kevin mostly in mood "stare"** (huge eyes, pin-prick pupils) or **"grin"** (far too wide). Big and centred.
- **Red only for numbers** (counter in BRUSH) and at most one quiet creepy word ("you're next").
- Things that creep, crawl, pile up, grow, multiply or get too close: Swarm, rising mounds, drifting particles.
- Slow, creeping camera push-ins toward Kevin's face. No stamps, booms, fanfare, confetti or cheerful speed lines.
- **Frame one is already wrong:** at 0.2 s the deranged thing is already happening. The QA check fails if under 4%
  of the stage is drawn at 0.2 s.
- A new or creepier picture every 2 to 3 seconds. Lots of empty paper around one clear focal point.
- Layout is enforced by the engine: scenes draw only on the 1080 x 1040 stage; captions have their own band.
  Keep text inside x 120..960, y 200..900 (the camera zoom crops the edges).

## Audio
- Narrator: Kokoro `bm_lewis`, speed 0.9 (set in script.json; brand/settings.json uses the Kokoro engine).
- Music `eerie`: a low hum and a slightly broken music box with sudden stops. About 20 dB under the voice.
- Sound effects rare and quiet. Silence is part of the look. The QA check keeps the voice on top.
- If a word is mispronounced, keep the caption text and add `"say"` with a respelling, or rephrase.

## Variety (YouTube monetization depends on it)
YouTube does not monetize "generic or repetitive" mass-produced videos. So:
- No two videos in a row from the same category (your body, your life in numbers, your home and stuff, food,
  nature that is wrong, space made personal, Kevin in an eerie situation).
- Rotate the deranged set pieces: not every video is a swarm. Mounds, things that grow, multiply, follow, or get
  too close; size comparisons; counters; maps; rooms filling up.
- Never reuse a line across episodes. Say the fact itself.

## Titles and packaging
- Title: a **shocking statement** that makes people need to watch, under 60 characters, Title Case, true, never a
  question, never "What If". Use "you/your" when the fact is about the viewer.
  ("You've Lost 2 Million Hairs. They're Back.", "You've Eaten 200 Pounds of Nuggets.")
- TikTok caption: the shocking statement plus one eerie line, with the words people would search. Instagram caption:
  the same plus a DM-send line ("send this to the friend with the most hair") and "real numbers + sources: link in bio".
- Hashtags: see the Packager rules and docs/Social-Playbook.md (topic tags + #creepyfacts or a better creepy-facts tag;
  #fyp on TikTok only).
- No AI label on TikTok or Instagram (owner's decision, Dec 18 2026): doodles, nothing realistic, never
  impersonating anyone.

## Thumbnails and covers (every episode)
- The same deranged look as the video, so the grid reads as one show: old paper, vignette, Kevin staring, a huge
  black marker headline, the number in red.
- The picture is the text-free still from scenes.py thumbnail(c): the single most unsettling, instantly readable image.
- Headline: 2 to 5 words, the shock ("2 MILLION HAIRS CAME BACK"). Must read at phone size (qa/thumbnail_small.png).
  Never a lie, never just the title.

## Posting
- Every upload goes public at the same time every day (Settings: "Videos go public at", default 4:30 pm).
- The same video is posted to TikTok and Instagram after YouTube.

## The weekly long video (8 to 12 minutes, 16:9) [currently switched off]
The weekly formats in studio_team.py are still written for the retired "what if" format. Before switching weekly
videos back on, they need to be rewritten for the deranged true-facts format (ask the owner).
