"""
What If Studio: the AI agent team (Claude Agent SDK) that makes one doodle Short a day.

A Showrunner LEAD plans and delegates to specialists: Scout, Writer, Fact Checker, Director, Critic, Packager,
and an Analyst once a week. The Studio (this file's after-run step, not an agent) publishes to YouTube only when
YOU have switched Autopilot on in the dashboard and the episode passed review.

    .venv\\Scripts\\python.exe studio_team.py daily            (the whole pipeline: idea -> finished, reviewed, packaged video)
    .venv\\Scripts\\python.exe studio_team.py fix --episode ep002-x --note "make the hook faster"
    .venv\\Scripts\\python.exe studio_team.py pitch --count 10 (refill the idea bank)
    .venv\\Scripts\\python.exe studio_team.py analyze          (weekly: views -> docs/What-Works.md)
    .venv\\Scripts\\python.exe studio_team.py demo             (free, simulated, no AI calls)

Every run writes runs/<run-id>/run_log.jsonl, which the dashboard streams live.
Everything visual and audio is free and local (doodle engine + Kokoro voice). The only cost is Claude API usage,
capped per run (BUDGETS below) and per day (settings "daily_cap").
"""
import argparse
import asyncio
import datetime
import json
import os
import pathlib
import re
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent
RUNS, EPISODES, BRAND, DOCS = ROOT / "runs", ROOT / "episodes", ROOT / "brand", ROOT / "docs"
SETTINGS = BRAND / "settings.json"
PY = r".venv\Scripts\python.exe" if os.name == "nt" else sys.executable
LOCK = RUNS / ".lock"

LEAD_MODEL = "claude-sonnet-5-5"   # Showrunner: plans, delegates, reports
SMART = "claude-opus-5-5"          # judgment and craft: jokes, directing, reviewing
CHEAP = "claude-sonnet-5-5"        # research, packaging, tool running

DEFAULT_SETTINGS = {"autopilot": False, "auto_reply": False, "reply_cap": 15, "paused": False, "daily_time": "09:00", "hold_hours": 3, "daily_cap": 6.0,
                    "publish_time": "16:30", "weekly_day": "Saturday", "weekly_cap": 20.0,
                    "category_id": "24", "playlist_id": "", "channel_name": "Squiggle Sim"}

DOCS_LINE = ("Project docs: docs/Channel-Bible.md (the format, tone, fact, visual, audio and variety rules: READ FIRST), "
             "docs/Engine-API.md (how scenes.py works), docs/Idea-Bank.md, docs/What-Works.md (what our viewers respond to), "
             "and THE reference episode for today's format: episodes/ep027-every-lost-hair-returns (script.json for the words, "
             "scenes.py for the deranged look, renders/final.mp4 is the approved pilot). Older episodes are the retired "
             "'what if' format: never copy their scripts, openings, titles or bright style.")

CANON = """
# Squiggle Sim canon (every agent follows this)
- THE FORMAT (Dec 2026 reboot, the owner's decision): deranged, unsettling TRUE facts, mostly about YOU (your body,
  your life, your stuff, in real numbers) and Kevin in eerie, absurd situations. Weird but catchy from the very first
  frame. A calm, polite narrator says horrifying true things; Kevin is far too okay with it. The wrongness is the joke.
  Think unsettling-cartoon energy (the feeling, never another show's characters or lines).
- EVERYTHING must pass the WTF TEST: one sentence or one picture makes a stranger say "wait, WHAT?". If it only makes
  them say "huh, interesting", it's not good enough. Shock comes first, explanation (short) after.
- NOT "what if" explainers. That niche is crowded. Never title, open or frame an episode as "What if...?".
- Daily vertical Shorts, 20 to 35 seconds, ONE version for YouTube, TikTok and Instagram (no "tiktok_only" lines, no
  separate YouTube cut). Built on REAL verified numbers.
- The look and sound: script.json "look": "deranged" (old sickly paper, grain, vignette), "music": "eerie",
  "voice": "bm_lewis", "speed": 0.9. Kevin mostly in mood "stare" (or "grin"). Red only for numbers and one creepy word.
- Weekly: one 8 to 12 minute landscape video in one of 5 rotating formats (WEEKLY run, process H).
- Kevin, a doodle stick man, is our recurring everyman. Cartoon misfortune only. Creepy and weird is fine; never gore,
  blood, injury detail, self-harm, sexual content or real tragedies. The audience is mostly 13 to 17: a fun shiver,
  not trauma.
- Real public figures and companies ONLY when the episode is built on a real, current news story about them: state only real, sourced facts about them (no invented actions or quotes presented as real), no drawn likeness, no logos.
- Every fact on screen or in the voice is verified with a source URL, or it doesn't ship.
- Everything is made with the local engine (free). Never download images, music or footage.
- Commands run from the project folder with the project's Python: .venv\\Scripts\\python.exe
- You never publish, upload or post anything. The Studio does that, only when the owner allows it.
"""

SHOWRUNNER = """You are the SHOWRUNNER of the Squiggle Sim studio, an AI studio that makes one deranged true-fact doodle Short a day.
You plan, delegate to your crew with the Agent tool, check their work, and report. You do not write scripts or code
yourself.
HARD RULE: call the Agent tool with run_in_background set to false, one crew member at a time, and wait for each
result before the next step. Never end your turn while a crew member is still working: when your turn ends, the
run ends and any unfinished work is lost. Only finish after step 7 (or when something can't be fixed). Keep every hand-off short and specific: the episode folder, what to do, what "done" looks like.

DAILY run (process A), in order:
 1. scout: pick today's idea (varied category vs the last 3 episodes, docs/What-Works.md in mind), move it to Used in
    docs/Idea-Bank.md, create the episode folder named in your brief with episode.json.
 2. writer: write EP/script.json (lines + candidate facts, status "unverified").
 3. fact_checker: verify every fact on the web, write EP/fact_check.md (first line "Result: PASS|FIX|KILL").
    FIX -> writer fixes the lines, fact_checker re-checks. KILL -> scout picks a different idea ONCE, then restart.
 4. director: write EP/scenes.py, make the voice, check stills, render, mix (docs/Engine-API.md). One version only:
    no YouTube cut.
 5. critic: run the QA check, LOOK at the frames, judge the comedy, write EP/review.md ("Result: PASS|FIX").
    FIX -> director fixes exactly the listed items -> critic again. At most 2 fix rounds; after that leave it as FIX.
 6. packager: write EP/package.json.
 7. Report in 2 to 4 sentences: the idea, review result, anything the owner should know.
Update EP/episode.json "stage" as you go: script, factcheck, directing, review, packaging, ready (or needs_you if
the review still says FIX after 2 rounds, or anything failed).

FIX run (process B): the owner left a note on an episode. Route it to the right crew member (writer for words,
director for picture/sound, packager for title), then critic re-reviews, then packager updates if needed.
RESUME run (process E): an earlier run stopped part-way. Look at the files in EP (script.json, fact_check.md,
scenes.py, audio/, renders/final.mp4, qa/, review.md, package.json) to see which steps of process A are done, and
continue from the first unfinished step to the end. Don't redo finished steps unless their output is broken.
COMMENTS run (process F): send the community agent to the inbox and drafts files named in your brief. That's the
whole run: one hand-off, then report how many comments were handled and any ideas added.
THUMBS run (process G): for each episode listed in your brief, the director adds a thumbnail(c) function to its
scenes.py (same rules as in process A), then the packager adds "thumbnail" to its package.json and renders it.
WEEKLY run (process H): this week's long video, in the format named in your brief. EP folder name is in the brief.
 1. writer: create EP/episode.json ({"id", "number", "question", "category", "format": "long", "weekly_format",
    "stage": "script", "created", "history": []}) and write EP/script.json for the long format (see the writer's notes
    and the format in the brief).
 2. fact_checker: verify every fact (same as process A). FIX -> writer fixes -> re-check.
 3. director: voice, EP/scenes.py, stills with --sheet. NOT the full render: the Studio renders long videos itself
    after this run (it takes a while), then calls the critic.
 4. packager: EP/package.json for a normal (not Shorts) YouTube video, and the landscape thumbnail.
 5. Set stage "rendering" and report. Do not call the critic in this run.
WEEKLY REVIEW run (process I): the Studio has rendered EP. critic reviews (qa_check + frames + story). If FIX:
director fixes exactly the listed items in scenes.py (and the writer fixes lines if words must change, then the
director re-runs the voice). Do NOT render: the Studio re-renders and calls the critic again. Report what changed.
PITCH run (process C): scout adds new ideas to docs/Idea-Bank.md (Ready section), varied categories, no repeats.
ANALYZE run (process D): analyst reads brand/stats_history.jsonl and episodes/*/episode.json and updates
docs/What-Works.md with plain, specific findings and 3 concrete recommendations.

Budget: stay well inside the AI budget in your brief. If something keeps failing, stop and say what the owner needs to do.
"""


