"""Upload an episode to YouTube, cancel a scheduled one, or pull view counts.

    .venv\\Scripts\\python.exe tools/youtube_publish.py status
    .venv\\Scripts\\python.exe tools/youtube_publish.py connect                 (opens your browser once to sign in)
    .venv\\Scripts\\python.exe tools/youtube_publish.py publish episodes/<id> [--now]
    .venv\\Scripts\\python.exe tools/youtube_publish.py cancel episodes/<id>    (back to private, schedule removed)
    .venv\\Scripts\\python.exe tools/youtube_publish.py stats                   (views/likes/comments for every upload)
    .venv\\Scripts\\python.exe tools/youtube_publish.py thumb episodes/<id>      (set renders/thumbnail.jpg on the uploaded video)

* YouTube's official Data API v3 (free; the default quota allows about 6 uploads a day).
* Secrets live in secrets/ (never shared): youtube_client_secret.json + youtube_token.json.
* WHO MAY PUBLISH: only you. Either your click in the Studio (WHATIF_OWNER_APPROVED=1), or Autopilot, which only
  you can switch on in the Studio (brand/settings.json "autopilot": true). The agent team never calls this.
* Autopilot uploads as private with a scheduled publish time (settings "hold_hours", default 3), so you can
  stop it in the Studio. --now publishes immediately.
* Google locks uploads from new, unaudited API projects to Private. The tool reads the status back and says so.
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECRETS = ROOT / "secrets"
CLIENT, TOKEN = SECRETS / "youtube_client_secret.json", SECRETS / "youtube_token.json"
SETTINGS = ROOT / "brand" / "settings.json"
ANALYTICS_SCOPE = "https://www.googleapis.com/auth/yt-analytics.readonly"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl",
          ANALYTICS_SCOPE]   # asked for on (re)connect; an older token without analytics keeps working for uploads


def say(**kw):
    print(json.dumps(kw, ensure_ascii=False), flush=True)


def settings():
    try:
        return json.loads(SETTINGS.read_text(encoding="utf-8"))
    except Exception:
        return {}


def creds(interactive=False):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    c = Credentials.from_authorized_user_file(str(TOKEN)) if TOKEN.exists() else None   # the token's own scopes
    if c and c.expired and c.refresh_token:
        try:
            c.refresh(Request()); TOKEN.write_text(c.to_json(), encoding="utf-8")
        except Exception:
            c = None
    if interactive and (not c or not c.valid or not has_analytics(c)):   # (re)connect also adds the analytics permission
        from google_auth_oauthlib.flow import InstalledAppFlow
        flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT), SCOPES)
        c = flow.run_local_server(port=0, prompt="consent", access_type="offline",
                                  authorization_prompt_message="Sign in here: {url}",
                                  success_message="What If Studio is connected to YouTube. You can close this tab.")
        SECRETS.mkdir(exist_ok=True); TOKEN.write_text(c.to_json(), encoding="utf-8")
    return c if c and c.valid else None


def yt(c):
    from googleapiclient.discovery import build
    return build("youtube", "v3", credentials=c, cache_discovery=False)


def has_analytics(c):
    return ANALYTICS_SCOPE in (getattr(c, "scopes", None) or [])


def analytics_rows(c, vids):
    """Watch-time numbers per video from the YouTube Analytics API: {video_id: {...}}. Empty without the scope."""
    if not vids or not has_analytics(c):
        return {}
    from googleapiclient.discovery import build
    ya = build("youtubeAnalytics", "v2", credentials=c, cache_discovery=False)
    end = datetime.date.today().isoformat()
    out = {}
    for metrics in ("views,engagedViews,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,shares,subscribersGained",
                    "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,shares,subscribersGained"):
        try:
            for i in range(0, len(vids), 50):
                r = ya.reports().query(ids="channel==MINE", startDate="2020-01-01", endDate=end, metrics=metrics,
                                       dimensions="video", filters="video==" + ",".join(vids[i:i + 50])).execute()
                cols = [h["name"] for h in r.get("columnHeaders", [])]
                for row in r.get("rows", []):
                    d = dict(zip(cols, row)); out[d.pop("video")] = d
            return out
        except Exception as err:   # engagedViews isn't available everywhere: retry without it
            last = err
    say(event="warning", msg=f"analytics query failed: {str(last)[:200]}")
    return out


def cmd_status():
    out = {"client_secret": CLIENT.exists(), "connected": False, "channel": None}
    if CLIENT.exists() and TOKEN.exists():
        try:
            c = creds()
            if c:
                it = (yt(c).channels().list(part="snippet", mine=True).execute().get("items") or [{}])[0]
                out.update(connected=True, analytics=has_analytics(c),
                           channel={"id": it.get("id"), "title": it.get("snippet", {}).get("title")})
        except Exception as e:
            out["error"] = str(e)[:300]
    say(**out)


def cmd_connect():
    if not CLIENT.exists():
        say(event="error", msg="Missing secrets/youtube_client_secret.json. Follow docs/YouTube-Connect.md first."); sys.exit(1)
    c = creds(interactive=True)
    say(event="connected")


def _allowed():
    return os.environ.get("WHATIF_OWNER_APPROVED") == "1" or settings().get("autopilot") is True


def public_time(st):
    """When a scheduled upload goes public: the next fixed daily time (settings publish_time, local clock) at least
    1 hour away; without one, now + hold_hours. Returns an RFC 3339 UTC string."""
    nowl = datetime.datetime.now().astimezone()
    pt = str(st.get("publish_time") or "").strip()
    if re.fullmatch(r"\d{1,2}:\d{2}", pt):
        hh, mm = (int(x) for x in pt.split(":"))
        when = nowl.replace(hour=hh, minute=mm, second=0, microsecond=0)
        while when < nowl + datetime.timedelta(hours=1):
            when += datetime.timedelta(days=1)
    else:
        when = nowl + datetime.timedelta(hours=float(st.get("hold_hours", 3)))
    return when.astimezone(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def youtube_chapters(ep, sc):
    """YouTube chapter list from the script's "chapter" lines: first at 0:00, at least 3, each 10 s+."""
    tl = json.loads((ep / "audio" / "timeline.json").read_text(encoding="utf-8"))
    start = {l["key"]: l["start"] for l in tl["lines"]}
    marks = []
    for l in sc.get("lines", []):
        if l.get("chapter") and l["key"] in start and (not marks or marks[-1][1] != l["chapter"]):
            marks.append([start[l["key"]], l["chapter"]])
    if not marks:
        return ""
    marks[0][0] = 0.0
    clean = [marks[0]]
    for t, name in marks[1:]:
        if t - clean[-1][0] >= 10:
            clean.append([t, name])
    if len(clean) < 3:
        return ""
    return "\n".join(f"{int(t // 60)}:{int(t % 60):02d} {name}" for t, name in clean)


