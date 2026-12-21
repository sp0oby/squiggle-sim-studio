"""Keep squigglesim.xyz in step with the channel (no AI, no credits).

After every upload, youtube_publish.py runs this. It:
  1. downloads the website's data file, page and build script from GitHub,
  2. adds every uploaded episode the site doesn't list yet (thumbnail, title, date, short description,
     the narration, the fact sources and, for full simulations, the chapters),
  3. runs the site's build.py (episode cards, one page per episode, structured data, video sitemap),
  4. commits the changed files to GitHub in one commit. Vercel sees the push and redeploys,
  5. tells Bing, Yandex and other IndexNow search engines about the new pages (Google reads the sitemap).

Uses the GitHub API, so this PC needs no git. One-time setup: a fine-grained GitHub token with
"Contents: Read and write" on the website repo, saved as secrets/github_token.txt.

    .venv\\Scripts\\python.exe tools/site_update.py          (add anything missing, then publish)
    .venv\\Scripts\\python.exe tools/site_update.py --dry    (show what would change, push nothing)
"""
import argparse
import base64
import datetime
import io
import json
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKEN_FILE = ROOT / "secrets" / "github_token.txt"


def say(**kw):
    print(json.dumps(kw, ensure_ascii=False), flush=True)


def settings():
    p = ROOT / "brand" / "settings.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


class GitHub:
    def __init__(self, repo, branch, token):
        self.base, self.branch, self.token = f"https://api.github.com/repos/{repo}", branch, token

    def req(self, method, path, body=None):
        r = urllib.request.Request(self.base + path, method=method,
                                   data=json.dumps(body).encode() if body is not None else None,
                                   headers={"Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
                                            "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "squiggle-sim-studio"})
        try:
            with urllib.request.urlopen(r, timeout=60) as resp:
                return json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as err:
            raise RuntimeError(f"GitHub {method} {path}: {err.code} {err.read()[:300]!r}")

    def get_file(self, path):
        d = self.req("GET", f"/contents/{path}?ref={self.branch}")
        return base64.b64decode(d["content"])

    def commit(self, files, message):
        """files: {repo_path: bytes}. One commit on top of the branch head."""
        head = self.req("GET", f"/git/ref/heads/{self.branch}")["object"]["sha"]
        base_tree = self.req("GET", f"/git/commits/{head}")["tree"]["sha"]
        tree = []
        for path, data in files.items():
            blob = self.req("POST", "/git/blobs", {"content": base64.b64encode(data).decode(), "encoding": "base64"})
            tree.append({"path": path, "mode": "100644", "type": "blob", "sha": blob["sha"]})
        new_tree = self.req("POST", "/git/trees", {"base_tree": base_tree, "tree": tree})["sha"]
        c = self.req("POST", "/git/commits", {"message": message, "tree": new_tree, "parents": [head]})["sha"]
        self.req("PATCH", f"/git/refs/heads/{self.branch}", {"sha": c})
        return c


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower().replace("$", "")).strip("-")


def when(y):
    """The time the video is (or will be) public, with a UTC offset."""
    if y.get("publish_at"):
        return datetime.datetime.fromisoformat(y["publish_at"].replace("Z", "+00:00")).astimezone().isoformat(timespec="seconds")
    return datetime.datetime.fromisoformat(y["uploaded"]).astimezone().isoformat(timespec="seconds")


def short_desc(ep_dir, title):
    p = ep_dir / "package.json"
    d = json.loads(p.read_text(encoding="utf-8")).get("description", "") if p.exists() else ""
    first = re.split(r"\n\s*\n", d.strip())[0].replace("\n", " ").strip() if d else title
    if len(first) > 220:
        first = first[:217].rsplit(" ", 1)[0] + "..."
    return first


def script_bits(ep_dir):
    """Narration lines, fact sources and chapters from script.json, for the episode's own page."""
    p = ep_dir / "script.json"
    if not p.exists():
        return {}
    sc = json.loads(p.read_text(encoding="utf-8"))
    out = {"story": [ln["text"] for ln in sc.get("lines", []) if ln.get("text")]}
    seen = []
    for f in sc.get("facts", []):
        u = (f.get("source") or "").strip()
        if u.startswith("http") and "youtube.com" not in u and "youtu.be" not in u and u not in seen:
            seen.append(u)
    out["sources"] = seen[:12]
    ch = [ln["chapter"] for ln in sc.get("lines", []) if ln.get("chapter")]
    if ch:
        out["chapters"] = ch
    return out


def ping_indexnow(site, key, urls):
    if not key or not urls:
        return
    host = site.split("//", 1)[-1].split("/")[0]
    body = json.dumps({"host": host, "key": key, "keyLocation": f"{site}/{key}.txt", "urlList": urls}).encode()
    try:
        urllib.request.urlopen(urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                               headers={"Content-Type": "application/json; charset=utf-8"}), timeout=20)
        say(event="indexnow", sent=len(urls))
    except Exception as ex:   # never fail the upload over this
        say(event="indexnow_skip", msg=str(ex)[:200])


