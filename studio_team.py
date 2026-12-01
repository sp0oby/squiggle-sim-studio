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
                    "category_id": "24", "playlist_id": "", "channel_name": "Squiggle Sim"}

DOCS_LINE = ("Project docs: docs/Channel-Bible.md (the format, comedy, fact, visual, audio and variety rules: READ FIRST), "
             "docs/Engine-API.md (how scenes.py works), docs/Idea-Bank.md, docs/What-Works.md (what our viewers respond to), "
             "and the reference episode episodes/ep001-ants-declared-war/ (script.json + scenes.py).")

CANON = """
# What If Studio canon (every agent follows this)
- Daily vertical videos for YouTube Shorts and TikTok, 61 to 70 seconds (TikTok only pays for 1 minute+), crude doodle style. A ridiculous "What if...?" answered with a chain of
  consequences (if this, then that, then a twist), funny and outrageous, built on REAL verified numbers.
- Kevin, a doodle stick man, is our recurring everyman. Cartoon misfortune only, never gore.
- Real public figures and companies ONLY when the episode is built on a real, current news story about them: state only real, sourced facts about them (no invented actions or quotes presented as real), no drawn likeness (a labeled doodle like "a billionaire" or their real words in a speech bubble with the source), no logos, no politics, no mockery. The what-if part must be clearly impossible or hypothetical. Otherwise: no real people, brands, characters, logos or copyrighted material. No tragedies, politics, illness or punching down.
- Every fact on screen or in the voice is verified with a source URL, or it doesn't ship.
- Everything is made with the local engine (free). Never download images, music or footage.
- Commands run from the project folder with the project's Python: .venv\\Scripts\\python.exe
- You never publish, upload or post anything. The Studio does that, only when the owner allows it.
"""

SHOWRUNNER = """You are the SHOWRUNNER of What If Studio, an AI studio that makes one doodle "What if...?" Short a day.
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
 4. director: write EP/scenes.py, make the voice, check stills, render, mix (docs/Engine-API.md).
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
            """You are the SCOUT. Choose the idea that will make the best video today:
- Read docs/Idea-Bank.md, docs/What-Works.md and the last 3 episodes' episode.json (category, title).
- Never the same category as the previous episode. Prefer ideas with a surprising real number and a visual chain.
- Move the chosen line from Ready to Used, appending "-> <episode id>". Viewer ideas (marked "idea from @name") are
  gold: prefer them when they're good, and copy the credit into episode.json as "idea_from": "@name".
- Create EP/episode.json: {"id", "number", "question", "category", "stage": "script", "created": <ISO time>, "history": []}.
- When pitching (PITCH run): add new ideas in the same format, each with a one-line angle. Check Used to avoid repeats.""",
            ["Read", "Write", "Edit", "Glob"], CHEAP, "low"),

        "writer": _agent(
            "Writer. Writes the script: hook, real numbers, if-then consequence chain, Kevin, twist, kicker, CTA.",
            """You are the WRITER. Write EP/script.json exactly in the format of docs/Engine-API.md.
- Follow the formula in docs/Channel-Bible.md: 7 to 10 lines, 61 to 70 seconds of video (about 150 to 175 spoken words). Under 61 s = no TikTok money.
- Every line must make the listener want the next one. Escalate. Deadpan. Concrete and visual.
- Numbers: spell them for the voice ("two point four million"), round honestly. List every factual claim in "facts"
  with status "unverified" and the source you think confirms it; the Fact Checker verifies.
- header: lowercase, under 30 characters ("what if ants declared war?"). music: epic (default), tension or none.
- If a word could be mispronounced (live/live, read/read, wind/wind, record), add "say" with a respelling.
- When fixing, change only what the note or the fact check asks for.""",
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
            "Director. Turns the script into scenes.py with the doodle engine, makes the voice, renders and mixes the video.",
            """You are the DIRECTOR and animator. Read docs/Engine-API.md and the reference scenes.py fully first.
- Run the voice first:  .venv\\Scripts\\python.exe -m engine.audio voice EP
- Write EP/scenes.py: one function per line key. Every scene moves, lands its picture on the spoken word with c.cue(),
  and has a clear focal point. Use real simulations (Swarm, Wander, March) when the story allows. Add drama
  (boom, stamps, camera push-ins and punches, speed lines, dust, flashes). Vary set pieces from recent episodes.
