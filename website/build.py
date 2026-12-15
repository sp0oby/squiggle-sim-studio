"""Rebuild the SEO parts of the Squiggle Sim site from data/episodes.json:
episode cards, shop cards, FAQ, structured data (JSON-LD), sitemap.xml, robots.txt and site.webmanifest.

    python build.py

To add a new episode: put its thumbnail in img/eps/<slug>.webp, add it to the top of "episodes" in
data/episodes.json, run this script, then commit. Vercel redeploys on push.
"""
import html, json, re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
D = json.loads((ROOT / "data/episodes.json").read_text(encoding="utf-8"))
SITE, YT = D["site"].rstrip("/"), D["youtube"]
E = lambda s: html.escape(str(s), quote=True)
NOW = datetime.now(timezone.utc)
live = lambda e: datetime.fromisoformat(e["date"]) <= NOW   # scheduled videos stay hidden until they go public

MERCH = [("tee", "the shocked tee", "img/merch/tee.webp", "Yellow Squiggle Sim t-shirt with Kevin's shocked doodle face"),
         ("hoodie", "the what if? hoodie", "img/merch/hoodie.webp", "Black hoodie with a doodle face and the words what if?"),
         ("mug", "the kevin mug", "img/merch/mug.webp", "White mug: Kevin suffers so you don't have to"),
         ("plush", "kevin plush", "img/merch/plush.webp", "Kevin plush toy with a red felt question mark"),
         ("toy", "kevin figure", "img/merch/toy.webp", "Kevin vinyl figure waving on a Squiggle Sim base"),
         ("stickers", "sticker sheet", "img/merch/stickers.webp", "Squiggle Sim doodle sticker sheet")]

FAQ = [
    ("What is Squiggle Sim?",
     "Squiggle Sim is a YouTube channel that takes one ridiculous \"what if\" a day, finds the real numbers behind it and simulates what would actually happen, in hand-drawn doodles. Every video is a Short, and some get a full-length simulation."),
    ("Are the numbers in the videos real?",
     "Yes. Every simulation starts from real figures, like how many ants are on Earth or how much water a toilet uses, and the sources are listed in each video's YouTube description. The outcomes are played for laughs, but the starting math is checked."),
    ("Who is Kevin?",
     "Kevin is the stick figure who lives through every simulation. He gets launched, buried, flattened into a cartoon and paid minimum wage for homework, but he's never really hurt. Kevin suffers so you don't have to."),
    ("How often do new videos come out?",
     "A new Short goes up every day at 4:30 PM Eastern on YouTube. TikTok and Instagram are coming soon."),
    ("Can I suggest a what-if?",
     "Yes. Leave your idea in the comments of any Short, or spin the what-if machine on this page for inspiration. Viewer ideas really do get simulated: the ocean turning into fresh water came from a comment."),
    ("Is there Squiggle Sim merch?",
     "Not yet. Tees, hoodies, mugs, a Kevin plush, a Kevin figure and stickers are in the works. Subscribe on YouTube to hear about the first drop."),
]


def cards():
    out = []
    first_live = next((x["id"] for x in D["episodes"] if live(x)), None)
    for i, e in enumerate(D["episodes"]):
        url = f"https://www.youtube.com/shorts/{e['id']}"
        later = "" if live(e) else f' hidden data-at="{E(e["date"])}"'
        out.append(f'''<a class="card" href="{E(url)}" target="_blank" rel="noopener" data-n="{e['n']}" data-id="{E(e['id'])}" data-title="{E(e['title'])}"{later}>
  <div class="pic"><img src="{E(e['thumb'])}" alt="{E(e['title'])} thumbnail" loading="{'eager' if i < 5 else 'lazy'}" width="432" height="768"></div>
  <p>{E(e['title'])}<small>{'newest' if e['id'] in (first_live, None) and live(e) else 'episode ' + str(e['n'])}</small></p></a>''')
    return "\n".join(out)


def merch():
    return "\n".join(f'''<article class="item">
  <img src="{E(src)}" alt="Mockup: {E(alt)}" loading="lazy" width="640" height="640"><span class="stamp">coming soon</span>
  <div><h3>{E(t)}</h3><span class="tag">soon</span></div></article>''' for k, t, src, alt in MERCH)


def faq():
    return "\n    ".join(f"<details><summary>{E(q)}</summary><p>{E(a)}</p></details>" for q, a in FAQ)


def jsonld():
    org = {"@type": "Organization", "@id": SITE + "/#org", "name": "Squiggle Sim", "url": SITE + "/",
           "logo": {"@type": "ImageObject", "url": SITE + "/img/icon-512.png", "width": 512, "height": 512},
           "sameAs": [YT]}
    site = {"@type": "WebSite", "@id": SITE + "/#website", "name": "Squiggle Sim", "url": SITE + "/",
            "description": "One ridiculous what-if a day, simulated with real numbers, in doodles.", "publisher": {"@id": SITE + "/#org"}, "inLanguage": "en"}
    vids = []
    for e in [x for x in D.get("long", []) + D["episodes"] if live(x)]:
        v = {"@type": "VideoObject", "name": e["title"], "description": e["description"],
             "thumbnailUrl": [SITE + "/" + e["thumb"]], "uploadDate": e["date"],
             "contentUrl": f"https://www.youtube.com/watch?v={e['id']}", "embedUrl": f"https://www.youtube.com/embed/{e['id']}",
             "publisher": {"@id": SITE + "/#org"}}
        if e.get("duration"):
            v["duration"] = e["duration"]
        vids.append(v)
    lst = {"@type": "ItemList", "name": "Squiggle Sim simulations", "itemListElement":
           [{"@type": "ListItem", "position": i + 1, "item": v} for i, v in enumerate(vids)]}
    fq = {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
    data = {"@context": "https://schema.org", "@graph": [org, site, lst, fq]}
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def fill(s, tag, body):
    return re.sub(rf"<!--{tag}-->.*?<!--/{tag}-->", lambda m: f"<!--{tag}-->\n{body}\n<!--/{tag}-->", s, flags=re.S)


def main():
    p = ROOT / "index.html"
    s = p.read_text(encoding="utf-8")
    s = fill(s, "EPISODES", cards())
    s = fill(s, "MERCH", merch())
    s = fill(s, "FAQ", faq())
    s = fill(s, "JSONLD", jsonld())
    p.write_text(s, encoding="utf-8")

    newest = max(datetime.fromisoformat(e["date"]) for e in D["episodes"] if live(e)).date().isoformat()
    imgs = "".join(f"\n    <image:image><image:loc>{E(SITE + '/' + e['thumb'])}</image:loc><image:title>{E(e['title'])}</image:title></image:image>"
                   for e in D.get("long", []) + D["episodes"] if live(e))
    (ROOT / "sitemap.xml").write_text(f'''<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">
  <url>
    <loc>{SITE}/</loc>
    <lastmod>{newest}</lastmod>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>{imgs}
  </url>
</urlset>
''', encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    (ROOT / "site.webmanifest").write_text(json.dumps({
        "name": "Squiggle Sim", "short_name": "Squiggle Sim", "start_url": "/", "display": "standalone",
        "background_color": "#FFD63C", "theme_color": "#FFD63C",
        "icons": [{"src": "/img/icon-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "/img/icon-512.png", "sizes": "512x512", "type": "image/png"}]}, indent=1), encoding="utf-8")
    print(f"built: {len(D['episodes'])} episodes, newest {newest}")


if __name__ == "__main__":
    main()