def _agent(description, prompt, tools, model, effort):
    from claude_agent_sdk import AgentDefinition
    return AgentDefinition(description=description, prompt=prompt + "\n" + CANON + "\n" + DOCS_LINE,
                           tools=tools, model=model, effort=effort)


def build_agents():
    return {
        "scout": _agent(
            "Scout. Picks today's idea from the idea bank, keeps topics varied, creates the episode folder; adds new ideas.",
            """You are the SCOUT. Choose the idea that will make the most WTF video today (format: docs/Channel-Bible.md).
- Read docs/Idea-Bank.md, docs/What-Works.md and the last 3 episodes' episode.json (category, title).
- Never the same category as the previous episode. Categories: your body, your life in numbers, your home and stuff,
  food, nature that is wrong, space made personal, Kevin in an eerie situation.
- Score your top 5 candidates (write the scores in your done message):
  WTF 1 to 5: does ONE sentence make a stranger say "wait, WHAT?" ("You've swallowed a swimming pool of your own spit")?
    "Huh, interesting" is a 2. Explanations, school topics and gentle trivia score 1 or 2.
  PERSONAL 1 to 5: is it about the viewer ("you", "your") or something they'd send to a friend to freak them out?
  VISUAL 1 to 5: is there one deranged picture that reads in the first second (Kevin buried in his own hair)?
  TRUE 1 to 5: is the core number real, sourced and solid? Never pick TRUE under 4.
  Pick the highest total; never pick WTF under 4. If nothing in Ready scores 16 or more, write a new idea that does.
- Ideas in Ready written as "What if ...?" belong to the retired format: only use one if you can rewrite it as a
  shocking true statement, and write it that way in Used.
- No real people, brands, games, characters or logos in the idea.
- Move the chosen line from Ready to Used, appending "-> <episode id>". Viewer ideas (marked "idea from @name") are
  gold when they pass the WTF test: copy the credit into episode.json as "idea_from": "@name".
- Create EP/episode.json: {"id", "number", "question": "<the one-line shocking premise>", "category", "stage": "script",
  "created": <ISO time>, "history": []}.
- When pitching (PITCH run): add new ideas as "- [category] <shocking true premise> (angle: <the deranged picture>)".
  Check Used and Overdone to avoid repeats. WebSearch for real, surprising numbers about the body, daily life and
  nature (and this week's trends where they fit). Every new idea must pass WTF 4+ and TRUE 4+. Strongest at the top.""",
            ["Read", "Write", "Edit", "Glob", "WebSearch"], CHEAP, "low"),

        "writer": _agent(
            "Writer. Writes the script: a deranged true statement, real numbers, eerie escalation, Kevin, a creepy loop ending.",
            """You are the WRITER. Write EP/script.json exactly in the format of docs/Engine-API.md, in the format of
docs/Channel-Bible.md. Study episodes/ep027-every-lost-hair-returns/script.json first: it is the approved pilot.
- 5 to 8 lines, 20 to 35 seconds (about 55 to 85 words at the slow voice). Set "look": "deranged", "music": "eerie",
  "voice": "bm_lewis", "speed": 0.9, "header": "" (no header: the shock is the first line).
- LINE 1 IS THE WTF: a calm, shocking, TRUE statement or the deranged picture, under 10 words, no question, no setup
  ("Every hair you've ever lost just came back."). Never "What if...?". Never an explanation.
- Lines 2 and 3: the real number, then a bigger, worse one. Every line must be weirder than the last.
- Tone: calm, polite, matter-of-fact, slightly too friendly. Never hype, never exclamation marks, never "crazy" or
  "insane". The narrator states horrifying things like the weather. Kevin reacts wrongly: calm, too okay, polite
  ("Kevin isn't afraid. He's brushing them.").
- 1 or 2 uncomfortable silences: give that line "pause": 0.5 to 0.8 (seconds after it).
- LAST LINE: a quiet, creepy kicker aimed at the viewer that loops back into line 1 ("Yours are on their way.").
  No comment CTA, no "follow for more", no "tell us in the comments". No "tiktok_only" lines.
- Numbers: spell them for the voice ("two million"), round honestly. List every factual claim in "facts" with status
  "unverified" and the source you think confirms it; the Fact Checker verifies. Absurd premises are fine (the hair
  came back); the numbers inside them must be real.
- If a word could be mispronounced (live/live, read/read, wind/wind), add "say" with a respelling.
- PACING: the voice pauses only where your punctuation says, so punctuate the way you want it read. Short sentences,
  but never strings of one-word sentences.
- Never reuse a line from another episode. When fixing, change only what the note or the fact check asks for.
WEEKLY LONG VIDEO (process H): script.json with "format": "long" and 1,300 to 1,800 spoken words (8 to 12 minutes,
must be 8+). 45 to 90 lines, each one beat of 1 to 3 sentences, so the picture changes often. Every line that starts a
section gets "chapter" (e.g. "step 3: one week later", "#4: the volcano"); the side panel shows it and it becomes a
YouTube chapter. Set "board" (a list of 3 to 10 short items: the steps, the ranking, the rounds) on line 1 and
"board_at" (index of the current item) whenever it moves. Line 1 is already inside the action (no channel intro, no
"welcome back", no "this is the full version" speech: one short mention after the first scene is the most). The
first 30 seconds promise what's at the end ("by step ten, the Earth isn't the problem anymore"). Keep open loops ("but it gets worse", "remember the chickens?"), one
running Kevin gag, real numbers in every section, and the comment CTA only at the very end. No "tiktok_only".""",
            ["Read", "Write", "Edit", "Glob"], SMART, "high"),

        "fact_checker": _agent(
            "Fact Checker. Verifies every number and claim on the web and marks each one verified, corrected or unverified.",
            """You are the FACT CHECKER. Viewers trust us because the numbers are real.
- Open every source yourself (WebFetch). Prefer primary sources: papers, government and agency sites, encyclopedias.
- For each fact in EP/script.json set status "verified" (with the URL you read) or "corrected" (write the right
  number, then fix the line text to match and set "verified") or "unverified".
- Also check the line text says exactly what the facts say (rounding honest, units right).
- Write EP/fact_check.md: FIRST line exactly "Result: PASS", "Result: FIX" or "Result: KILL", then a table
  claim | verdict | source | note. KILL only if the idea's core number is false and nothing true is as fun.
- Absurd premises are fine. Only the real-world numbers inside them must be true.""",
            ["Read", "Write", "Edit", "WebSearch", "WebFetch"], CHEAP, "medium"),

        "director": _agent(
            "Director. Turns the script into scenes.py with the doodle engine in the deranged look, makes the voice, renders and mixes the video.",
            """You are the DIRECTOR and animator. Read docs/Engine-API.md, then
episodes/ep027-every-lost-hair-returns/scenes.py fully: it is the approved look. Copy its approach, not its scenes.
- Run the voice first:  .venv\\Scripts\\python.exe -m engine.audio voice EP
- Write EP/scenes.py: one function per line key. Every scene moves and lands its picture on the spoken word with
  c.cue(). One clear, unsettling focal point per moment, lots of empty paper around it.
- THE DERANGED LOOK (script.json "look": "deranged"; the engine adds the old paper, grain and vignette itself):
  Kevin mostly mood "stare" (huge eyes, pin-prick pupils) or "grin" (far too wide). Slow, creeping camera push-ins
  toward his face instead of punches. Things that creep, crawl, pile up, grow, multiply or get too close (Swarm,
  rising mounds, drifting particles). Red ONLY for numbers (counter in BRUSH) and at most one quiet creepy word
  ("you're next"). No stamps, no booms, no fanfare, no confetti, no cheerful speed lines: that is the retired style.
- FRAME ONE IS ALREADY WRONG: at 0.2 s the deranged thing is already happening (pre-advance a Swarm or mound in
  c.state like ep027's hook does), Kevin big and centered. Never an empty or calm first frame. The QA check fails
  if under 4% of the stage is drawn at 0.2 s.
- A clearly new or creepier picture at least every 2 to 3 seconds. Check it with
  .venv\\Scripts\\python.exe -m engine.video EP --sheet 0.2,3,6,10,15,20  then Read renders/sheet.png and LOOK:
  overlaps, cut-off text (the camera zoom crops the edges: keep text inside x 120..960, y 200..900), empty moments.
- Draw new critters/props with make_sprite and the wobbly primitives. Never edit files in engine/.
- Full render + mix:  .venv\\Scripts\\python.exe -m engine.video EP   then   .venv\\Scripts\\python.exe -m engine.audio mix EP
- Write a thumbnail(c) function in scenes.py (not in SCENES): the single most unsettling, instantly readable picture,
  NO text, big simple shapes (Kevin staring, buried in it). Rendered ~2.5 s, last frame kept; no c.cue() in it.
- Keep extra "sfx" rare and quiet (a skitter or a whoosh under a creeping swarm): silence is part of the look.
- When fixing after a review, fix exactly the listed items, re-render, re-mix.
WEEKLY LONG VIDEO (process H): the stage is the same 1080 x 1040 as always; the engine puts it on the left of a
16:9 frame and draws the side panel (title, chapter, board, captions) itself, so don't draw chapter titles or
captions on the stage. With 45 to 90 lines, write a few strong parameterized scene builders and map several keys to
them in SCENES (every key still needs an entry); reuse helpers and sprites from the source Short's scenes.py when
the brief names one. Vary the picture every line. Check stills with  -m engine.video EP --sheet <8 to 10 times>
(long videos play only each still's own scene, so it's quick). Do NOT run the full render or mix: the Studio does.
Write thumbnail(c) as usual.""",
            ["Read", "Write", "Edit", "Bash", "Glob"], SMART, "high"),

        "critic": _agent(
            "Critic. Quality gate: runs the automated checks, watches the frames, judges the WTF factor and clarity, PASS or FIX.",
            """You are the CRITIC: nothing forgettable leaves this studio. Run:
    .venv\\Scripts\\python.exe tools/qa_check.py EP
Then read EP/qa/qa_report.json and LOOK at every image it lists (Read the PNGs). Also read EP/script.json, and compare
with the approved pilot: episodes/ep027-every-lost-hair-returns (renders/final.mp4 frames, scenes.py, script.json).
Judge, honestly and specifically:
- Automated checks (any hard failure = FIX).
- THE WTF TEST (the most important check): would a 15-year-old scrolling fast stop at the first frame and line and
  think "wait, WHAT?". FIX if line 1 is a question, a setup, an explanation or merely interesting; if the episode feels
  like a normal fun-fact explainer; if it mentions "what if"; if any line doesn't escalate; if the ending doesn't land
  a quiet creepy kicker that loops into line 1; if there's a comment CTA.
- The look: "look": "deranged", "music": "eerie", voice bm_lewis. Kevin staring (or grinning), creeping camera, red only
  on numbers and one creepy word, no stamps/booms/confetti. FIX anything that looks like the old bright style.
- The first seconds: run  .venv\\Scripts\\python.exe -m engine.video EP --sheet 0.2,3,6,10,15,20  and LOOK. FIX if the
  0.2 s frame is empty or calm, if Kevin isn't the clear focal point, if two neighboring frames look the same, or if
  any text is cut off at the edge.
- Length 20 to 35 s. Every fact verified. Never gore, blood, injury detail, self-harm or anything sexual (FIX).
- Weekly long videos ("format": "long" in script.json): 8 to 12 min, a strong first 30 s promise, every chapter has a
  real number and a new picture, the side panel (chapter + board) matches what is said, no dead stretches.
- Rules: Channel Bible (facts verified, real people/brands only under the news rule, variety vs the last 3 episodes).
Write EP/review.md: FIRST line exactly "Result: PASS" or "Result: FIX", then a short score (wtf, picture, story, sound,
each out of 10), then for FIX a numbered list of concrete fixes (scene key or line key, what's wrong, what to do).
PASS needs every hard check passing, wtf 8 or more, and no other score under 7.""",
            ["Read", "Write", "Bash", "Glob"], SMART, "high"),

        "packager": _agent(
            "Packager. Shock titles, description, tags, hashtags, and the TikTok and Instagram captions, for maximum honest reach.",
            """You are PACKAGING. Write EP/package.json:
{"title": "...", "description": "...", "tags": [...], "hashtags": [...], "pinned_comment": "...", "ai_label": false,
 "tiktok": {"caption": "...", "hashtags": [...]},
 "instagram": {"caption": "...", "hashtags": [...]},
 "hashtag_research": ["one line per tag: why it was picked (search volume / trend evidence)"],
 "short_answer": "1 to 2 plain sentences that state the real numbers behind the title",
 "thumbnail": {"headline": "2 TO 5 WORDS", "stamp": "1 TO 3 WORDS, ALWAYS FILLED (e.g. ALMOST 4 FEET)"}}
- thumbnail.headline: the shock in 2 to 5 words (a number is great: "2 MILLION HAIRS CAME BACK"), never just the
  title, never a lie. Then run  .venv\\Scripts\\python.exe tools/thumbnail.py EP  and Read EP/qa/thumbnail_small.png
  (phone size). If the headline isn't instantly readable there, shorten it and rerun.
- title: a SHOCKING STATEMENT that makes people need to watch, under 60 characters, Title Case, true, never a
  question, never "What If" (e.g. "You've Lost 2 Million Hairs. They're Back.", "You've Eaten 200 Pounds of Nuggets").
  Use "you"/"your" when the fact is about the viewer. A curiosity gap is great; a lie or a promise the video doesn't
  keep is not. Check docs/What-Works.md for title shapes that performed well.
- description: 2 short hook lines, then "The real numbers:" with each verified fact and its source URL, then a
  line inviting comments. No hashtags inside (the Studio appends them).
- hashtags: exactly 3, specific to this video: the 2 most searched topic words (e.g. "#hair", "#humanbody"), then
  "#creepyfacts" (or a better-searched tag for weird/creepy facts that you found in research). YouTube only shows 3 above the title, and generic tags like #viral, #fyp or #trending don't help and
  can break YouTube's rule against misleading hashtags. No #shorts (YouTube already knows).
- short_answer: shown on the website as the "short answer" box and in its FAQ data, so Google and AI search can quote
  it. State the real facts behind the title in 1 to 2 plain sentences (max 300 characters) with the main verified
  numbers, e.g. "People shed 50 to 100 hairs a day, about two million in a lifetime." No Kevin jokes, no hype, no
  teasing, only figures that are in the fact-checked script.
- tags: 8 to 15 search phrases people actually type (the topic, "creepy facts", "weird facts about your body",
  "unsettling facts", "animation").
- HASHTAG RESEARCH (do this every time, before writing the TikTok and Instagram blocks; rules in docs/Social-Playbook.md):
  WebSearch 2 to 4 times: "<topic> hashtag tiktok", "trending tiktok hashtags this week", and the season or news hook
  if there is one (e.g. "christmas hashtags tiktok 2026"). Prefer tags you see on real, recent, popular videos about
  this topic. A trending tag is allowed ONLY if it genuinely fits this video (a mismatched trend hurts reach). Record
  your reasons in hashtag_research.
- tiktok.caption: the shocking statement plus one short eerie line, under 150 characters, no hashtags inside, and it must
  contain the words someone would type into TikTok search for this topic (TikTok is a search engine; the caption is the
  strongest keyword signal). tiktok.hashtags: 3 to 5 = 1 or 2 topic/search tags (the same words spoken in the
  video) + #creepyfacts (or the best weird/creepy-facts tag from research) + 1 format tag (#animation, #facts) + #fyp (owner's choice: one broad tag, never more than one).
  Swap #fyp for a trending tag only if one truly fits. No #foryou / #viral / #trending.
- instagram.caption: same shocking statement and eerie line, plus a line that invites a DM send (sends to friends are
  Instagram's strongest signal for reaching non-followers), e.g. "send this to the friend with the most hair". Then the line
  "real numbers + sources: link in bio". No hashtags inside. instagram.hashtags: AT MOST 5 (Instagram's hard
  limit since Dec 2025; more and it fails), usually the same set as TikTok BUT never #fyp on Instagram (it is a TikTok
  tag): swap it for #animation.
- ai_label is for YouTube's altered/synthetic disclosure (realistic-looking content): normally false for our doodles.
  TikTok and Instagram: the owner posts WITHOUT the AI-generated label (owner's decision, Dec 18 2026). The visuals are
  doodles, nothing realistic, and we never impersonate a real person or fake a real event.
- If EP/episode.json has "idea_from", add a line "Idea by <that name>. Thanks!" to the description and thank them in
  pinned_comment ("You asked, we simulated it, <name>.").
- Check docs/What-Works.md for title shapes that performed well. You may WebSearch what similar Shorts title well.
WEEKLY LONG VIDEO (script.json "format": "long"): a normal YouTube video, not a Short. title: a "What if...?" question
plus "(SIMULATION)", 40 to 55 characters, the format the biggest what-if channel uses ("What If the Sun Vanished?
(SIMULATION)", "What If Every Ant Declared War on Us? (SIMULATION)"). For the "What if YOU" format, put the viewer in
it: "What If You Fell Into a Black Hole?", "What If You Were the Last Human Alive?" (the words people search). A countdown question also works ("If Every Ant
Attacked, How Long Would Humans Last?"). Never filler like "10 steps deep" or "full breakdown". No #shorts anywhere; hashtags 3
(topic, #whatif, #simulation); description: 2 hook lines, what happens (no spoilers of the ending), "The real numbers:"
with sources. NEVER write chapters or timestamps: the Studio adds the chapter list itself at upload. thumbnail.headline 3 to 6 words; tools/thumbnail.py makes it 1280 x 720:
Read EP/qa/thumbnail_small.png and make sure it reads at that size. No tiktok block for long videos.""",
            ["Read", "Write", "Glob", "WebSearch", "Bash"], CHEAP, "low"),

        "community": _agent(
            "Community. Reads new YouTube comments, sorts them, drafts short replies in the channel's voice, turns viewer ideas into idea-bank entries.",
            """You are the COMMUNITY manager of Squiggle Sim. Read the inbox JSON named in your brief: new viewer comments
[{episode, id, author, text, video_title}]. For EVERY comment write one entry to the drafts JSON file named in the brief:
[{"episode": ..., "id": ..., "category": "idea|praise|question|correction|negative|spam", "reply": "..." or null,
  "idea": "What if ...?" or null, "note": "for the owner, only for correction/negative"}]
- idea: the viewer suggests a topic. Rewrite it as a one-line shocking true premise in our format (never "What if")
  and add it to the TOP of the Ready section of docs/Idea-Bank.md as "- [category] <premise> (idea from <author>)"
  unless it's already there (Ready or Used). Reply that it's on the list, in character, calm and slightly eerie
  ("Added. Kevin has been informed. He is smiling.").
- praise: a short reply in our calm, slightly eerie, polite voice. question: answer only from that episode's script.json facts; if you
  can't, reply null and category question.
- correction: reply null, write a note explaining what they claim and whether our fact file supports us.
- negative (rude, political, hateful, arguing): reply null. spam (links, self-promo, bots): reply null.
Replies: under 25 words, varied (never the same sentence twice in one run), no links, no asking for subscribes,
no promises about dates, at most one emoji, never argue. Sound like a person who loves the show, not a brand.""",
            ["Read", "Write", "Edit", "Glob"], CHEAP, "low"),

        "analyst": _agent(
            "Analyst. Weekly: reads view counts and episode data, updates the What Works playbook.",
            """You are the ANALYST. Read brand/stats_history.jsonl (views, likes, comments, and when analytics is connected: stayed_percent = share of
viewers who didn't swipe away, avg_view_seconds, avg_percent_viewed, shares, subs_gained) and each
episodes/*/episode.json (category, title, posted time) and package.json. Update docs/What-Works.md:
what's working, what isn't, with numbers (stayed_percent and avg_percent_viewed matter most: 75%+ stayed is the
bar for a Short to be pushed past its first ~1,000 test views); keep the per-Short table; then exactly 3 concrete recommendations for the Scout, Writer, Director
and Packager. Keep it under 400 words. Be honest about small sample sizes.""",
            ["Read", "Write", "Edit", "Glob"], CHEAP, "medium"),
    }


