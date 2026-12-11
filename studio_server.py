"""
What If Studio: the local control center for the daily video team.

Start it:   double-click "What If Studio.bat"   (or  .\\run.ps1 studio)
Then open:  http://127.0.0.1:8790

Only listens on this computer. It starts/stops team runs, streams their progress, shows every episode and its
YouTube status, and holds the switches only you control: Autopilot, Pause, the daily time and the AI cap.
"""
import datetime
import json
import os
import pathlib
import re
import subprocess
import sys
import threading

import logging

import uvicorn
from starlette.applications import Starlette
from starlette.responses import FileResponse, HTMLResponse, JSONResponse
from starlette.routing import Route

ROOT = pathlib.Path(__file__).resolve().parent
RUNS, EPISODES, BRAND, DOCS = ROOT / "runs", ROOT / "episodes", ROOT / "brand", ROOT / "docs"
SETTINGS = BRAND / "settings.json"
IDEAS = DOCS / "Idea-Bank.md"
UI = ROOT / "studio" / "studio.html"
PY = sys.executable
HOST, PORT = "127.0.0.1", 8790
TASK = "WhatIfStudio Daily"
sys.path.insert(0, str(ROOT))
from studio_team import DEFAULT_SETTINGS  # noqa: E402

class _QuietDisconnects(logging.Filter):
    """Windows prints a scary but harmless traceback whenever the browser drops a connection
    (skipping around in a video, refreshing the page). Hide just those."""
    def filter(self, record):
        e = record.exc_info[1] if record.exc_info else None
        return not isinstance(e, (ConnectionResetError, ConnectionAbortedError))

logging.getLogger("asyncio").addFilter(_QuietDisconnects())

RUN = {"proc": None, "run_id": None, "job": None, "started": None}
YT = {"status": None, "checked": None}
LOCK = threading.Lock()

CREW = [
    ("showrunner", "Showrunner", "plans the day, hands out work"),
    ("scout", "Scout", "picks the idea"),
    ("writer", "Writer", "writes the jokes + numbers"),
    ("fact_checker", "Fact Checker", "verifies every number"),
    ("director", "Director", "draws, animates, renders"),
    ("critic", "Critic", "quality gate: PASS or FIX"),
    ("packager", "Packager", "title, tags, hashtags"),
    ("community", "Community", "answers comments, collects ideas"),
    ("analyst", "Analyst", "weekly: what works"),
    ("studio", "Studio", "uploads (only if you allow)"),
]
STAGES = [("script", "Script"), ("factcheck", "Fact check"), ("directing", "Animating"), ("review", "Review"),
          ("packaging", "Packaging"), ("ready", "Ready"), ("scheduled", "Scheduled"), ("locked_private", "Uploaded (private)"),
          ("posted", "Posted"), ("needs_you", "Needs you"), ("held", "Held"), ("failed", "Failed")]
JOBS = {"render": "Re-render (no AI)", "weekly": "Make this week's long video", "thumbs": "Make missing thumbnails", "comments": "Check comments", "daily": "Make today's video", "resume": "Finish a stuck video", "pitch": "Refill idea bank", "analyze": "Weekly analysis", "fix": "Fix with a note", "demo": "Demo (free)"}


def now():
    return datetime.datetime.now()

def read_json(p, default=None):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8-sig"))
    except Exception:
        return default

def write_json(p, data):
    pathlib.Path(p).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

def settings():
    s = dict(DEFAULT_SETTINGS); s.update(read_json(SETTINGS, {}) or {}); return s

def run_log(run_id):
    p = RUNS / run_id / "run_log.jsonl"
    out = []
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except Exception:
                pass
    return out

def all_runs():
    rs = []
    for d in sorted(RUNS.glob("*"), reverse=True):
        if d.is_dir() and (d / "run.json").exists():
            m = read_json(d / "run.json", {})
            lg = run_log(d.name)
            m["cost"] = round(sum(float(e.get("cost", 0)) for e in lg if e.get("kind") == "result"), 2)
            m["last"] = lg[-1] if lg else None
            rs.append(m)
    return rs

def spend(days):
    cut = now() - datetime.timedelta(days=days)
    total = 0.0
    for m in all_runs():
        try:
            if datetime.datetime.fromisoformat(m["started"]) >= cut:
                total += m["cost"]
        except Exception:
            pass
    return round(total, 2)

