# What If Studio: Start Here

A faceless YouTube Shorts channel that makes itself: **one doodle "What if...?" video a day**, funny and outrageous,
built on real numbers. An AI crew picks the idea, writes it, fact-checks it, animates it, reviews it, packages it,
and (only if you switch Autopilot on) uploads it. The animation, voice, music and sound effects are all made
locally for free. The only cost is the Claude API, capped per day.

## First time (about 15 minutes)
1. **Double-click `What If Studio.bat`.** The first time it sets up Python and downloads the free voice model
   (about 350 MB). Then the dashboard opens at http://127.0.0.1:8790.
2. Copy `.env.example` to `.env` and paste your Anthropic key (the same one Level 1 Human uses). Restart the bat.
3. Press **demo (free)** to see the crew in action without spending anything.
4. Press **make today's video now** for a real one (about 10 to 30 minutes, up to $6 of AI). Watch it in
   **latest video**, open **details** to see the script, facts, checks and the Critic's review.
5. Connect YouTube: `docs/YouTube-Connect.md` (reuse your Level 1 Human Google project, pick the new channel).
6. **Settings → Daily schedule → install.** From now on Windows makes a video every day at your time, even
   with the dashboard closed (it wakes the computer from sleep; it must be on, not shut down).
7. When you trust the videos, flip **Autopilot** on.

## How a day works
| Step | Who | What |
|---|---|---|
| 1 | Scout | Picks today's idea from the idea bank (different category than yesterday) |
| 2 | Writer | Script: hook, real number, if-then chain, Kevin, twist, kicker, CTA |
| 3 | Fact Checker | Opens a source for every number. Wrong numbers get fixed or the idea is dropped |
| 4 | Director | Writes the animation (`scenes.py`), makes the voice, checks stills, renders, mixes |
| 5 | Critic | Automated checks (sound levels, length, loudness, transcript vs script, blank frames) + looks at every scene. PASS or FIX, up to 2 fix rounds |
| 6 | Packager | Title, description with sources, tags, hashtags |
| 7 | Studio | Autopilot on + PASS → uploads, scheduled to go public a few hours later (you can stop it) |
Mondays the Analyst also reads view counts and updates `docs/What-Works.md`, which the whole crew follows.

## Your controls (top of the dashboard)
- **Autopilot**: off = videos wait for you to press Publish. On = they upload themselves after passing review.
- **Settings**: daily time, pause, how long before going public, the daily AI cap (hard stop), channel name.
- **Fix it** (under the latest video): type what should change ("the hook is slow", "Kevin should win") and the crew fixes that episode.
- **Idea bank**: add your own "What if" ideas; they go to the top. **refill ideas** asks the Scout for 10 more.

## Costs
Animation, voice, music, effects, rendering: free (all on your computer). Claude API: about $2 to $6 per video,
never more than the daily cap you set. YouTube API: free.

## Where things live
- `episodes/<id>/`: script.json, scenes.py, fact_check.md, review.md, package.json, renders/final.mp4, qa/ (frames + checks)
- `docs/`: Channel-Bible.md (the rules), Engine-API.md (how animation works), Idea-Bank.md, What-Works.md, YouTube-Connect.md
- `engine/`: the doodle animation and audio engine. `tools/`: checks and YouTube upload.
- `runs/<id>/run_log.jsonl`: everything the crew said and did, run by run.
- `brand/settings.json`: your switches. `secrets/`: YouTube sign-in (never share).