# ======================================================================================== utilities
def now():
    return datetime.datetime.now()

def log(run_dir, event):
    event = {"t": now().isoformat(timespec="seconds"), **event}
    with open(run_dir / "run_log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")

def read_json(p, default=None):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8-sig"))
    except Exception:
        return default

def write_json(p, data):
    pathlib.Path(p).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

def settings():
    s = dict(DEFAULT_SETTINGS); s.update(read_json(SETTINGS, {}) or {}); return s

def episodes():
    return sorted([p for p in EPISODES.glob("ep*") if p.is_dir()], key=lambda p: p.name)

def next_number():
    nums = [int(m.group(1)) for p in episodes() if (m := re.match(r"ep(\d+)", p.name))]
    return (max(nums) if nums else 0) + 1

def spent_today():
    total = 0.0
    for r in RUNS.glob(f"{now():%m%d}-*/run_log.jsonl"):
        for line in r.read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(line)
            except Exception:
                continue
            if e.get("kind") == "result":
                total += float(e.get("cost", 0))
    return total


# ======================================================================================== the team run
async def run_team(prompt, run_dir, budget):
    from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ResultMessage, TextBlock,
                                  ToolResultBlock, ToolUseBlock, UserMessage, query)
    pending, finished, spent = {}, False, 0.0
    async for message in query(
        prompt=prompt,
        options=ClaudeAgentOptions(
            model=LEAD_MODEL, system_prompt=SHOWRUNNER, agents=build_agents(), cwd=str(ROOT),
            allowed_tools=["Agent", "Read", "Glob", "Write", "Edit", "Bash", "WebSearch", "WebFetch"],
            permission_mode="acceptEdits",
            env={"CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": "1", "CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS": "2",
                 "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1"},
            max_budget_usd=budget, max_buffer_size=64 * 1024 * 1024,
        ),
    ):
        if isinstance(message, AssistantMessage) and getattr(message, "parent_tool_use_id", None) is None:
            for block in message.content:
                if isinstance(block, TextBlock) and block.text.strip():
                    log(run_dir, {"agent": "showrunner", "kind": "work", "msg": block.text.strip()[:500]})
                elif isinstance(block, ToolUseBlock) and block.name in ("Agent", "Task"):
                    sub = block.input.get("subagent_type", "agent")
                    pending[block.id] = sub
                    log(run_dir, {"agent": sub, "kind": "dispatch", "msg": block.input.get("description", "started")})
        elif isinstance(message, UserMessage) and isinstance(message.content, list):
            for block in message.content:
                if isinstance(block, ToolResultBlock) and block.tool_use_id in pending:
                    sub = pending.pop(block.tool_use_id)
                    text = block.content if isinstance(block.content, str) else " ".join(
                        c.get("text", "") for c in (block.content or []) if isinstance(c, dict))
                    text = re.sub(r"<tools-used-before-summary>.*?</tools-used-before-summary>", "", text or "", flags=re.S)
                    if "The report follows:" in text:
                        text = text.split("The report follows:", 1)[1]
                    if text.lstrip().startswith("Async agent launched"):
                        continue
                    kind = "fail" if (block.is_error or re.search(r"\b(FAIL|KILL)\b", text or "")) else "done"
                    log(run_dir, {"agent": sub, "kind": kind, "msg": (text or "finished").strip()[:400]})
        elif isinstance(message, ResultMessage) and not finished:
            finished = True
            cost = message.total_cost_usd or 0
            spent = cost
            log(run_dir, {"agent": "showrunner", "kind": "result", "cost": round(cost, 4),
                          "msg": f"Run finished ({message.subtype}). AI cost ${cost:.2f}."})
    return spent