def cmd_publish(ep, now_flag):
    if not _allowed():
        say(event="error", msg="Refused: publishing needs your click in the Studio or Autopilot switched on by you."); sys.exit(2)
    qa = json.loads((ep / "qa" / "qa_report.json").read_text(encoding="utf-8")) if (ep / "qa" / "qa_report.json").exists() else {}
    if qa.get("result") != "PASS" and os.environ.get("WHATIF_OWNER_APPROVED") != "1":
        say(event="error", msg="Refused: the episode hasn't passed review (qa/qa_report.json)."); sys.exit(2)
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload
    pkg = json.loads((ep / "package.json").read_text(encoding="utf-8"))
    epf = ep / "episode.json"
    e = json.loads(epf.read_text(encoding="utf-8")) if epf.exists() else {}
    sc = json.loads((ep / "script.json").read_text(encoding="utf-8")) if (ep / "script.json").exists() else {}
    long_form = sc.get("format") == "long"
    video = ep / "renders" / "final.mp4"
    cut = ep / "yt" / "renders" / "final.mp4"
    cut_qa = json.loads((ep / "yt" / "qa" / "qa_report.json").read_text(encoding="utf-8")) if (ep / "yt" / "qa" / "qa_report.json").exists() else {}
    if not long_form and cut.exists() and cut_qa.get("result") == "PASS":
        video = cut   # the short YouTube cut; TikTok keeps the full 61 s+ version
    c = creds()
    if not c:
        say(event="error", msg="YouTube isn't connected. Click Connect YouTube in the Studio first."); sys.exit(1)
    st = settings()
    tags, total = [], 0
    for t in pkg.get("tags", []):
        if total + len(t) + 2 > 480:
            break
        tags.append(t); total += len(t) + 2
    desc = pkg.get("description", "")
    if long_form:
        # the Studio's chapter list is the one source of truth: drop any the packager typed in, then add ours once
        desc = re.sub(r"(?im)^\s*chapters:?\s*\n(?:\s*\d{1,2}:\d{2}(?::\d{2})?\s+.*\n?)+", "", desc)
        desc = re.sub(r"(?m)^\s*\d{1,2}:\d{2}(?::\d{2})?\s+.*\n?", "", desc).strip()
        chapters = youtube_chapters(ep, sc)
        if chapters:
            desc = desc.rstrip() + "\n\nChapters:\n" + chapters
    site = st.get("website", "https://www.squigglesim.xyz")
    if site and site not in desc:   # every video links back to the website (traffic + search)
        desc = desc.rstrip() + f"\n\nMore simulations, the what-if machine and merch: {site}"
    if pkg.get("hashtags"):
        desc = desc.rstrip() + "\n\n" + " ".join(h if h.startswith("#") else "#" + h for h in pkg["hashtags"][:5])
    publish_at = None
    if not now_flag:
        publish_at = public_time(st)
    status = {"privacyStatus": "private" if publish_at else "public", "selfDeclaredMadeForKids": False,
              "containsSyntheticMedia": bool(pkg.get("ai_label", False))}
    if publish_at:
        status["publishAt"] = publish_at
    body = {"snippet": {"title": pkg["title"][:100], "description": desc[:4900], "tags": tags,
                        "categoryId": str(st.get("category_id", "24")), "defaultLanguage": "en", "defaultAudioLanguage": "en"},
            "status": status}
    say(event="start", title=pkg["title"], publish_at=publish_at)
    api = yt(c)
    req = api.videos().insert(part="snippet,status", body=body,
                              media_body=MediaFileUpload(str(video), chunksize=8 * 1024 * 1024, resumable=True, mimetype="video/mp4"))
    resp = None
    try:
        while resp is None:
            s, resp = req.next_chunk()
            if s:
                say(event="progress", pct=int(s.progress() * 100))
    except HttpError as err:
        say(event="error", msg=f"Upload failed: {err}"); sys.exit(1)
    vid = resp["id"]; url = f"https://www.youtube.com/watch?v={vid}" if long_form else f"https://www.youtube.com/shorts/{vid}"
    got = api.videos().list(part="status", id=vid).execute()["items"][0]["status"]
    locked = got.get("privacyStatus") == "private" and not got.get("publishAt")
    notes = []
    if st.get("playlist_id"):
        try:
            api.playlistItems().insert(part="snippet", body={"snippet": {"playlistId": st["playlist_id"],
                                       "resourceId": {"kind": "youtube#video", "videoId": vid}}}).execute()
            notes.append("added to the playlist")
        except HttpError as err:
            notes.append(f"playlist add failed: {str(err)[:150]}")
    now = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    e["youtube"] = {"id": vid, "url": url, "publish_at": got.get("publishAt") or publish_at, "privacy": got.get("privacyStatus"),
                    "locked_private": locked, "uploaded": now, "notes": notes,
                    "file": "long" if long_form else ("youtube cut" if video == cut else "full")}
    e["stage"] = "scheduled" if (publish_at and not locked) else ("locked_private" if locked else "posted")
    e.setdefault("history", []).append({"t": now, "msg": f"Uploaded to YouTube ({e['stage']}): {url}"})
    epf.write_text(json.dumps(e, indent=2, ensure_ascii=False), encoding="utf-8")
    jpg, pkgf = ep / "renders" / "thumbnail.jpg", ep / "package.json"
    if not jpg.exists() or (pkgf.exists() and pkgf.stat().st_mtime > jpg.stat().st_mtime):   # missing or made before the headline
        subprocess.run([sys.executable, str(Path(__file__).with_name("thumbnail.py")), str(ep)], capture_output=True)
    tr = set_thumbnail(api, ep, vid)          # best effort: never fails the upload
    if tr["ok"] and not long_form:
        # Shorts: YouTube sometimes swaps a thumbnail set right after processing back to an auto frame (ep015).
        # Setting it again a couple of minutes later makes it stick.
        import time
        time.sleep(150)
        tr2 = set_thumbnail(api, ep, vid, wait_s=60)
        if not tr2["ok"]:
            notes.append("thumbnail (2nd set): " + tr2["msg"])
    if tr["ok"]:
        e["thumbnail_set"] = datetime.datetime.now().isoformat(timespec="seconds")
    else:
        notes.append("thumbnail: " + tr["msg"])
    epf.write_text(json.dumps(e, indent=2, ensure_ascii=False), encoding="utf-8")
    if long_form and not locked:   # link the new long video from its source Short (description + comment)
        subprocess.run([sys.executable, str(Path(__file__).with_name("channel_setup.py"))], capture_output=True)
    if not locked:   # add it to squigglesim.xyz (GitHub commit -> Vercel redeploys)
        try:
            r = subprocess.run([sys.executable, str(Path(__file__).with_name("site_update.py"))], capture_output=True, text=True, timeout=240)
            last = [json.loads(l) for l in r.stdout.splitlines() if l.startswith("{")][-1:] or [{}]
            if last[0].get("event") == "site_updated":
                notes.append("added to squigglesim.xyz")
            elif last[0].get("event") in ("error", "skip") or r.returncode:
                notes.append("website not updated: " + str(last[0].get("msg") or r.stderr[-200:]))
        except Exception as err:
            notes.append(f"website not updated: {err}")
    say(event="done", id=vid, url=url, stage=e["stage"], locked_private=locked, notes=notes, thumbnail=tr["ok"])