def page_url(site, title):
    return f"{site}/what-if/{slug(title)}"


def og_card(thumb, title, font_bytes):
    """1200x630 link-preview image (Discord, X, iMessage, WhatsApp): title on the left, the Short's thumbnail on the right."""
    from PIL import Image, ImageDraw, ImageFont
    W, H, INK, YEL, RED = 1200, 630, (20, 20, 20), (255, 214, 60), (230, 30, 40)
    im = Image.new("RGB", (W, H), YEL)
    d = ImageDraw.Draw(im)
    th = thumb.convert("RGB")
    long_form = th.width > th.height
    tw, tht = (560, 315) if long_form else (304, 540)
    th = th.resize((tw, tht), Image.LANCZOS)
    x, y = W - tw - 60, (H - tht) // 2
    d.rounded_rectangle((x + 12, y + 14, x + tw + 12, y + tht + 14), 22, fill=INK)
    d.rounded_rectangle((x - 6, y - 6, x + tw + 6, y + tht + 6), 22, fill=INK)
    mask = Image.new("L", (tw, tht), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, tw - 1, tht - 1), 17, fill=255)
    im.paste(th, (x, y), mask)
    font = lambda n: ImageFont.truetype(io.BytesIO(font_bytes), n)
    left, maxw = 64, x - 64 - 50
    for size in (92, 84, 76, 68, 60, 54, 48):
        f, words, lines, cur = font(size), title.split(), [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if d.textlength(t, font=f) <= maxw:
                cur = t
            else:
                lines.append(cur); cur = w
        lines.append(cur)
        if len(lines) * size * 1.08 <= 320:
            break
    ty = 135 + (320 - len(lines) * size * 1.08) / 2
    for ln in lines:
        d.text((left, ty), ln, font=f, fill=INK); ty += size * 1.08
    sf = font(44)
    d.text((left, 62), "squiggle sim", font=sf, fill=INK)
    lab = "watch the simulation"
    lw = d.textlength(lab, font=font(34))
    d.rounded_rectangle((left, H - 112, left + lw + 48, H - 52), 16, fill=RED, outline=INK, width=5)
    d.text((left + 24, H - 106), lab, font=font(34), fill=(255, 255, 255))
    d.rectangle((0, 0, W - 1, H - 1), outline=INK, width=10)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=84)
    return buf.getvalue()


def thumb_webp(ep_dir, size):
    from PIL import Image
    src = ep_dir / "renders" / "thumbnail.jpg"
    if not src.exists():
        return None
    im = Image.open(src).convert("RGB").resize(size, Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=78)
    return buf.getvalue()