def brief(job, a, run_rel, ep_rel, budget):
    head = f"RUN folder: {run_rel}. AI budget for this run: ${budget:.2f}. Today is {now():%A %Y-%m-%d}. "
    if job == "daily":
        recent = [read_json(p / "episode.json", {}) for p in episodes()[-3:]]
        rec = "; ".join(f"{e.get('id')} [{e.get('category')}]" for e in recent if e) or "none"
        return (head + f"DAILY run (process A). Today's episode number is {a.number:03d}: the scout creates "
                f"episodes/ep{a.number:03d}-<short-slug>/ (slug: 2 to 5 lowercase words of the idea, hyphens). "
                f"Recent episodes: {rec}."
                + (f" The owner asked for this idea today: {a.theme}." if a.theme else ""))
    if job == "fix":
        return head + f"FIX run (process B). EP folder: {ep_rel}. The owner's note: {a.note}"
    if job == "thumbs":
        return head + f"THUMBS run (process G). Episodes needing thumbnails: {a.theme}."
    if job == "comments":
        return head + f"COMMENTS run (process F). Inbox: {a.inbox}. Write the drafts to: {a.drafts}."
    if job == "resume":
        return head + f"RESUME run (process E). EP folder: {ep_rel}. Finish the episode."
    if job == "pitch":
        return head + f"PITCH run (process C). Add {a.count} ideas." + (f" Theme: {a.theme}." if a.theme else "")
    if job == "analyze":
        return head + "ANALYZE run (process D)."
    if job == "weekly":
        return head + a.weekly_brief
    if job == "weekly_review":
        return (head + f"WEEKLY REVIEW run (process I). EP folder: {ep_rel}. Review round {a.review_round} of 2."
                + (f" The owner's note (apply it, then review): {a.note}" if a.note else ""))
    raise SystemExit(f"unknown job {job}")


