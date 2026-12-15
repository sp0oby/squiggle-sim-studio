"""Keep squigglesim.xyz in step with the channel (no AI, no credits).

After every upload, youtube_publish.py runs this. It:
  1. downloads the website's data file, page and build script from GitHub,
  2. adds every uploaded episode the site doesn't list yet (thumbnail, title, date, short description),
  3. runs the site's build.py (episode cards, structured data, sitemap),
  4. commits the changed files to GitHub in one commit. Vercel sees the push and redeploys.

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


def thumb_webp(ep_dir, size):
    from PIL import Image
    src = ep_dir / "renders" / "thumbnail.jpg"
    if not src.exists():
        return None
    im = Image.open(src).convert("RGB").resize(size, Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=78)
    return buf.getvalue()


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
    new_files, added = {}, []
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
        entry = {"id": y["id"], "title": title, "date": when(y), "description": short_desc(ef.parent, title), "thumb": rel}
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
        added.append(title)
    if not added:
        say(event="site_up_to_date"); return
    data["episodes"].sort(key=lambda x: x["date"], reverse=True)

    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        (t / "data").mkdir()
        (t / "data" / "episodes.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
        for name in ("index.html", "build.py"):
            (t / name).write_bytes(gh.get_file(f"{wdir}/{name}"))
        r = subprocess.run([sys.executable, str(t / "build.py")], capture_output=True, text=True, cwd=t)
        if r.returncode != 0:
            say(event="error", msg="build.py failed", detail=r.stderr[-600:]); sys.exit(1)
        for name in ("index.html", "sitemap.xml", "robots.txt", "site.webmanifest", "data/episodes.json"):
            new_files[f"{wdir}/{name}"] = (t / name).read_bytes()

    if a.dry:
        say(event="dry_run", would_add=added, files=sorted(new_files)); return
    sha = gh.commit(new_files, "Website: add " + ", ".join(added) + "\n\n(automatic, from the Squiggle Sim studio)")
    say(event="site_updated", added=added, commit=sha[:7])


if __name__ == "__main__":
    main()
