"""YouTube comments: read them, post our first comment, send replies.

    .venv\\Scripts\\python.exe tools/youtube_comments.py fetch                 new comments on every uploaded video -> episodes/<id>/comments.json
    .venv\\Scripts\\python.exe tools/youtube_comments.py first episodes/<id>   post the package's first comment (once per video)
    .venv\\Scripts\\python.exe tools/youtube_comments.py send episodes/<id> <comment id>   send one drafted reply (owner click)
    .venv\\Scripts\\python.exe tools/youtube_comments.py send-auto             send safe drafted replies (only if Auto-reply is on)

comments.json items: {id, author, author_channel, text, published, likes, category, draft, status, reply_id}
status: new -> drafted | flagged | skipped -> sent.   Categories the agent assigns: idea, praise, question, correction,
negative, spam. Auto-reply only ever sends idea / praise / question drafts, capped per day (settings "reply_cap").
YouTube's API can't heart, like or pin comments: the Studio links each comment to YouTube Studio for that.
"""
import datetime
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from youtube_publish import creds, yt, settings, say  # noqa: E402

EPISODES = ROOT / "episodes"
SAFE = {"idea", "praise", "question"}


def load(ep):
    p = ep / "comments.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {"items": {}, "first_comment": None}


def save(ep, data):
    (ep / "comments.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")


def uploaded():
    for epf in sorted(EPISODES.glob("*/episode.json")):
        e = json.loads(epf.read_text(encoding="utf-8"))
        vid = (e.get("youtube") or {}).get("id")
        if vid:
            yield epf.parent, e, vid


def api_or_die():
    c = creds()
    if not c:
        say(event="error", msg="YouTube isn't connected."); sys.exit(1)
    return yt(c)


def my_channel(api):
    return api.channels().list(part="id", mine=True).execute()["items"][0]["id"]


def cmd_fetch():
    api = api_or_die()
    me = my_channel(api)
    new = 0
    for ep, e, vid in uploaded():
        data = load(ep)
        items = data["items"]
        token = None
        while True:
            try:
                r = api.commentThreads().list(part="snippet,replies", videoId=vid, maxResults=100, order="time",
                                              textFormat="plainText", pageToken=token).execute()
            except Exception as err:      # comments disabled, video private, etc.
                say(event="skip", episode=ep.name, msg=str(err)[:160]); break
            for th in r.get("items", []):
                top = th["snippet"]["topLevelComment"]
                sn = top["snippet"]
                author_ch = (sn.get("authorChannelId") or {}).get("value")
                if author_ch == me:
                    continue                      # our own first comment
                replied = any((rp["snippet"].get("authorChannelId") or {}).get("value") == me
                              for rp in (th.get("replies") or {}).get("comments", []))
                cid = top["id"]
                if cid not in items:
                    items[cid] = {"id": cid, "author": sn.get("authorDisplayName"), "author_channel": author_ch,
                                  "text": sn.get("textDisplay", "")[:1500], "published": sn.get("publishedAt"),
                                  "likes": sn.get("likeCount", 0), "status": "sent" if replied else "new",
                                  "category": None, "draft": None, "reply_id": None}
                    new += 0 if replied else 1
                else:
                    items[cid]["likes"] = sn.get("likeCount", 0)
                    if replied and items[cid]["status"] != "sent":
                        items[cid]["status"] = "sent"
            token = r.get("nextPageToken")
            if not token:
                break
        data["video_id"] = vid
        save(ep, data)
    say(event="fetched", new=new)


def cmd_first(ep):
    data = load(ep)
    if data.get("first_comment"):
        say(event="skip", msg="first comment already posted"); return
    pkg = json.loads((ep / "package.json").read_text(encoding="utf-8"))
    text = (pkg.get("pinned_comment") or "").strip()
    e = json.loads((ep / "episode.json").read_text(encoding="utf-8"))
    vid = (e.get("youtube") or {}).get("id")
    if not (text and vid):
        say(event="skip", msg="no first comment text or no upload"); return
    api = api_or_die()
    r = api.commentThreads().insert(part="snippet", body={"snippet": {"videoId": vid, "topLevelComment": {
        "snippet": {"textOriginal": text}}}}).execute()
    data["first_comment"] = {"id": r["id"], "text": text, "posted": datetime.datetime.now().isoformat(timespec="seconds"), "pinned": False}
    save(ep, data)
    say(event="first_comment", id=r["id"], text=text)


def _send(api, ep, data, cid, text=None):
    it = data["items"][cid]
    body = (text or it.get("draft") or "").strip()
    if not body:
        return False
    r = api.comments().insert(part="snippet", body={"snippet": {"parentId": cid, "textOriginal": body[:500]}}).execute()
    it.update(status="sent", reply_id=r["id"], draft=body, sent=datetime.datetime.now().isoformat(timespec="seconds"))
    return True


def cmd_send(ep, cid, text=None):
    if os.environ.get("WHATIF_OWNER_APPROVED") != "1":
        say(event="error", msg="Refused: replies need your click in the Studio (or Auto-reply)."); sys.exit(2)
    data = load(ep)
    if cid not in data["items"]:
        say(event="error", msg="comment not found"); sys.exit(1)
    api = api_or_die()
    ok = _send(api, ep, data, cid, text)
    save(ep, data)
    say(event="sent" if ok else "error", id=cid)


def sent_today():
    today = datetime.date.today().isoformat()
    n = 0
    for ep, _, _ in uploaded():
        n += sum(1 for it in load(ep)["items"].values() if str(it.get("sent", "")).startswith(today))
    return n


def cmd_send_auto():
    st = settings()
    if not st.get("auto_reply"):
        say(event="skip", msg="Auto-reply is off: drafts wait for you in the Studio."); return
    cap = int(st.get("reply_cap", 15)) - sent_today()
    api, sent = None, 0
    for ep, _, _ in uploaded():
        data = load(ep)
        for cid, it in data["items"].items():
            if cap - sent <= 0:
                break
            if it.get("status") == "drafted" and it.get("category") in SAFE and it.get("draft"):
                api = api or api_or_die()
                if _send(api, ep, data, cid):
                    sent += 1
        save(ep, data)
    say(event="auto_sent", sent=sent)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "fetch": cmd_fetch()
    elif cmd == "first": cmd_first(Path(sys.argv[2]).resolve())
    elif cmd == "send": cmd_send(Path(sys.argv[2]).resolve(), sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
    elif cmd == "send-auto": cmd_send_auto()
    else: raise SystemExit("fetch | first EP | send EP CID [text] | send-auto")
