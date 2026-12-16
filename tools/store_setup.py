"""Set up the Squiggle Sim shop in Printful from website/data/store.json (no AI, no credits).

One-time: make a Printful account, add a store of type "Manual order / API", create an API token for it
(Printful: Settings > API access), and paste it into secrets/printful_token.txt.

    .venv\\Scripts\\python.exe tools/store_setup.py             check: finds each product in Printful's catalog, changes nothing
    .venv\\Scripts\\python.exe tools/store_setup.py --create    creates the products in your Printful store
    .venv\\Scripts\\python.exe tools/store_setup.py --mockups   makes Printful product photos and puts them on the website

Each Printful variant gets our SKU as its external ID (for example "shocked-tee-l"), which is how the website's
order function tells Printful what to print. Print files are read from the live site (/print/...).
"""
import argparse, io, json, sys, time, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKEN = ROOT / "secrets" / "printful_token.txt"
sys.path.insert(0, str(Path(__file__).parent))


def say(**kw):
    print(json.dumps(kw, ensure_ascii=False), flush=True)


class PF:
    def __init__(self, token):
        self.token = token

    def req(self, method, path, body=None):
        r = urllib.request.Request("https://api.printful.com" + path, method=method,
                                   data=json.dumps(body).encode() if body is not None else None,
                                   headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r, timeout=60) as f:
                return json.loads(f.read())["result"]
        except urllib.error.HTTPError as e:
            raise SystemExit(f"Printful {method} {path} failed ({e.code}): {e.read().decode()[:400]}")


def load_store(gh, wdir):
    if gh:
        return json.loads(gh.get_file(f"{wdir}/data/store.json"))
    return json.loads((ROOT / "website" / "data" / "store.json").read_text(encoding="utf-8"))