def set_thumbnail(api, ep, vid, wait_s=300):
    """Wait until YouTube has processed the upload (Shorts ignore thumbnails set earlier), then set renders/thumbnail.jpg."""
    import time
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload
    jpg = ep / "renders" / "thumbnail.jpg"
    if not jpg.exists():
        return {"ok": False, "msg": "no renders/thumbnail.jpg yet"}
    t0 = time.time()
    while time.time() - t0 < wait_s:
        st = api.videos().list(part="status", id=vid).execute()["items"][0]["status"]
        if st.get("uploadStatus") == "processed":
            break
        time.sleep(15)
    else:
        return {"ok": False, "msg": "YouTube is still processing the video; the daily run will set the thumbnail later"}
    try:
        api.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(jpg), mimetype="image/jpeg")).execute()
    except HttpError as err:
        msg = str(err)
        if "403" in msg or "forbidden" in msg.lower():
            msg = "YouTube refused the custom thumbnail: verify the channel by phone at https://www.youtube.com/verify, then try again"
        return {"ok": False, "msg": msg[:300]}
    return {"ok": True}

def cmd_thumb(ep):
    epf = ep / "episode.json"
    e = json.loads(epf.read_text(encoding="utf-8"))
    vid = (e.get("youtube") or {}).get("id")
    c = creds()
    if not (vid and c):
        say(event="error", msg="Not uploaded yet, or YouTube isn't connected."); sys.exit(1)
    r = set_thumbnail(yt(c), ep, vid)
    if r["ok"]:
        e["thumbnail_set"] = datetime.datetime.now().isoformat(timespec="seconds")
        epf.write_text(json.dumps(e, indent=2, ensure_ascii=False), encoding="utf-8")
        say(event="thumbnail_set", id=vid)
    else:
        say(event="error", msg=r["msg"]); sys.exit(1)