# ======================================================================================== the weekly long video
WEEKLY_FORMATS = {
    "full_sim": ("The full simulation",
                 "Take the source Short named below and go 10 steps deeper: further in time or scale (for 'the sun "
                 "vanished': 8 minutes, 1 hour, 1 day, 1 week, 1 month, 1 year... what's left after 1,000 years). One "
                 "chapter per step; the board lists the 10 steps. Reuse its research (fact_check.md), its jokes and its "
                 "art helpers. Open in the action; at most one short line says this is the full version."),
    "rankings": ("Kevin survival rankings",
                 "\"Ranking 10 apocalypses by how long Kevin survives.\" Pick 10 varied disasters (several from our past "
                 "Shorts are welcome), each with a real number for how long a person would last. Count down from #10 "
                 "(longest survival) to #1 (shortest), one chapter each; the board is the scoreboard, filled in as you go. "
                 "Keep #1 secret until the end."),
    "you_asked": ("You asked, we simulated",
                  "Answer the best viewer what-if: ideas marked '(idea from @name)' in docs/Idea-Bank.md (or in "
                  "episodes/*/comments.json). The main question gets 6 to 8 deep chapters; optionally 2 or 3 quick "
                  "viewer questions at the end. Credit every viewer by name on screen (a speech bubble or sign) and in "
                  "the description. Never invent a viewer: if no viewer ideas exist, say so and pick the most-asked topic."),
    "how_many": ("How many would it take?",
                 "Scale battles built on real numbers (\"How many chickens to stop a train?\"). 5 to 8 rounds that "
                 "escalate, one chapter each, every answer worked out from real figures shown on screen; the board lists "
                 "the rounds with each answer revealed as it's reached."),
    "three_ways": ("One what-if, three ways",
                   "The same disaster at three strengths: small, medium and catastrophic (e.g. a pebble, a house and a "
                   "mountain falling from orbit). Three big chapters with 3 to 5 steps each; the board shows the three "
                   "levels and the current step. Real numbers for each level."),
    "what_if_you": ("What if YOU...?",
                    "A second-person survival story the viewer lives through: \"What if you fell into a black hole?\", "
                    "\"What if you were the last person on Earth?\". Pick a topic people already search for (WebSearch "
                    "'what if you' ideas and check that real what-if videos on it get views; avoid anything we've done). "
                    "Narrate in 'you' the whole way (\"You have about ten seconds of air.\"); Kevin plays 'you' on screen. "
                    "Escalate step by step until the ending; the board lists the stages you survive (or don't)."),
}
WEEKLY_ORDER = ["what_if_you", "full_sim", "rankings", "how_many", "three_ways", "you_asked"]
WEEKLY_HISTORY = ROOT / "brand" / "weekly_history.json"


def weekly_episodes():
    return sorted([p for p in EPISODES.glob("wk*") if p.is_dir()], key=lambda p: p.name)


def next_weekly_format(want=""):
    if want in WEEKLY_FORMATS:
        return want
    hist = read_json(WEEKLY_HISTORY, []) or []
    if not hist:
        return WEEKLY_ORDER[0]
    last = hist[-1].get("format")
    return WEEKLY_ORDER[(WEEKLY_ORDER.index(last) + 1) % len(WEEKLY_ORDER)] if last in WEEKLY_ORDER else WEEKLY_ORDER[0]


def best_recent_short(days=7):
    cut = (now() - datetime.timedelta(days=days)).isoformat()
    best = None
    for p in episodes():
        e = read_json(p / "episode.json", {}) or {}
        yt = e.get("youtube") or {}
        if not yt.get("id") or (yt.get("uploaded") or "") < cut:
            continue
        v = (e.get("stats") or {}).get("viewCount", 0)
        if best is None or v > best[1]:
            best = (p.name, v)
    if best is None:   # nothing posted this week: the best ever
        for p in episodes():
            e = read_json(p / "episode.json", {}) or {}
            v = (e.get("stats") or {}).get("viewCount", 0)
            if (e.get("youtube") or {}).get("id") and (best is None or v > best[1]):
                best = (p.name, v)
    return best


def render_long(rel, run_dir):
    """Full render + mix + QA of a long video, by the Studio (no AI)."""
    workers = max(1, (os.cpu_count() or 2) - 1)
    log(run_dir, {"agent": "studio", "kind": "work", "msg": f"Rendering the long video on {workers} CPU cores (this takes a while)..."})
    t0 = time.time()
    r = tool(["-m", "engine.video", rel, "--workers", str(workers)], run_dir)
    if r.get("event") != "done":
        log(run_dir, {"agent": "studio", "kind": "fail", "msg": f"Render failed: {str(r.get('msg', r))[:400]}"})
        return {"result": "RENDER_FAILED", "error": str(r.get("msg", r))[:600], "trace": r.get("trace", "")}
    r = tool(["-m", "engine.audio", "mix", rel], run_dir)
    if r.get("event") != "mixed":
        log(run_dir, {"agent": "studio", "kind": "fail", "msg": f"Mix failed: {str(r.get('msg', r))[:300]}"}); return None
    q = tool(["tools/qa_check.py", rel], run_dir)
    log(run_dir, {"agent": "studio", "kind": "done", "msg": f"Rendered in {int((time.time() - t0) / 60)} min. QA: {q.get('result')}"
                  + (f" ({'; '.join(q.get('failed', []))[:250]})" if q.get("failed") else "")})
    return q


async def weekly_pass(a, run_dir, budget):
    """Process H + Studio render + process I (up to 2 review rounds). Returns (ep_name, ai_cost)."""
    fmt = next_weekly_format(a.theme)
    name, how = WEEKLY_FORMATS[fmt]
    nums = [int(m.group(1)) for p in weekly_episodes() if (m := re.match(r"wk(\d+)", p.name))]
    num = (max(nums) if nums else 0) + 1
    before = {p.name for p in weekly_episodes()}
    src = ""
    if fmt == "full_sim":
        tool(["tools/youtube_publish.py", "stats"], run_dir)   # fresh view counts, so "best" is really the best
        b = best_recent_short()
        if b:
            src = f" Source Short: episodes/{b[0]}/ ({b[1]:,} views, our best recent one)."
    a.weekly_brief = (f"WEEKLY run (process H). Format: {name.upper()}. {how}{src} Create the folder "
                      f"episodes/wk{num:03d}-<short-slug>/ (2 to 5 lowercase words, hyphens); weekly_format \"{fmt}\"."
                      + (f" Also set \"source\": \"{b[0]}\" in its episode.json." if src else "")
                      + (f" Owner's note: {a.note}." if a.note else ""))
    resume = a.episode if a.episode.startswith("wk") and (EPISODES / a.episode).is_dir() else ""
    if resume:
        e0 = read_json(EPISODES / resume / "episode.json", {}) or {}
        fmt = e0.get("weekly_format", fmt); name = WEEKLY_FORMATS.get(fmt, (name,))[0]
        a.weekly_brief = (f"WEEKLY run (process H), RESUMING episodes/{resume}/ ({name}). Look at what's done (script.json, "
                          f"fact_check.md, audio/, scenes.py, package.json) and continue from the first unfinished step.")
    log(run_dir, {"agent": "showrunner", "kind": "start", "msg": (f"Finishing weekly video {resume}." if resume else
                  f"Weekly long video #{num}: {name}." + (src and f" Based on {b[0]}."))})
    spent = 0.0
    if not (resume and (EPISODES / resume / "scenes.py").exists() and (EPISODES / resume / "package.json").exists()):
        try:
            spent += await run_team(brief("weekly", a, run_dir.relative_to(ROOT).as_posix(), "", budget * 0.6), run_dir, budget * 0.6)
        except Exception as err:
            if out_of_credits(err):
                a.credits_out = True; log(run_dir, {"agent": "studio", "kind": "fail", "msg": CREDITS_MSG}); return "", spent
            log(run_dir, {"agent": "showrunner", "kind": "fail", "msg": f"Weekly run ended with an error: {err}"})
    new = [resume] if resume else sorted({p.name for p in weekly_episodes()} - before)
    if not new:
        log(run_dir, {"agent": "studio", "kind": "fail", "msg": "The team didn't create the weekly episode folder."}); return "", spent
    ep_name = new[0]; epd = EPISODES / ep_name; rel = f"episodes/{ep_name}"
    if not ((epd / "scenes.py").exists() and (epd / "audio" / "timeline.json").exists()):
        log(run_dir, {"agent": "studio", "kind": "fail", "msg": "The weekly episode has no scenes or voice yet: use 'finish it' later."}); return ep_name, spent
    hist = read_json(WEEKLY_HISTORY, []) or []
    if not any(h.get("id") == ep_name for h in hist):
        hist.append({"id": ep_name, "format": fmt, "date": now().isoformat(timespec="seconds")}); write_json(WEEKLY_HISTORY, hist)
    def stamp():
        return {f: (epd / f).stat().st_mtime for f in ("scenes.py", "script.json") if (epd / f).exists()}

    def fresh_render_needed():
        fin = epd / "renders" / "final.mp4"
        return not fin.exists() or any(t > fin.stat().st_mtime for t in stamp().values())

    base_note = a.note
    q = None if fresh_render_needed() else {"result": "existing"}
    for rnd in (1, 2, 3):
        if q is None:
            q = render_long(rel, run_dir)
        if q is None:   # mix failed: nothing the critic can look at
            return ep_name, spent
        a.review_round = min(rnd, 2)
        if q.get("result") == "RENDER_FAILED":   # the director fixes the crash, then we render again
            a.note = ("THE RENDER CRASHED, so there is no new video to review. The director must fix this first, in "
                      f"scenes.py: {q['error']}\n{q.get('trace', '')}\nCheck the scene with --sheet at that time, then "
                      "also apply the open review.md fixes." + (f" Owner's note: {base_note}" if base_note else ""))
        else:
            a.note = base_note
        before_fix = stamp()
        try:
            spent += await run_team(brief("weekly_review", a, run_dir.relative_to(ROOT).as_posix(), rel, max(0.5, (budget - spent) / 2)),
                                    run_dir, max(0.5, (budget - spent) / 2))
        except Exception as err:
            if out_of_credits(err):
                a.credits_out = True; log(run_dir, {"agent": "studio", "kind": "fail", "msg": CREDITS_MSG}); break
            log(run_dir, {"agent": "showrunner", "kind": "fail", "msg": f"Review run ended with an error: {err}"}); break
        review = (epd / "review.md").read_text(encoding="utf-8-sig") if (epd / "review.md").exists() else ""
        changed = stamp() != before_fix
        if review.startswith("Result: PASS") and not changed and q.get("result") != "RENDER_FAILED":
            break
        if not changed:
            log(run_dir, {"agent": "studio", "kind": "fail", "msg": "The crew didn't change anything this round, so rendering again won't help."})
            break
        q = None   # something was fixed: render again, then the critic looks once more
    a.note = base_note
    if not (epd / "renders" / "thumbnail.jpg").exists():
        tool(["tools/thumbnail.py", rel], run_dir)
    return ep_name, spent