def pick_variants(pf, catalog, p):
    """The catalog product and the exact catalog variant for each of our SKUs."""
    cfg = p["printful"]
    needle = cfg["find"].lower()
    hits = [c for c in catalog if needle in (c.get("title", "") + " " + c.get("model", "")).lower() and not c.get("is_discontinued")]
    if not hits:
        raise SystemExit(f"{p['name']}: nothing in Printful's catalog matches '{cfg['find']}'. Edit printful.find in store.json.")
    prod = hits[0]
    variants = pf.req("GET", f"/products/{prod['id']}")["variants"]
    out = []
    sizes = p.get("options", {}).get("size") or [None]
    for s in sizes:
        cand = [v for v in variants if (not cfg.get("color") or (v.get("color") or "").lower() == cfg["color"].lower())
                and (s is None or (v.get("size") or "").upper() == s.upper())
                and (not cfg.get("variant") or cfg["variant"].lower() in (v.get("name") or "").lower())]
        if not cand:
            raise SystemExit(f"{p['name']}: no '{cfg.get('color')}' {s or cfg.get('variant') or ''} variant in {prod['title']}.")
        sku = p["slug"] + (f"-{s.lower()}" if s else "")
        price = p["price_cents"] + p.get("upcharge_cents", {}).get(s, 0)
        out.append({"sku": sku, "variant_id": cand[0]["id"], "name": cand[0]["name"], "retail_price": f"{price / 100:.2f}",
                    "cost": cand[0].get("price")})
    return prod, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--create", action="store_true")
    ap.add_argument("--mockups", action="store_true")
    a = ap.parse_args()
    if not TOKEN.exists() or not TOKEN.read_text(encoding="utf-8").strip():
        TOKEN.parent.mkdir(exist_ok=True); TOKEN.touch()
        say(event="need_token", msg="Paste your Printful API token into secrets/printful_token.txt, then run this again."); return
    pf = PF(TOKEN.read_text(encoding="utf-8").strip())
    import site_update as su
    st = su.settings()
    repo, branch, wdir = st.get("website_repo", "sp0oby/squiggle-sim-studio"), st.get("website_branch", "main"), st.get("website_dir", "website")
    gh_token = su.TOKEN_FILE.read_text(encoding="utf-8").strip() if su.TOKEN_FILE.exists() else ""
    gh = su.GitHub(repo, branch, gh_token) if gh_token else None
    store = load_store(gh, wdir)
    site = st.get("website", "https://www.squigglesim.xyz").rstrip("/")

    catalog = pf.req("GET", "/products")
    existing = {sp.get("external_id") for sp in pf.req("GET", "/store/products?limit=100")}
    plan = []
    for p in store["products"]:
        if p.get("later") or not p.get("printful"):
            continue
        prod, vs = pick_variants(pf, catalog, p)
        plan.append((p, prod, vs))
        say(product=p["name"], printful=prod["title"], variants=[f"{v['sku']} -> {v['name']} (your cost ${v['cost']}, you charge ${v['retail_price']})" for v in vs],
            already_created=p["slug"] in existing)

    if a.create:
        for p, prod, vs in plan:
            if p["slug"] in existing:
                say(skip=p["name"], msg="already in your Printful store"); continue
            url = f"{site}/{p['printful']['file']}"
            res = pf.req("POST", "/store/products", {
                "sync_product": {"name": f"Squiggle Sim: {p['name']}", "external_id": p["slug"], "thumbnail": f"{site}/{p['images'][0]}"},
                "sync_variants": [{"variant_id": v["variant_id"], "external_id": v["sku"], "retail_price": v["retail_price"],
                                   "files": [{"type": p["printful"]["placement"], "url": url}]} for v in vs]})
            say(created=p["name"], printful_id=res.get("id"))

    if a.mockups:
        if not gh:
            raise SystemExit("Mockups are published through GitHub: add secrets/github_token.txt first.")
        from PIL import Image
        files, changed = {}, False
        for p, prod, vs in plan:
            v = next((x for x in vs if x["sku"].endswith("-m")), vs[0])
            task = pf.req("POST", f"/mockup-generator/create-task/{prod['id']}", {
                "variant_ids": [v["variant_id"]], "format": "jpg",
                "files": [{"placement": p["printful"]["placement"], "image_url": f"{site}/{p['printful']['file']}"}]})
            for _ in range(40):
                time.sleep(4)
                t = pf.req("GET", f"/mockup-generator/task?task_key={task['task_key']}")
                if t["status"] != "pending":
                    break
            if t.get("status") != "completed":
                say(mockup_failed=p["name"], status=t.get("status"), error=t.get("error")); continue
            urls = [m["mockup_url"] for m in t["mockups"]][:2]
            imgs = []
            for i, u in enumerate(urls):
                im = Image.open(io.BytesIO(urllib.request.urlopen(u, timeout=60).read())).convert("RGB")
                side = min(im.size); im = im.crop(((im.width - side) // 2, (im.height - side) // 2, (im.width + side) // 2, (im.height + side) // 2)).resize((1000, 1000))
                buf = io.BytesIO(); im.save(buf, "WEBP", quality=82)
                rel = f"img/shop/{p['slug']}-photo{i + 1}.webp"
                files[f"{wdir}/{rel}"] = buf.getvalue(); imgs.append(rel)
            keep = [x for x in p["images"] if x not in imgs and not x.startswith("img/merch/")]
            p["images"] = imgs + keep   # real Printful photos first, then the flat artwork
            changed = True
            say(mockups=p["name"], images=p["images"])
        if changed:
            store_bytes = (json.dumps(store, indent=1, ensure_ascii=False) + "\n").encode()
            files.update(su.build_site(gh, wdir, store=store_bytes))   # rebuild the shop pages with the new photos
            files[f"{wdir}/data/store.json"] = store_bytes
            sha = gh.commit(files, "Shop: real Printful product photos\n\n(automatic, tools/store_setup.py)")
            say(event="published", commit=sha[:7], msg="Real product photos are on the shop pages (Vercel redeploys in about a minute).")


if __name__ == "__main__":
    main()
