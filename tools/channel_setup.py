"""One-time channel housekeeping through the YouTube API (no AI, no credits):

1. A public "every what-if" playlist with all our Shorts (oldest first). Its id goes into brand/settings.json as
   playlist_id, so every future upload is added to it automatically by youtube_publish.py.
2. Every weekly long video is linked from its source Short: a "Full version" line at the top of the Short's
   description, plus a comment on the Short with the link (pin it in Studio: the API can't pin).

    .venv\\Scripts\\python.exe tools/channel_setup.py
Safe to run again: it skips anything already done.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from youtube_publish import ROOT, SETTINGS, creds, say, settings, yt  # noqa: E402

PLAYLIST_TITLE = "Squiggle Sim: Every What If, Simulated"
PLAYLIST_DESC = ("Every Squiggle Sim what-if, from the first ant war on. A new doodle simulation every day. "
                 "Comment what we should simulate next!")


def episodes():
    out = []
    for f in sorted((ROOT / "episodes").glob("*/episode.json")):
        e = json.loads(f.read_text(encoding="utf-8"))
        out.append((f.parent, e))
    return out


def ensure_playlist(api, eps):
    st = settings()
    pid = st.get("playlist_id") or ""
    if not pid:
        r = api.playlists().insert(part="snippet,status", body={
            "snippet": {"title": PLAYLIST_TITLE, "description": PLAYLIST_DESC},
            "status": {"privacyStatus": "public"}}).execute()
        pid = r["id"]
        st["playlist_id"] = pid
        SETTINGS.write_text(json.dumps(st, indent=2), encoding="utf-8")
        say(event="playlist_created", id=pid)
    have, tok = set(), None
    while True:
        r = api.playlistItems().list(part="contentDetails", playlistId=pid, maxResults=50, pageToken=tok).execute()
        have |= {i["contentDetails"]["videoId"] for i in r.get("items", [])}
        tok = r.get("nextPageToken")
        if not tok:
            break
    added = 0
    for d, e in eps:
        y = e.get("youtube") or {}
        if not y.get("id") or y.get("file") == "long" or e.get("format") == "long" or y["id"] in have:
            continue
        if y.get("privacy") != "public" and not y.get("publish_at"):
            continue
        api.playlistItems().insert(part="snippet", body={"snippet": {
            "playlistId": pid, "resourceId": {"kind": "youtube#video", "videoId": y["id"]}}}).execute()
        added += 1
    say(event="playlist", id=pid, added=added, already=len(have))
    return pid


def source_of(long_ep):
    """The Short a weekly video was made from: an explicit 'source' field, else the Short with the same topic word."""
    src = long_ep.get("source") or long_ep.get("source_episode")
    if src:
        return src
    m = re.match(r"wk\d+-([a-z]+)", long_ep.get("id", ""))
    if m:
        for d, e in episodes():
            if d.name.startswith("ep") and m.group(1) in d.name:
                return d.name
    return None


def link_long_videos(api, eps):
    by_name = {d.name: (d, e) for d, e in eps}
    for d, e in eps:
        y = e.get("youtube") or {}
        if e.get("format") != "long" or not y.get("id"):
            continue
        src = source_of(e)
        if not src or src not in by_name:
            say(event="skip", msg=f"{d.name}: no source Short found"); continue
        sd, se = by_name[src]
        sid = (se.get("youtube") or {}).get("id")
        if not sid:
            continue
        url = f"https://youtu.be/{y['id']}"
        v = api.videos().list(part="snippet", id=sid).execute()["items"][0]
        sn = v["snippet"]
        if url not in sn.get("description", ""):
            sn["description"] = f"Full simulation (9+ min): {url}\n\n" + sn.get("description", "")
            body = {"id": sid, "snippet": {k: sn[k] for k in ("title", "description", "categoryId", "tags",
                                                             "defaultLanguage") if k in sn}}
            api.videos().update(part="snippet", body=body).execute()
            say(event="description_linked", short=src, long=d.name)
        cf = sd / "comments.json"
        data = json.loads(cf.read_text(encoding="utf-8")) if cf.exists() else {}
        if not data.get("full_version_comment"):
            text = f"Want the whole thing? The full simulation is here: {url}"
            r = api.commentThreads().insert(part="snippet", body={"snippet": {"videoId": sid, "topLevelComment": {
                "snippet": {"textOriginal": text}}}}).execute()
            data["full_version_comment"] = {"id": r["id"], "text": text}
            cf.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            say(event="comment_posted", short=src, comment=r["id"], note="pin it in YouTube Studio > Comments")


def main():
    c = creds()
    if not c:
        say(event="error", msg="YouTube isn't connected."); sys.exit(1)
    api = yt(c)
    eps = episodes()
    pid = ensure_playlist(api, eps)
    link_long_videos(api, eps)
    say(event="done", playlist=f"https://www.youtube.com/playlist?list={pid}")


if __name__ == "__main__":
    main()