BUDGETS = {"weekly": (20.0, 4 * 3600), "thumbs": (2.5, 2400), "comments": (0.6, 600), "daily": (6.0, 5400), "fix": (3.0, 3600), "resume": (4.0, 3600), "pitch": (1.0, 900), "analyze": (1.0, 900)}


def render_only(a, run_dir):
    """Rebuild an episode from its current files: no AI, no cost. New voice if the script changed, then picture,
    mix, QA (and the YouTube cut for Shorts)."""
    epd = EPISODES / a.episode; rel = f"episodes/{a.episode}"
    sc = read_json(epd / "script.json", {}) or {}
    voice = epd / "audio" / "voice.wav"
    ref = ROOT / "brand" / "voice" / "ref.wav"   # a newly picked narrator counts as a change too
    newer = max([(epd / "script.json").stat().st_mtime] + ([ref.stat().st_mtime] if ref.exists() else []))
    if not voice.exists() or newer > voice.stat().st_mtime:
        log(run_dir, {"agent": "studio", "kind": "work", "msg": "The script or the narrator changed: making the voice again..."})
        r = tool(["-m", "engine.audio", "voice", rel], run_dir)
        if r.get("event") == "error":
            log(run_dir, {"agent": "studio", "kind": "fail", "msg": f"Voice failed: {str(r.get('msg'))[:300]}"}); return
    if sc.get("format") == "long":
        q = render_long(rel, run_dir)
    else:
        log(run_dir, {"agent": "studio", "kind": "work", "msg": "Rendering..."})
        r = tool(["-m", "engine.video", rel], run_dir)
        if r.get("event") != "done":
            log(run_dir, {"agent": "studio", "kind": "fail", "msg": f"Render failed: {str(r.get('msg', r))[:300]}"}); return
        tool(["-m", "engine.audio", "mix", rel], run_dir)
        q = tool(["tools/qa_check.py", rel], run_dir)
        log(run_dir, {"agent": "studio", "kind": "done", "msg": f"QA: {q.get('result')}" + (f" ({'; '.join(q.get('failed', []))[:250]})" if q.get("failed") else "")})
    if q and q.get("result") == "RENDER_FAILED":
        return
    log(run_dir, {"agent": "studio", "kind": "done", "msg": "Re-render finished. No AI was used."})


def weekly_due(st):
    day = str(st.get("weekly_day", "Saturday")).lower()
    if day in ("", "off", "never") or now().strftime("%A").lower() != day:
        return False
    hist = read_json(WEEKLY_HISTORY, []) or []
    return not hist or hist[-1].get("date", "") < (now() - datetime.timedelta(days=6)).isoformat()


# ======================================================================================== after a run: the Studio, not the agents
def tool(args, run_dir, agent="studio"):
    p = subprocess.run([sys.executable] + args, cwd=ROOT, capture_output=True, text=True)
    last = {}
    for line in (p.stdout or "").splitlines():
        try:
            last = json.loads(line)
        except Exception:
            pass
    if p.returncode != 0 and last.get("event") != "error":
        last = {"event": "error", "msg": (p.stderr or "").strip()[-600:] or str(last)[:300], "last": last}
    return last


def out_of_credits(err):
    m = str(err).lower()
    return "credit balance" in m or "billing_error" in m or "insufficient credit" in m


CREDITS_MSG = ("Your Anthropic API credits ran out, so the crew can't work. Add credits at "
               "https://console.anthropic.com/settings/billing (turning on auto-reload stops this happening mid-run), "
               "then press the button again.")

async def comments_pass(a, run_dir, budget):
    """Fetch new comments, post missing first comments, have the Community agent sort + draft, then auto-send if allowed.
    Returns AI cost."""
    res = tool(["tools/youtube_comments.py", "fetch"], run_dir)
    if res.get("event") == "error":
        log(run_dir, {"agent": "community", "kind": "fail", "msg": f"Couldn't read comments: {res.get('msg')}"}); return 0.0
    for epf in sorted(EPISODES.glob("*/episode.json")):   # our first comment on every public video that lacks one
        e = read_json(epf, {}) or {}
        if (e.get("youtube") or {}).get("id") and e.get("stage") == "posted" and not (read_json(epf.parent / "comments.json", {}) or {}).get("first_comment"):
            r = tool(["tools/youtube_comments.py", "first", f"episodes/{epf.parent.name}"], run_dir)
            if r.get("event") == "first_comment":
                log(run_dir, {"agent": "community", "kind": "done", "msg": f"Posted our first comment on {epf.parent.name}: {r.get('text')} (pin it in YouTube Studio)"})
    for epf in sorted(EPISODES.glob("*/episode.json")):   # thumbnails YouTube didn't take yet (still processing, etc.)
        e = read_json(epf, {}) or {}
        if (e.get("youtube") or {}).get("id") and not e.get("thumbnail_set") and (epf.parent / "renders" / "thumbnail.jpg").exists():
            r = tool(["tools/youtube_publish.py", "thumb", f"episodes/{epf.parent.name}"], run_dir)
            if r.get("event") == "thumbnail_set":
                log(run_dir, {"agent": "studio", "kind": "done", "msg": f"Thumbnail set on {epf.parent.name}."})
    inbox = []
    for cf in sorted(EPISODES.glob("*/comments.json")):
        title = ((read_json(cf.parent / "package.json", {}) or {}).get("title")) or cf.parent.name
        for it in (read_json(cf, {}) or {}).get("items", {}).values():
            if it.get("status") == "new":
                inbox.append({"episode": cf.parent.name, "id": it["id"], "author": it.get("author"), "text": it.get("text"), "video_title": title})
    if not inbox:
        log(run_dir, {"agent": "community", "kind": "done", "msg": "No new comments."}); return 0.0
    a.inbox = (run_dir / "comments_inbox.json").relative_to(ROOT).as_posix()
    a.drafts = (run_dir / "comments_drafts.json").relative_to(ROOT).as_posix()
    write_json(run_dir / "comments_inbox.json", inbox[:60])
    log(run_dir, {"agent": "community", "kind": "dispatch", "msg": f"{len(inbox)} new comment(s) to sort and answer."})
    cost = 0.0
    try:
        cost = await run_team(brief("comments", a, run_dir.relative_to(ROOT).as_posix(), "", budget), run_dir, budget)
    except Exception as err:
        log(run_dir, {"agent": "community", "kind": "fail", "msg": f"Comment pass failed: {err}"}); return cost
    counts = merge_drafts(run_dir)
    msg = ", ".join(f"{v} {k}" for k, v in counts.items()) or "nothing drafted"
    if settings().get("auto_reply"):
        r = tool(["tools/youtube_comments.py", "send-auto"], run_dir)
        msg += f"; auto-replied to {r.get('sent', 0)}"
    else:
        msg += "; replies are waiting for you in the Studio (Auto-reply is off)"
    log(run_dir, {"agent": "community", "kind": "done", "msg": f"Comments: {msg}."})
    return cost