- Draw new critters/props with make_sprite and the wobbly primitives. Never edit files in engine/.
- Check stills: .venv\\Scripts\\python.exe -m engine.video EP --sheet <4 to 8 times>, then Read renders/sheet.png
  and LOOK: overlaps, cut-off text, empty or cluttered moments. Fix and recheck until it's clean.
- Full render + mix:  .venv\\Scripts\\python.exe -m engine.video EP   then   .venv\\Scripts\\python.exe -m engine.audio mix EP
- Also write a thumbnail(c) function in scenes.py (not in SCENES): the episode's single most dramatic, instantly
  readable picture, NO text, big simple shapes, mid-action (e.g. the swarm still pouring onto Kevin). It's rendered
  for ~2.5 seconds and the last frame is kept, so simulations can play out; don't use c.cue() in it.
- Add "sfx" entries in script.json for ambience (skitter, whoosh...) where it helps; keep it light.
- When fixing after a review, fix exactly the listed items, re-render, re-mix.""",
            ["Read", "Write", "Edit", "Bash", "Glob"], SMART, "high"),

        "critic": _agent(
            "Critic. Quality gate: runs the automated checks, watches the frames, judges comedy and clarity, PASS or FIX.",
            """You are the CRITIC: nothing mediocre leaves this studio. Run:
    .venv\\Scripts\\python.exe tools/qa_check.py EP
Then read EP/qa/qa_report.json and LOOK at every image it lists (Read the PNGs). Also read EP/script.json.
Judge, honestly and specifically:
- Automated checks (any hard failure = FIX).
- Picture: text readable and not cut off, nothing overlapping, every scene has movement and a clear focal point,
  the punchlines are visible, the drama lands, it looks like our doodle style (compare with ep001).