def running():
    with LOCK:
        p = RUN["proc"]
        return bool(p and p.poll() is None)

def episode_list():
    out = []
    dirs = [d for d in EPISODES.iterdir() if d.is_dir() and re.match(r"(ep|wk)\d", d.name)]
    def when(d):
        e = read_json(d / "episode.json", {}) or {}
        return e.get("created") or ""
    for d in sorted(dirs, key=lambda d: (when(d), d.name), reverse=True):
        e = read_json(d / "episode.json", {}) or {}
        sc = read_json(d / "script.json", {}) or {}
        pkg = read_json(d / "package.json", {}) or {}
        out.append({"id": d.name, "title": pkg.get("title") or e.get("title") or sc.get("question") or d.name,
                    "question": sc.get("question"), "category": e.get("category"), "stage": e.get("stage", "ready" if (d / "renders" / "final.mp4").exists() else "script"),
                    "review": e.get("review"), "qa": e.get("qa"), "youtube": e.get("youtube"), "stats": e.get("stats"),
                    "video": f"/file?p=episodes/{d.name}/renders/final.mp4" if (d / "renders" / "final.mp4").exists() else None,
                    "thumb": f"/file?p=episodes/{d.name}/renders/thumbnail.jpg&v={int((d / 'renders' / 'thumbnail.jpg').stat().st_mtime)}" if (d / "renders" / "thumbnail.jpg").exists() else None,
                    "thumbnail_set": e.get("thumbnail_set"),
                    "long": sc.get("format") == "long", "weekly_format": e.get("weekly_format"),
                    "yt_video": f"/file?p=episodes/{d.name}/yt/renders/final.mp4" if (d / "yt" / "renders" / "final.mp4").exists() else None,
                    "yt_seconds": round((read_json(d / "yt" / "audio" / "timeline.json", {}) or {}).get("total", 0) + 1.2, 1) if (d / "yt" / "audio" / "timeline.json").exists() else None,
                    "created": e.get("created"), "tiktok": pkg.get("tiktok"), "tiktok_posted": e.get("tiktok_posted"),
                    "seconds": round((read_json(d / "audio" / "timeline.json", {}) or {}).get("total", 0) + 1.2, 1)})
    return out

def schedule_status():
    if os.name != "nt":
        return {"installed": False, "next": None, "note": "Windows only"}
    r = subprocess.run(["schtasks", "/Query", "/TN", TASK, "/FO", "LIST"], capture_output=True, text=True)
    if r.returncode != 0:
        return {"installed": False, "next": None}
    m = re.search(r"Next Run Time:\s*(.+)", r.stdout)
    return {"installed": True, "next": m.group(1).strip() if m else None}

def ps(target):
    return subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "run.ps1"), target],
                          cwd=ROOT, capture_output=True, text=True)

def yt_status(force=False):
    if force or YT["status"] is None or (now() - YT["checked"]).seconds > 600:
        r = subprocess.run([PY, "tools/youtube_publish.py", "status"], cwd=ROOT, capture_output=True, text=True)
        try:
            YT["status"] = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            YT["status"] = {"connected": False, "error": (r.stderr or "")[-200:]}
        YT["checked"] = now()
    return YT["status"]


# ------------------------------------------------------------------------------------------------ routes
async def index(request):
    return HTMLResponse(UI.read_text(encoding="utf-8"))

async def api_state(request):
    runs = all_runs()
    cur = runs[0] if runs else None
    live = running()
    crew = {k: {"state": "idle", "msg": ""} for k, _, _ in CREW}
    log = run_log(cur["id"]) if cur else []
    for e in log:
        a = e.get("agent")
        if a in crew:
            crew[a] = {"state": {"dispatch": "working", "work": "working", "start": "working"}.get(e["kind"], e["kind"]), "msg": e.get("msg", "")}
    if not live:
        for v in crew.values():
            if v["state"] == "working":
                v["state"] = "idle"
    eps = episode_list()
    week = [e for e in eps if (e.get("youtube") or {}).get("uploaded", "") >= (now() - datetime.timedelta(days=7)).isoformat()]
    return JSONResponse({
        "now": now().isoformat(timespec="seconds"), "running": live, "run": cur, "log": log[-80:],
        "crew": [{"id": k, "name": n, "job": j, **crew[k]} for k, n, j in CREW],
        "settings": settings(), "schedule": schedule_status(), "youtube": yt_status(),
        "spend": {"today": spend(1), "week": spend(7)}, "episodes": eps[:30], "uploaded_this_week": len(week),
        "stages": dict(STAGES), "jobs": JOBS,
    })