def build_site(gh, wdir, episodes=None, store=None):
    """Run the website's build.py in a temp folder with the repo's sources; return {repo_path: bytes} of everything it made."""
    out = {}
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        (t / "data").mkdir()
        (t / "data" / "episodes.json").write_bytes(episodes or gh.get_file(f"{wdir}/data/episodes.json"))
        sources = ["index.html", "build.py"]
        for name in ("shop.py", "data/store.json"):   # the shop, if the repo has one
            try:
                (t / name).write_bytes(store if (name == "data/store.json" and store) else gh.get_file(f"{wdir}/{name}"))
                sources.append(name)
            except Exception:
                pass
        for name in ("index.html", "build.py"):
            (t / name).write_bytes(gh.get_file(f"{wdir}/{name}"))
        r = subprocess.run([sys.executable, str(t / "build.py")], capture_output=True, text=True, cwd=t)
        if r.returncode != 0:
            say(event="error", msg="build.py failed", detail=r.stderr[-600:]); sys.exit(1)
        for f in sorted(t.rglob("*")):   # everything build.py made: pages, shop, sitemap, 404, ...
            rel = f.relative_to(t).as_posix()
            if f.is_file() and rel not in ("build.py", "shop.py") and "__pycache__" not in f.parts:
                out[f"{wdir}/{rel}"] = f.read_bytes()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    st = settings()
    repo, branch, wdir = st.get("website_repo", "sp0oby/squiggle-sim-studio"), st.get("website_branch", "main"), st.get("website_dir", "website")
    if not TOKEN_FILE.exists() or not TOKEN_FILE.read_text(encoding="utf-8").strip():
        say(event="skip", msg="No GitHub token yet (secrets/github_token.txt), so the website wasn't updated."); return
    gh = GitHub(repo, branch, TOKEN_FILE.read_text(encoding="utf-8").strip())

    data = json.loads(gh.get_file(f"{wdir}/data/episodes.json"))
    have = {e["id"] for e in data["episodes"]} | {e["id"] for e in data.get("long", [])}
    new_files, added, font_bytes = {}, [], None
    for ef in sorted((ROOT / "episodes").glob("*/episode.json")):
        e = json.loads(ef.read_text(encoding="utf-8"))
        y = e.get("youtube") or {}
        if not y.get("id") or y["id"] in have or y.get("locked_private") or e.get("stage") in ("held",):
            continue
        if y.get("privacy") != "public" and not y.get("publish_at"):
            continue
        title = e.get("title") or ""
        long_form = y.get("file") == "long" or e.get("format") == "long"
        img = thumb_webp(ef.parent, (960, 540) if long_form else (432, 768))
        if not img:
            continue
        rel = f"img/{slug(title)}.webp" if long_form else f"img/eps/{slug(title)}.webp"
        entry = {"id": y["id"], "title": title, "date": when(y), "description": short_desc(ef.parent, title), "thumb": rel,
                 **script_bits(ef.parent)}
        pk = ef.parent / "package.json"
        ans = json.loads(pk.read_text(encoding="utf-8")).get("short_answer", "") if pk.exists() else ""
        if ans:
            entry["answer"] = ans.strip()   # shown as "short answer" + FAQ data on the episode page
        if long_form:
            tl = ef.parent / "audio" / "timeline.json"
            if tl.exists():
                secs = int(round(json.loads(tl.read_text(encoding="utf-8")).get("total", 0)))
                entry["duration"] = f"PT{secs // 60}M{secs % 60}S"
            data.setdefault("long", []).insert(0, entry)
        else:
            m = re.match(r"ep(\d+)", ef.parent.name)
            entry = {"n": int(m.group(1)) if m else len(data["episodes"]) + 1, **entry}
            data["episodes"].insert(0, entry)
        new_files[f"{wdir}/{rel}"] = img
        try:
            from PIL import Image
            font_bytes = font_bytes or gh.get_file(f"{wdir}/fonts/CaveatBrush-Regular.ttf")
            og_rel = f"img/og/{slug(title)}.jpg"
            new_files[f"{wdir}/{og_rel}"] = og_card(Image.open(io.BytesIO(img)), title, font_bytes)
            entry["og"] = og_rel
        except Exception as ex:
            say(event="og_skip", msg=str(ex)[:200])
        added.append(title)
    if not added:
        say(event="site_up_to_date"); return
    data["episodes"].sort(key=lambda x: x["date"], reverse=True)

    new_files.update(build_site(gh, wdir, episodes=json.dumps(data, indent=1, ensure_ascii=False).encode()))

    if a.dry:
        say(event="dry_run", would_add=added, files=sorted(new_files)); return
    sha = gh.commit(new_files, "Website: add " + ", ".join(added) + "\n\n(automatic, from the Squiggle Sim studio)")
    say(event="site_updated", added=added, commit=sha[:7])
    site = data["site"].rstrip("/")
    now = datetime.datetime.now(datetime.timezone.utc)
    fresh = [page_url(site, e["title"]) for e in data["episodes"] + data.get("long", [])
             if e["title"] in added and datetime.datetime.fromisoformat(e["date"]) <= now]
    if fresh:
        import time
        time.sleep(90)   # give Vercel time to deploy before the search engines come looking
        ping_indexnow(site, data.get("indexnow_key"), [site + "/"] + fresh)


if __name__ == "__main__":
    main()