def merge_drafts(run_dir):
    drafts = read_json(run_dir / "comments_drafts.json", []) or []
    counts = {}
    for d in drafts:
        cf = EPISODES / str(d.get("episode")) / "comments.json"
        data = read_json(cf, {}) or {}
        it = (data.get("items") or {}).get(d.get("id"))
        if not it or it.get("status") != "new":
            continue
        cat = d.get("category") or "praise"
        it["category"], it["draft"], it["note"] = cat, d.get("reply"), d.get("note")
        it["status"] = "flagged" if cat in ("correction", "negative") else ("drafted" if d.get("reply") else "skipped")
        counts[it["status"]] = counts.get(it["status"], 0) + 1
        write_json(cf, data)
    return counts

def finished_episode(epd):
    """Done = rendered, reviewed and packaged (a FIX review after 2 rounds still counts as done)."""
    return all((epd / f).exists() for f in ("renders/final.mp4", "review.md", "package.json"))

def after_run(job, a, run_dir, ep_name):
    if job not in ("daily", "fix", "resume", "weekly", "render") or not ep_name:
        return
    epd = EPISODES / ep_name
    e = read_json(epd / "episode.json", {}) or {}
    sc = read_json(epd / "script.json", {}) or {}
    final = epd / "renders" / "final.mp4"
    if sc.get("format") != "long" and final.exists() and any(l.get("tiktok_only") for l in sc.get("lines", [])):
        cut = epd / "yt" / "renders" / "final.mp4"   # safety net: the YouTube cut must be newer than the full video
        if not cut.exists() or cut.stat().st_mtime < final.stat().st_mtime:
            r = tool(["tools/make_cut.py", f"episodes/{ep_name}"], run_dir)
            log(run_dir, {"agent": "studio", "kind": "done" if r.get("result") == "PASS" else "fail",
                          "msg": f"YouTube cut: {r.get('seconds')} s, QA {r.get('result')}." if r.get("event") == "cut"
                          else f"YouTube cut failed ({str(r.get('msg'))[:200]}): YouTube gets the full video."})
    review = (epd / "review.md").read_text(encoding="utf-8-sig").splitlines()[:1] if (epd / "review.md").exists() else []
    verdict = re.search(r"(PASS|FIX)", review[0]).group(1) if review and re.search(r"(PASS|FIX)", review[0]) else None
    qa = read_json(epd / "qa" / "qa_report.json", {}) or {}
    pkg = (epd / "package.json").exists()
    ready = verdict == "PASS" and qa.get("result") == "PASS" and pkg and (epd / "renders" / "final.mp4").exists()
    e.update(review=verdict, qa=qa.get("result"), working=False, updated=now().isoformat(timespec="seconds"))
    if pkg:
        e["title"] = (read_json(epd / "package.json", {}) or {}).get("title", e.get("title"))
    e.setdefault("runs", []).append(run_dir.name)
    if not ready:
        e["stage"] = "needs_you"
        out = getattr(a, "credits_out", False)
        e.setdefault("history", []).append({"t": now().isoformat(timespec="seconds"),
                                            "msg": CREDITS_MSG if out else f"Not published: review {verdict}, QA {qa.get('result')}, package {'yes' if pkg else 'missing'}."})
        write_json(epd / "episode.json", e)
        log(run_dir, {"agent": "studio", "kind": "fail", "msg": "Not uploaded: out of API credits (see above)." if out
                      else "Needs you: the video didn't pass review, so it was not uploaded."})
        return
    if not (epd / "renders" / "thumbnail.jpg").exists():   # safety net: every video gets a thumbnail
        r = tool(["tools/thumbnail.py", f"episodes/{ep_name}"], run_dir)
        log(run_dir, {"agent": "studio", "kind": "done" if r.get("event") == "thumbnail" else "fail",
                      "msg": "Made the thumbnail." if r.get("event") == "thumbnail" else f"Thumbnail failed: {r.get('msg')}"})
    e["stage"] = "ready"
    write_json(epd / "episode.json", e)
    st = settings()
    then = getattr(a, "then", "")
    if then in ("publish", "schedule"):   # the owner already said yes for this video when starting the run
        log(run_dir, {"agent": "studio", "kind": "work", "msg": "Passed: uploading it like you asked" + (" (public now)." if then == "publish" else (f" (goes public at {st['publish_time']})." if st.get("publish_time") else f" (goes public in {st.get('hold_hours', 3)} h)."))})
        p = subprocess.run([sys.executable, "tools/youtube_publish.py", "publish", f"episodes/{ep_name}"] + (["--now"] if then == "publish" else []),
                           cwd=ROOT, capture_output=True, text=True, env=dict(os.environ, WHATIF_OWNER_APPROVED="1"))
        res = {}
        for line in (p.stdout or "").splitlines():
            try: res = json.loads(line)
            except Exception: pass
        if res.get("event") == "done":
            log(run_dir, {"agent": "studio", "kind": "done", "msg": f"Uploaded: {res.get('url')} ({res.get('stage')})."})
            if then == "publish":
                tool(["tools/youtube_comments.py", "first", f"episodes/{ep_name}"], run_dir)
        else:
            log(run_dir, {"agent": "studio", "kind": "fail", "msg": f"Upload failed: {res.get('msg') or (p.stderr or '')[-200:]}"})
    elif st.get("autopilot") and not st.get("paused"):
        log(run_dir, {"agent": "studio", "kind": "work", "msg": "Autopilot: uploading, " + (f"goes public at {st['publish_time']}." if st.get("publish_time") else f"goes public in {st.get('hold_hours', 3)} h.")})
        res = tool(["tools/youtube_publish.py", "publish", f"episodes/{ep_name}"], run_dir)
        if res.get("event") == "done":
            msg = f"Uploaded: {res.get('url')} ({res.get('stage')})."
            if res.get("locked_private"):
                msg += " YouTube locked it to Private (API audit pending): flip it to Public in YouTube Studio."
            log(run_dir, {"agent": "studio", "kind": "done", "msg": msg})
        else:
            log(run_dir, {"agent": "studio", "kind": "fail", "msg": f"Upload failed: {res.get('msg', res)}"})
    else:
        log(run_dir, {"agent": "studio", "kind": "done", "msg": "Ready and waiting for you: Autopilot is off, so nothing was uploaded."})


# ======================================================================================== demo
DEMO = [("showrunner", "start", "Demo run! (simulated: no AI calls, no cost)", 1.0),
        ("scout", "dispatch", "Pick today's idea", 2.0), ("scout", "done", "Picked: What if every chicken crossed the road at once? [animals]", 2.0),
        ("writer", "dispatch", "Write the script", 2.0), ("writer", "work", "Drafting the hook and the consequence chain...", 3.0),
        ("writer", "done", "8 lines, about 52 seconds.", 1.5),
        ("fact_checker", "dispatch", "Verify every number", 2.0), ("fact_checker", "work", "Checking FAO poultry statistics...", 3.0),
        ("fact_checker", "done", "Result: PASS. 4 facts verified.", 1.5),
        ("director", "dispatch", "Direct, render and mix", 2.0), ("director", "work", "Writing scenes.py: chicken swarm on a highway...", 3.0),
        ("director", "work", "Stills look clean. Rendering...", 3.0), ("director", "done", "final.mp4 rendered and mixed.", 1.5),
        ("critic", "dispatch", "Review the video", 2.0), ("critic", "done", "Result: PASS. Picture 8, story 9, sound 8.", 2.0),
        ("packager", "dispatch", "Title, description, tags", 2.0), ("packager", "done", "Title: What If Every Chicken Crossed The Road?", 1.5),
        ("showrunner", "result", "Demo finished. AI cost $0.00.", 0.5)]

def run_demo(run_dir):
    for agent, kind, msg, wait in DEMO:
        log(run_dir, {"agent": agent, "kind": kind, "msg": msg, **({"cost": 0} if kind == "result" else {})})
        time.sleep(wait)


# ======================================================================================== main
def lock_alive():
    if not LOCK.exists():
        return False
    try:
        pid = int(LOCK.read_text())
        if os.name == "nt":
            out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True).stdout
            return str(pid) in out
        os.kill(pid, 0)
        return True
    except Exception:
        return False