def cmd_cancel(ep):
    epf = ep / "episode.json"
    e = json.loads(epf.read_text(encoding="utf-8"))
    vid = (e.get("youtube") or {}).get("id")
    c = creds()
    if not (vid and c):
        say(event="error", msg="Nothing uploaded for this episode, or YouTube isn't connected."); sys.exit(1)
    api = yt(c)
    cur = api.videos().list(part="status", id=vid).execute()["items"][0]["status"]
    api.videos().update(part="status", body={"id": vid, "status": {"privacyStatus": "private",
                        "selfDeclaredMadeForKids": cur.get("selfDeclaredMadeForKids", False)}}).execute()
    e["stage"] = "held"; e["youtube"]["publish_at"] = None; e["youtube"]["privacy"] = "private"
    e.setdefault("history", []).append({"t": datetime.datetime.now().isoformat(timespec="seconds"), "msg": "Stopped by the owner: kept private."})
    epf.write_text(json.dumps(e, indent=2, ensure_ascii=False), encoding="utf-8")
    say(event="cancelled", id=vid)


def cmd_stats():
    c = creds()
    if not c:
        say(event="error", msg="YouTube isn't connected."); sys.exit(1)
    api = yt(c)
    rows = []
    vids = []
    for epf in sorted((ROOT / "episodes").glob("*/episode.json")):
        v = (json.loads(epf.read_text(encoding="utf-8")).get("youtube") or {}).get("id")
        if v:
            vids.append(v)
    an = analytics_rows(c, vids)
    for epf in sorted((ROOT / "episodes").glob("*/episode.json")):
        e = json.loads(epf.read_text(encoding="utf-8"))
        vid = (e.get("youtube") or {}).get("id")
        if not vid:
            continue
        items = api.videos().list(part="statistics,status", id=vid).execute().get("items", [])
        if not items:
            continue
        s = items[0]["statistics"]
        stat = {k: int(s.get(k, 0)) for k in ("viewCount", "likeCount", "commentCount")}
        stat["privacy"] = items[0]["status"].get("privacyStatus")
        stat["checked"] = datetime.datetime.now().isoformat(timespec="seconds")
        a = an.get(vid)
        if a:
            stat["avg_view_seconds"] = round(float(a.get("averageViewDuration", 0)), 1)
            stat["avg_percent_viewed"] = round(float(a.get("averageViewPercentage", 0)), 1)
            stat["shares"] = int(a.get("shares", 0)); stat["subs_gained"] = int(a.get("subscribersGained", 0))
            if a.get("views") and a.get("engagedViews") is not None:   # Shorts: share of views that didn't swipe away
                stat["stayed_percent"] = round(100.0 * float(a["engagedViews"]) / float(a["views"]), 1)
        e["stats"] = stat
        if stat["privacy"] == "public" and e.get("stage") in ("scheduled", "locked_private"):
            e["stage"] = "posted"
        epf.write_text(json.dumps(e, indent=2, ensure_ascii=False), encoding="utf-8")
        rows.append({"episode": epf.parent.name, "title": e.get("title"), **stat})
    with open(ROOT / "brand" / "stats_history.jsonl", "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    say(event="stats", videos=len(rows), rows=rows, analytics=bool(an),
        note=None if has_analytics(c) else "No watch-time data: reconnect YouTube in the Studio to allow analytics.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["status", "connect", "publish", "cancel", "stats", "thumb"])
    ap.add_argument("episode", nargs="?")
    ap.add_argument("--now", action="store_true")
    a = ap.parse_args()
    if a.cmd == "status": cmd_status()
    elif a.cmd == "connect": cmd_connect()
    elif a.cmd == "stats": cmd_stats()
    elif a.cmd == "cancel": cmd_cancel(Path(a.episode).resolve())
    elif a.cmd == "thumb": cmd_thumb(Path(a.episode).resolve())
    else: cmd_publish(Path(a.episode).resolve(), a.now)


if __name__ == "__main__":
    main()