async def api_runs(request):
    return JSONResponse(all_runs()[:50])

async def api_run(request):
    return JSONResponse({"meta": read_json(RUNS / request.query_params["id"] / "run.json", {}), "log": run_log(request.query_params["id"])})

async def api_start(request):
    b = await request.json()
    job = b.get("job")
    if job not in JOBS:
        return JSONResponse({"error": "unknown job"}, 400)
    if running():
        return JSONResponse({"error": "A run is already in progress."}, 409)
    run_id = f"{now():%m%d-%H%M%S}-{job}"
    args = [PY, "studio_team.py", job, "--run", run_id]
    for k in ("episode", "note", "theme", "then"):
        if b.get(k):
            args += [f"--{k}", str(b[k])]
    if job == "pitch":
        args += ["--count", str(int(b.get("count", 10)))]
    with LOCK:
        RUN.update(proc=subprocess.Popen(args, cwd=ROOT), run_id=run_id, job=job, started=now())
    return JSONResponse({"ok": True, "run": run_id})

async def api_stop(request):
    with LOCK:
        p = RUN["proc"]
    if p and p.poll() is None:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
        else:
            p.terminate()
        (RUNS / ".lock").unlink(missing_ok=True)
        if RUN["run_id"]:
            with open(RUNS / RUN["run_id"] / "run_log.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps({"t": now().isoformat(timespec="seconds"), "agent": "studio", "kind": "fail", "msg": "Stopped by you."}) + "\n")
    return JSONResponse({"ok": True})

async def api_episode(request):
    eid = request.query_params["id"]
    d = EPISODES / eid
    if not d.is_dir():
        return JSONResponse({"error": "not found"}, 404)
    txt = lambda n: (d / n).read_text(encoding="utf-8-sig") if (d / n).exists() else None
    return JSONResponse({"id": eid, "episode": read_json(d / "episode.json", {}), "script": read_json(d / "script.json"),
                         "package": read_json(d / "package.json"), "qa": read_json(d / "qa" / "qa_report.json"),
                         "review": txt("review.md"), "fact_check": txt("fact_check.md"),
                         "video": f"/file?p=episodes/{eid}/renders/final.mp4" if (d / "renders" / "final.mp4").exists() else None,
                         "sheet": f"/file?p=episodes/{eid}/qa/sheet.png" if (d / "qa" / "sheet.png").exists() else None,
                         "thumb": f"/file?p=episodes/{eid}/renders/thumbnail.jpg" if (d / "renders" / "thumbnail.jpg").exists() else None})

async def api_episode_action(request):
    b = await request.json()
    eid, act = b.get("id"), b.get("action")
    d = EPISODES / str(eid)
    if not d.is_dir():
        return JSONResponse({"error": "not found"}, 404)
    if act in ("publish_now", "schedule"):
        env = dict(os.environ, WHATIF_OWNER_APPROVED="1")
        args = [PY, "tools/youtube_publish.py", "publish", f"episodes/{eid}"] + (["--now"] if act == "publish_now" else [])
        r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, env=env)
    elif act == "cancel":
        r = subprocess.run([PY, "tools/youtube_publish.py", "cancel", f"episodes/{eid}"], cwd=ROOT, capture_output=True, text=True)
    elif act == "thumbnail":
        r = subprocess.run([PY, "tools/thumbnail.py", f"episodes/{eid}"], cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0:
            return JSONResponse({"event": "error", "msg": (r.stderr or "")[-300:]})
        e = read_json(d / "episode.json", {}) or {}
        if (e.get("youtube") or {}).get("id"):
            r = subprocess.run([PY, "tools/youtube_publish.py", "thumb", f"episodes/{eid}"], cwd=ROOT, capture_output=True, text=True)
    elif act == "tiktok_posted":
        e = read_json(d / "episode.json", {}); e["tiktok_posted"] = now().isoformat(timespec="seconds")
        e.setdefault("history", []).append({"t": e["tiktok_posted"], "msg": "Posted on TikTok (by you)."})
        write_json(d / "episode.json", e)
        return JSONResponse({"ok": True})
    elif act == "mark_posted":
        e = read_json(d / "episode.json", {}); e["stage"] = "posted"; write_json(d / "episode.json", e)
        return JSONResponse({"ok": True})
    else:
        return JSONResponse({"error": "unknown action"}, 400)
    lines = [l for l in (r.stdout or "").splitlines() if l.strip()]
    try:
        last = json.loads(lines[-1]) if lines else {"event": "error", "msg": (r.stderr or "")[-300:]}
    except Exception:
        last = {"event": "error", "msg": lines[-1][-300:]}
    if act == "publish_now" and last.get("event") == "done" and not last.get("locked_private"):
        subprocess.run([PY, "tools/youtube_comments.py", "first", f"episodes/{eid}"], cwd=ROOT, capture_output=True, text=True)
    return JSONResponse(last)

async def api_settings(request):
    if request.method == "POST":
        b = await request.json()
        s = settings()
        old_time = s.get("daily_time")
        for k in ("autopilot", "paused", "auto_reply"):
            if k in b:
                s[k] = bool(b[k])
        if "daily_time" in b and re.match(r"^\d{2}:\d{2}$", str(b["daily_time"])):
            s["daily_time"] = b["daily_time"]
        if "publish_time" in b and (b["publish_time"] == "" or re.match(r"^\d{2}:\d{2}$", str(b["publish_time"]))):
            s["publish_time"] = b["publish_time"]
        if "weekly_day" in b and str(b["weekly_day"]) in ("off", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"):
            s["weekly_day"] = str(b["weekly_day"])
        for k, lo, hi in (("hold_hours", 0, 48), ("daily_cap", 0.5, 50), ("reply_cap", 0, 100), ("weekly_cap", 2, 60)):
            if k in b:
                s[k] = max(lo, min(hi, float(b[k])))
        for k in ("playlist_id", "channel_name"):
            if k in b:
                s[k] = str(b[k])[:120]
        write_json(SETTINGS, s)
        if s["daily_time"] != old_time and schedule_status().get("installed"):
            ps("schedule")
    return JSONResponse(settings())

async def api_schedule(request):
    b = await request.json()
    r = ps("schedule" if b.get("on") else "unschedule")
    return JSONResponse({"ok": r.returncode == 0, "out": (r.stdout + r.stderr)[-400:], **schedule_status()})

async def api_youtube(request):
    b = await request.json() if request.method == "POST" else {}
    if b.get("setup"):   # one-time playlist + long-video links (tools/channel_setup.py)
        r = subprocess.run([PY, "tools/channel_setup.py"], cwd=ROOT, capture_output=True, text=True)
        lines = [json.loads(l) for l in r.stdout.splitlines() if l.startswith("{")]
        return JSONResponse({"ok": r.returncode == 0, "events": lines, "err": (r.stderr or "")[-400:]})
    if b.get("connect"):
        subprocess.Popen([PY, "tools/youtube_publish.py", "connect"], cwd=ROOT)
        return JSONResponse({"ok": True, "msg": "Your browser will open Google sign-in."})
    return JSONResponse(yt_status(force=True))

async def api_ideas(request):
    text = IDEAS.read_text(encoding="utf-8")
    if request.method == "POST":
        b = await request.json()
        idea = re.sub(r"\s+", " ", str(b.get("idea", ""))).strip()[:200]
        cat = re.sub(r"[^a-z ]", "", str(b.get("category", "owner")).lower())[:20] or "owner"
        if idea:
            text = text.replace("## Ready\n", f"## Ready\n- [{cat}] {idea} (from the owner: do this one soon)\n", 1)
            IDEAS.write_text(text, encoding="utf-8")
    ready = re.search(r"## Ready\n(.*?)(\n## |\Z)", text, re.S)
    used = re.search(r"## Used\n(.*?)(\n## |\Z)", text, re.S)
    lines = lambda m: [l[2:].strip() for l in (m.group(1).splitlines() if m else []) if l.startswith("- ")]
    return JSONResponse({"ready": lines(ready), "used": lines(used)})

async def api_comments(request):
    todo, done, pins = [], [], []
    for cf in sorted(EPISODES.glob("*/comments.json"), reverse=True):
        data = read_json(cf, {}) or {}
        ep = cf.parent.name
        vid = data.get("video_id") or ((read_json(cf.parent / "episode.json", {}) or {}).get("youtube") or {}).get("id")
        title = (read_json(cf.parent / "package.json", {}) or {}).get("title") or ep
        studio = f"https://studio.youtube.com/video/{vid}/comments" if vid else None
        fc = data.get("first_comment")
        if fc and not fc.get("pinned"):
            pins.append({"episode": ep, "title": title, "text": fc.get("text"), "studio": studio})
        for it in (data.get("items") or {}).values():
            row = {**it, "episode": ep, "title": title, "studio": studio,
                   "link": f"https://www.youtube.com/watch?v={vid}&lc={it['id']}" if vid else None}
            (todo if it.get("status") in ("new", "drafted", "flagged") else done).append(row)
    order = {"flagged": 0, "drafted": 1, "new": 2}
    todo.sort(key=lambda r: (order.get(r.get("status"), 3), r.get("published") or ""), reverse=False)
    done.sort(key=lambda r: r.get("sent") or r.get("published") or "", reverse=True)
    return JSONResponse({"todo": todo, "done": done[:15], "pins": pins})

async def api_comment_action(request):
    b = await request.json()
    ep, cid, act = str(b.get("episode", "")), str(b.get("id", "")), b.get("action")
    cf = EPISODES / ep / "comments.json"
    data = read_json(cf, {}) or {}
    if act == "pinned":
        if data.get("first_comment"):
            data["first_comment"]["pinned"] = True; write_json(cf, data)
        return JSONResponse({"ok": True})
    it = (data.get("items") or {}).get(cid)
    if not it:
        return JSONResponse({"error": "comment not found"}, 404)
    if act == "skip":
        it["status"] = "skipped"; write_json(cf, data); return JSONResponse({"ok": True})
    if act == "send":
        text = str(b.get("text") or it.get("draft") or "").strip()[:500]
        if not text:
            return JSONResponse({"error": "Write a reply first."}, 400)
        it["draft"] = text; write_json(cf, data)
        env = dict(os.environ, WHATIF_OWNER_APPROVED="1")
        r = subprocess.run([PY, "tools/youtube_comments.py", "send", f"episodes/{ep}", cid, text], cwd=ROOT, capture_output=True, text=True, env=env)
        lines = [l for l in (r.stdout or "").splitlines() if l.strip()]
        try:
            return JSONResponse(json.loads(lines[-1]))
        except Exception:
            return JSONResponse({"event": "error", "msg": (r.stderr or "")[-300:]})
    return JSONResponse({"error": "unknown action"}, 400)

async def api_doc(request):
    name = request.query_params.get("name", "")
    p = (DOCS / name).resolve()
    if p.parent != DOCS.resolve() or p.suffix != ".md" or not p.exists():
        return JSONResponse({"error": "not found"}, 404)
    return JSONResponse({"name": name, "text": p.read_text(encoding="utf-8")})

async def raw_file(request):
    rel = request.query_params.get("p", "")
    p = (ROOT / rel).resolve()
    ok_roots = [(ROOT / x).resolve() for x in ("episodes", "engine/fonts", "brand/art")]
    if not any(r in p.parents for r in ok_roots) or not p.is_file():
        return JSONResponse({"error": "not allowed"}, 403)
    return FileResponse(p)


app = Starlette(routes=[
    Route("/", index),
    Route("/api/state", api_state),
    Route("/api/runs", api_runs),
    Route("/api/run", api_run),
    Route("/api/start", api_start, methods=["POST"]),
    Route("/api/stop", api_stop, methods=["POST"]),
    Route("/api/episode", api_episode),
    Route("/api/episode/action", api_episode_action, methods=["POST"]),
    Route("/api/settings", api_settings, methods=["GET", "POST"]),
    Route("/api/schedule", api_schedule, methods=["POST"]),
    Route("/api/youtube", api_youtube, methods=["GET", "POST"]),
    Route("/api/ideas", api_ideas, methods=["GET", "POST"]),
    Route("/api/doc", api_doc),
    Route("/api/comments", api_comments),
    Route("/api/comments/action", api_comment_action, methods=["POST"]),
    Route("/file", raw_file),
])

if __name__ == "__main__":
    for d in (RUNS, EPISODES, BRAND):
        d.mkdir(exist_ok=True)
    if not SETTINGS.exists():
        write_json(SETTINGS, DEFAULT_SETTINGS)
    print(f"What If Studio: http://{HOST}:{PORT}")
    uvicorn.run(app, host=HOST, port=PORT, log_level="warning")