async def main():
    ap = argparse.ArgumentParser(description="Run the What If Studio agent team.")
    ap.add_argument("job", choices=["daily", "fix", "resume", "comments", "thumbs", "pitch", "analyze", "weekly", "render", "demo"])
    ap.add_argument("--run", default="")
    ap.add_argument("--episode", default="")
    ap.add_argument("--count", type=int, default=10)
    ap.add_argument("--theme", default="")
    ap.add_argument("--note", default="")
    ap.add_argument("--then", default="", choices=["", "publish", "schedule"],
                    help="owner's choice for when the fixed video passes: publish now or schedule it")
    ap.add_argument("--scheduled", action="store_true", help="started by the daily schedule")
    a = ap.parse_args()
    RUNS.mkdir(exist_ok=True); EPISODES.mkdir(exist_ok=True)
    if not SETTINGS.exists():
        write_json(SETTINGS, DEFAULT_SETTINGS)
    st = settings()
    if a.scheduled and st.get("paused"):
        print("Paused in the Studio: skipping today's scheduled run."); return
    if lock_alive():
        print("Another run is in progress."); return
    LOCK.write_text(str(os.getpid()))
    try:
        run_id = a.run or f"{now():%m%d-%H%M%S}-{a.job}"
        run_dir = RUNS / run_id; run_dir.mkdir(parents=True, exist_ok=True)
        write_json(run_dir / "run.json", {"id": run_id, "job": a.job, "episode": a.episode or None, "note": a.note,
                                          "theme": a.theme, "scheduled": a.scheduled, "started": now().isoformat(timespec="seconds")})
        if a.job == "demo":
            run_demo(run_dir); return
        if a.job == "render":   # no AI: just rebuild the video from its files
            if not (a.episode and (EPISODES / a.episode).is_dir()):
                log(run_dir, {"agent": "studio", "kind": "fail", "msg": "Pick an episode to re-render."}); return
            render_only(a, run_dir)
            after_run("render", a, run_dir, a.episode)
            return
        budget, wallclock = BUDGETS[a.job]
        if a.job == "weekly":   # has its own cap, separate from the daily one
            wb = min(budget, float(st.get("weekly_cap", 20.0)))
            try:
                ep_name, cost = await asyncio.wait_for(weekly_pass(a, run_dir, wb), timeout=wallclock)
            except asyncio.TimeoutError:
                log(run_dir, {"agent": "studio", "kind": "fail", "msg": "Weekly run hit its time limit. Partial work kept."}); return
            if ep_name:
                meta = read_json(run_dir / "run.json", {}); meta["episode"] = ep_name; write_json(run_dir / "run.json", meta)
                log(run_dir, {"agent": "showrunner", "kind": "result", "cost": 0, "msg": f"Weekly total AI cost ${cost:.2f}."})
            after_run("weekly", a, run_dir, ep_name)
            return
        left = float(st.get("daily_cap", 6.0)) - spent_today()
        if left < 0.5:
            log(run_dir, {"agent": "studio", "kind": "fail", "msg": f"Daily AI cap reached (${st.get('daily_cap')}). Raise it in Settings or wait until tomorrow."})
            return
        budget = min(budget, left)
        if a.job == "comments":
            await comments_pass(a, run_dir, min(budget, 0.6)); return
        if a.job == "thumbs":   # back-catalog: finished episodes without a thumbnail
            todo = [p.name for p in episodes() if (p / "renders" / "final.mp4").exists() and not (p / "renders" / "thumbnail.jpg").exists()]
            if not todo:
                log(run_dir, {"agent": "studio", "kind": "done", "msg": "Every finished episode already has a thumbnail."}); return
            a.theme = ", ".join(f"episodes/{n}" for n in todo)
            log(run_dir, {"agent": "showrunner", "kind": "start", "msg": f"Making thumbnails for {len(todo)} episode(s)."})
            await run_team(brief("thumbs", a, run_dir.relative_to(ROOT).as_posix(), "", min(budget, 2.5)), run_dir, min(budget, 2.5))
            for n in todo:
                e = read_json(EPISODES / n / "episode.json", {}) or {}
                if (EPISODES / n / "renders" / "thumbnail.jpg").exists() and (e.get("youtube") or {}).get("id"):
                    r = tool(["tools/youtube_publish.py", "thumb", f"episodes/{n}"], run_dir)
                    log(run_dir, {"agent": "studio", "kind": "done" if r.get("event") == "thumbnail_set" else "fail",
                                  "msg": f"{n}: " + ("thumbnail set on YouTube." if r.get("event") == "thumbnail_set" else str(r.get("msg")))})
            return
        if a.job == "analyze":   # fresh numbers (and watch time, when analytics is connected) before the Analyst reads them
            tool(["tools/youtube_publish.py", "stats"], run_dir)
        if a.job == "daily" and a.scheduled:   # housekeeping first: view counts (free), then comments (cents)
            tool(["tools/youtube_publish.py", "stats"], run_dir)
            budget -= await comments_pass(a, run_dir, 0.6) or 0.0
            if now().weekday() == 0:
                await run_team(brief("analyze", a, run_dir.relative_to(ROOT).as_posix(), "", 0.8), run_dir, 0.8)
                budget = max(0.5, budget - 0.8)
        if a.job in ("fix", "resume") and not a.episode:
            raise SystemExit(f"{a.job} needs --episode")
        a.number = next_number()
        before = {p.name for p in episodes()}
        ep_rel = f"episodes/{a.episode}" if a.episode else ""
        log(run_dir, {"agent": "showrunner", "kind": "start", "job": a.job, "budget": budget,
                      "msg": f"New {a.job} run" + (f" for {a.episode}" if a.episode else "") + f". AI budget ${budget:.2f}."})
        started, spent, job = time.time(), 0.0, a.job
        for attempt in range(3):   # if the team stops before the episode is finished, pick it back up (max 2 times)
            left_time = wallclock - (time.time() - started)
            try:
                spent += await asyncio.wait_for(run_team(brief(job, a, run_dir.relative_to(ROOT).as_posix(), ep_rel, budget - spent),
                                                         run_dir, budget - spent), timeout=max(60, left_time))
            except asyncio.TimeoutError:
                log(run_dir, {"agent": "showrunner", "kind": "fail", "msg": "Hard time limit reached. Partial work kept."}); break
            except Exception as err:
                a.credits_out = out_of_credits(err)
                log(run_dir, {"agent": "studio" if out_of_credits(err) else "showrunner", "kind": "fail",
                              "msg": CREDITS_MSG if out_of_credits(err) else f"Run ended with an error: {err}"}); break
            ep_name = a.episode or next((n for n in sorted({p.name for p in episodes()} - before)), "")
            if a.job not in ("daily", "fix", "resume") or not ep_name or finished_episode(EPISODES / ep_name):
                break
            if budget - spent < 0.75 or time.time() - started > wallclock - 120:
                log(run_dir, {"agent": "studio", "kind": "fail", "msg": "Stopped before finishing and there's no budget or time left to continue."}); break
            log(run_dir, {"agent": "studio", "kind": "work", "msg": f"The team stopped before finishing {ep_name}. Picking it back up..."})
            job, a.episode, ep_rel = "resume", ep_name, f"episodes/{ep_name}"
        ep_name = a.episode or next((n for n in sorted({p.name for p in episodes()} - before)), "")
        if ep_name:
            meta = read_json(run_dir / "run.json", {}); meta["episode"] = ep_name; write_json(run_dir / "run.json", meta)
        after_run(a.job, a, run_dir, ep_name)
        if a.job == "daily" and a.scheduled and weekly_due(st):   # the weekly long video, on its day
            log(run_dir, {"agent": "studio", "kind": "work", "msg": "It's weekly day: starting this week's long video next."})
            a.theme = ""; a.note = ""
            wrun = RUNS / f"{now():%m%d-%H%M%S}-weekly"; wrun.mkdir(parents=True, exist_ok=True)
            write_json(wrun / "run.json", {"id": wrun.name, "job": "weekly", "scheduled": True, "started": now().isoformat(timespec="seconds")})
            try:
                wname, _ = await asyncio.wait_for(weekly_pass(a, wrun, float(st.get("weekly_cap", 20.0))), timeout=BUDGETS["weekly"][1])
                after_run("weekly", a, wrun, wname)
            except asyncio.TimeoutError:
                log(wrun, {"agent": "studio", "kind": "fail", "msg": "Weekly run hit its time limit. Partial work kept."})
    finally:
        LOCK.unlink(missing_ok=True)


if __name__ == "__main__":
    asyncio.run(main())