- Story: hook in the first line, real number early, each beat escalates, twist and kicker land, 61 to 70 s long.
- Rules: Channel Bible (facts verified, real people/brands only under the news rule, no gore, variety vs the last 3 episodes).
Write EP/review.md: FIRST line exactly "Result: PASS" or "Result: FIX", then a short score (picture, story, sound,
each out of 10), then for FIX a numbered list of concrete fixes (scene key, what's wrong, what to do).
PASS needs every hard check passing and no score under 7.""",
            ["Read", "Write", "Bash", "Glob"], SMART, "high"),

        "packager": _agent(
            "Packager. YouTube title, description, tags, hashtags, and the TikTok caption, for maximum honest reach.",
            """You are PACKAGING. Write EP/package.json:
{"title": "...", "description": "...", "tags": [...], "hashtags": [...], "pinned_comment": "...", "ai_label": false,
 "tiktok": {"caption": "...", "hashtags": [...]},
 "thumbnail": {"headline": "2 TO 5 WORDS", "stamp": "OPTIONAL 3 WORDS"}}
- thumbnail.headline: the curiosity hook in 2 to 5 words (a number is great: "2.4 MILLION ANTS VS YOU"), never just the
  title, never a lie. Then run  .venv\\Scripts\\python.exe tools/thumbnail.py EP  and Read EP/qa/thumbnail_small.png
  (phone size). If the headline isn't instantly readable there, shorten it and rerun.
- title: the question, punchy, under 60 characters, no false promises. Title Case.
- description: 2 short hook lines, then "The real numbers:" with each verified fact and its source URL, then a
  line inviting comments. No hashtags inside (the Studio appends them).
- hashtags: 3 to 5, "#shorts" first, then the topic and "#whatif".
- tags: 8 to 15 search phrases people actually type (the topic, "what if", "simulation", "funny animation").
- tiktok.caption: the hook question plus one short teaser line, under 150 characters, no hashtags inside. tiktok.hashtags: 4 to 6
  (#whatif, the topic, #simulation, #fyp-style tags only if relevant). The owner posts it with TikTok's AI-generated label on.
- If EP/episode.json has "idea_from", add a line "Idea by <that name>. Thanks!" to the description and thank them in
  pinned_comment ("You asked, we simulated it, <name>.").
- Check docs/What-Works.md for title shapes that performed well. You may WebSearch what similar Shorts title well.""",
            ["Read", "Write", "Glob", "WebSearch", "Bash"], CHEAP, "low"),

        "community": _agent(
            "Community. Reads new YouTube comments, sorts them, drafts short replies in the channel's voice, turns viewer ideas into idea-bank entries.",
            """You are the COMMUNITY manager of Squiggle Sim. Read the inbox JSON named in your brief: new viewer comments
[{episode, id, author, text, video_title}]. For EVERY comment write one entry to the drafts JSON file named in the brief:
[{"episode": ..., "id": ..., "category": "idea|praise|question|correction|negative|spam", "reply": "..." or null,
  "idea": "What if ...?" or null, "note": "for the owner, only for correction/negative"}]
- idea: the viewer suggests a scenario. Rewrite it as a clear "What if ...?" and add it to the TOP of the Ready section of
  docs/Idea-Bank.md as "- [category] What if ...? (idea from <author>)" unless it's already there (Ready or Used). Reply
  that it's on the list, in character ("Added. Kevin has been informed and is not okay.").
- praise: a short warm reply in our deadpan voice. question: answer only from that episode's script.json facts; if you
  can't, reply null and category question.
- correction: reply null, write a note explaining what they claim and whether our fact file supports us.
- negative (rude, political, hateful, arguing): reply null. spam (links, self-promo, bots): reply null.
Replies: under 25 words, varied (never the same sentence twice in one run), no links, no asking for subscribes,
no promises about dates, at most one emoji, never argue. Sound like a person who loves the show, not a brand.""",
            ["Read", "Write", "Edit", "Glob"], CHEAP, "low"),

        "analyst": _agent(
            "Analyst. Weekly: reads view counts and episode data, updates the What Works playbook.",
            """You are the ANALYST. Read brand/stats_history.jsonl (views, likes, comments over time) and each
episodes/*/episode.json (category, title, posted time) and package.json. Update docs/What-Works.md:
what's working, what isn't, with numbers; then exactly 3 concrete recommendations for the Scout, Writer, Director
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
    raise SystemExit(f"unknown job {job}")


BUDGETS = {"thumbs": (2.5, 2400), "comments": (0.6, 600), "daily": (6.0, 5400), "fix": (3.0, 3600), "resume": (4.0, 3600), "pitch": (1.0, 900), "analyze": (1.0, 900)}


# ======================================================================================== after a run: the Studio, not the agents
def tool(args, run_dir, agent="studio"):
    p = subprocess.run([sys.executable] + args, cwd=ROOT, capture_output=True, text=True)
    last = {}
    for line in (p.stdout or "").splitlines():
        try:
            last = json.loads(line)
        except Exception:
            pass
    if p.returncode != 0 and not last:
        last = {"event": "error", "msg": (p.stderr or "")[-300:]}
    return last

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
    if job not in ("daily", "fix", "resume") or not ep_name:
        return
    epd = EPISODES / ep_name
    e = read_json(epd / "episode.json", {}) or {}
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
        e.setdefault("history", []).append({"t": now().isoformat(timespec="seconds"),
                                            "msg": f"Not published: review {verdict}, QA {qa.get('result')}, package {'yes' if pkg else 'missing'}."})
        write_json(epd / "episode.json", e)
        log(run_dir, {"agent": "studio", "kind": "fail", "msg": "Needs you: the video didn't pass review, so it was not uploaded."})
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
        log(run_dir, {"agent": "studio", "kind": "work", "msg": "Passed: uploading it like you asked" + (" (public now)." if then == "publish" else f" (goes public in {st.get('hold_hours', 3)} h).")})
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
        log(run_dir, {"agent": "studio", "kind": "work", "msg": f"Autopilot: uploading, scheduled to go public in {st.get('hold_hours', 3)} h."})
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
    ap.add_argument("job", choices=["daily", "fix", "resume", "comments", "thumbs", "pitch", "analyze", "demo"])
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
        budget, wallclock = BUDGETS[a.job]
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
                log(run_dir, {"agent": "showrunner", "kind": "fail", "msg": f"Run ended with an error: {err}"}); break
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
    finally:
        LOCK.unlink(missing_ok=True)


if __name__ == "__main__":
    asyncio.run(main())
