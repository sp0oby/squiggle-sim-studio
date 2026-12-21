"""Rebuild the Squiggle Sim site from data/episodes.json:
home page parts (episode cards, shop cards, FAQ, structured data), one page per episode under /what-if/<slug>,
sitemap.xml (pages + videos + images), robots.txt, site.webmanifest, 404.html and the IndexNow key file.

    python build.py

The studio's tools/site_update.py runs this after every upload and pushes the result (Vercel redeploys).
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
slug = lambda t: re.sub(r"[^a-z0-9]+", "-", t.lower().replace("$", "")).strip("-")
page_path = lambda e: f"what-if/{slug(e['title'])}"
page_url = lambda e: f"{SITE}/{page_path(e)}"
LONG, EPS = D.get("long", []), D["episodes"]
ALL = LONG + EPS
ORG = {"@id": SITE + "/#org"}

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
     "Yes. Every simulation starts from real figures, like how many ants are on Earth or how much water a toilet uses, and the sources are listed on each episode's page and in its YouTube description. The outcomes are played for laughs, but the starting math is checked."),
    ("Who is Kevin?",
     "Kevin is the stick figure who lives through every simulation. He gets launched, buried, flattened into a cartoon and paid minimum wage for homework, but he's never really hurt. Kevin suffers so you don't have to."),
    ("How often do new videos come out?",
     "A new Short goes up every day at 4:30 PM Eastern on YouTube, and the same simulations are on TikTok (@squiggle.sim) and Instagram (@squigglesim)."),
    ("Can I suggest a what-if?",
     "Yes. Leave your idea in the comments of any Short, or spin the what-if machine on this site for inspiration. Viewer ideas really do get simulated: the ocean turning into fresh water came from a comment."),
    ("Is there Squiggle Sim merch?",
     "Not yet. Tees, hoodies, mugs, a Kevin plush, a Kevin figure and stickers are in the works. Subscribe on YouTube to hear about the first drop."),
]


def video_ld(e, with_page=True):
    v = {"@type": "VideoObject", "name": e["title"], "description": e["description"],
         "thumbnailUrl": [SITE + "/" + e["thumb"]], "uploadDate": e["date"],
         "contentUrl": f"https://www.youtube.com/watch?v={e['id']}", "embedUrl": f"https://www.youtube.com/embed/{e['id']}",
         "publisher": ORG, "inLanguage": "en"}
    if with_page:
        v["url"] = page_url(e)
    if e.get("duration"):
        v["duration"] = e["duration"]
    return v


# ---------------------------------------------------------------- home page parts
def cards():
    out = []
    first_live = next((x["id"] for x in EPS if live(x)), None)
    for i, e in enumerate(EPS):
        later = "" if live(e) else f' hidden data-at="{E(e["date"])}"'
        label = "newest" if e["id"] == first_live else f"episode {e['n']}"
        out.append(f'''<a class="card" href="/{E(page_path(e))}" data-n="{e['n']}" data-id="{E(e['id'])}" data-title="{E(e['title'])}"{later}>
  <div class="pic"><img src="/{E(e['thumb'])}" alt="{E(e['title'])} thumbnail" loading="{'eager' if i < 5 else 'lazy'}" width="432" height="768"></div>
  <p>{E(e['title'])}<small>{label}</small></p></a>''')
    return "\n".join(out)


def merch():
    return "\n".join(f'''<article class="item">
  <img src="/{E(src)}" alt="Mockup: {E(alt)}" loading="lazy" width="640" height="640"><span class="stamp">coming soon</span>
  <div><h3>{E(t)}</h3><span class="tag">soon</span></div></article>''' for k, t, src, alt in MERCH)


def faq():
    return "\n    ".join(f"<details><summary>{E(q)}</summary><p>{E(a)}</p></details>" for q, a in FAQ)


def home_jsonld():
    org = {"@type": "Organization", "@id": SITE + "/#org", "name": "Squiggle Sim", "url": SITE + "/",
           "logo": {"@type": "ImageObject", "url": SITE + "/img/icon-512.png", "width": 512, "height": 512},
           "description": "A daily YouTube Shorts channel that simulates ridiculous what-ifs with real numbers, in doodles.",
           "sameAs": [u for u in (YT, D.get("tiktok"), D.get("instagram")) if u]}
    site = {"@type": "WebSite", "@id": SITE + "/#website", "name": "Squiggle Sim", "alternateName": "SquiggleSim",
            "url": SITE + "/", "description": "One ridiculous what-if a day, simulated with real numbers, in doodles.",
            "publisher": ORG, "inLanguage": "en"}
    lst = {"@type": "ItemList", "name": "Squiggle Sim simulations", "itemListElement":
           [{"@type": "ListItem", "position": i + 1, "url": page_url(e), "name": e["title"]} for i, e in enumerate([x for x in ALL if live(x)])]}
    fq = {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
    return ld({"@context": "https://schema.org", "@graph": [org, site, lst, fq]})


def ld(data):
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def fill(s, tag, body):
    return re.sub(rf"<!--{tag}-->.*?<!--/{tag}-->", lambda m: f"<!--{tag}-->\n{body}\n<!--/{tag}-->", s, flags=re.S)


# ---------------------------------------------------------------- episode pages
PAGE_CSS = """@font-face{font-family:"Brush";src:url(/fonts/CaveatBrush-Regular.woff2) format("woff2");font-display:swap}
@font-face{font-family:"Hand";src:url(/fonts/PatrickHand-Regular.woff2) format("woff2");font-display:swap}
:root{color-scheme:light;--yel:#FFD63C;--ink:#141414;--red:#E61E28;--paper:#fff}
*{box-sizing:border-box;min-width:0}html{overflow-x:clip}
body{margin:0;background:var(--yel);color:var(--ink);font:19px/1.6 "Hand","Patrick Hand",system-ui,sans-serif}
h1,h2,h3{font-family:"Brush","Caveat Brush",cursive;font-weight:400;line-height:1.05;margin:0}
a{color:inherit}.wrap{max-width:1140px;margin:0 auto;padding:0 20px}
nav{border-bottom:4px solid var(--ink);background:var(--yel);position:sticky;top:0;z-index:5}
nav .wrap{display:flex;align-items:center;gap:16px;min-height:68px}
.logo{display:flex;align-items:center;gap:10px;text-decoration:none;font:400 30px/1 "Brush",cursive;margin-right:auto}
.logo img{width:44px;height:44px;border-radius:50%;border:3px solid var(--ink)}
.btn{display:inline-flex;align-items:center;gap:10px;min-height:50px;padding:8px 20px;border:4px solid var(--ink);border-radius:14px 18px 12px 20px/18px 12px 20px 14px;background:var(--paper);font:400 22px/1 "Brush",cursive;text-decoration:none;box-shadow:5px 6px 0 var(--ink)}
.btn.red{background:var(--red);color:#fff}.btn:hover{transform:translate(-2px,-3px);box-shadow:8px 9px 0 var(--ink)}
a:focus-visible,button:focus-visible{outline:4px dashed var(--red);outline-offset:4px}
.crumbs{font-size:17px;margin:22px 0 0}.crumbs a{text-underline-offset:3px}
.top{display:grid;grid-template-columns:minmax(0,360px) minmax(0,1fr);gap:44px;align-items:start;padding:26px 0 56px}
.player{position:relative;aspect-ratio:9/16;border:5px solid var(--ink);border-radius:22px;overflow:hidden;box-shadow:10px 12px 0 var(--ink);background:#000}
.player img,.player iframe{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;border:0}
.player button{position:absolute;inset:0;width:100%;background:none;border:0;cursor:pointer}
.player .play{position:absolute;left:50%;top:50%;translate:-50% -50%;width:92px;height:92px;border-radius:50%;background:var(--red);border:5px solid var(--ink);display:grid;place-items:center;box-shadow:5px 6px 0 var(--ink)}
h1{font-size:clamp(44px,6vw,76px);margin:6px 0 14px}
.meta{font-size:17px;margin:0 0 14px}.lede{font-size:21px;margin:0 0 24px}
.answer{background:var(--paper);border:3px solid var(--ink);border-radius:14px;padding:14px 18px;margin:0 0 24px;font-size:19px;box-shadow:5px 5px 0 var(--ink)}.answer b{font-family:"Brush",cursive;font-size:24px;font-weight:400;display:block;line-height:1.1;margin-bottom:4px}
.about h2{margin-top:34px}.about p,.about li{font-size:20px;max-width:68ch}
.row{display:flex;flex-wrap:wrap;gap:16px}
section{padding:56px 0;border-top:4px solid var(--ink)}
section h2{font-size:clamp(38px,5vw,60px);margin-bottom:20px}
.story{background:var(--paper)}.story ol{margin:0;padding-left:1.2em;max-width:70ch}.story li{margin:0 0 14px;padding-left:6px}
.story li::marker{font:400 26px "Brush",cursive;color:var(--red)}
.chap{columns:2 260px;font-size:18px;margin:0 0 26px;padding-left:1.2em}
.src ul{padding-left:1.2em;margin:0;overflow-wrap:anywhere}.src li{margin:0 0 8px}
.more .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:22px}
.more a{text-decoration:none;display:block}.more img{width:100%;height:auto;aspect-ratio:9/16;object-fit:cover;border:4px solid var(--ink);border-radius:14px;box-shadow:5px 6px 0 var(--ink);display:block}
.more p{font-size:16px;line-height:1.2;margin:10px 2px 0}
.pager{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-top:34px}
footer{border-top:4px solid var(--ink);padding:34px 0;font-size:17px}footer .wrap{display:flex;gap:18px;flex-wrap:wrap;justify-content:space-between}
.top.wide{grid-template-columns:minmax(0,1.3fr) minmax(0,1fr)}
dialog.sug{border:5px solid var(--ink);border-radius:22px;padding:26px 28px;box-shadow:10px 12px 0 var(--ink);max-width:min(520px,92vw);background:var(--yel);color:var(--ink)}
dialog.sug::backdrop{background:rgba(20,20,20,.55)}
dialog.sug h2{font-size:44px;margin-bottom:6px}dialog.sug p{font-size:18px;margin:0 0 14px}
dialog.sug textarea{width:100%;font:400 24px/1.25 "Hand",sans-serif;padding:12px 14px;border:4px solid var(--ink);border-radius:14px;background:#fff;color:var(--ink);resize:vertical;margin-bottom:12px}
dialog.sug .step{font-size:16px}dialog.sug .ok{margin:12px 0 0;font:400 22px/1 "Brush",cursive;color:var(--red)}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
@media(max-width:760px){.top,.top.wide{grid-template-columns:1fr}.player{max-width:340px;margin:0 auto;width:100%}}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}"""

YT_ICON = '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path fill="currentColor" d="M23 7.2a3 3 0 0 0-2.1-2.1C19 4.6 12 4.6 12 4.6s-7 0-8.9.5A3 3 0 0 0 1 7.2 31 31 0 0 0 .5 12 31 31 0 0 0 1 16.8a3 3 0 0 0 2.1 2.1c1.9.5 8.9.5 8.9.5s7 0 8.9-.5a3 3 0 0 0 2.1-2.1 31 31 0 0 0 .5-4.8 31 31 0 0 0-.5-4.8ZM9.7 15.1V8.9l5.8 3.1-5.8 3.1Z"/></svg>'


def short_link(u):
    return re.sub(r"^https?://(www\.)?", "", u)[:90]


def episode_page(e, prev_e, next_e, others):
    is_long = e in LONG
    og_img = SITE + "/" + e.get("og", e["thumb"])
    url, ttl = page_url(e), e["title"]
    when = datetime.fromisoformat(e["date"])
    upd = e.get("updated") or when.date().isoformat()
    upd_d = datetime.fromisoformat(upd)
    upd_html = f' &middot; updated <time datetime="{E(upd)}">{upd_d:%B} {upd_d.day}, {upd_d.year}</time>' if upd_d.date() > when.date() else ""
    ans = e.get("answer", "")
    watch = f"https://www.youtube.com/watch?v={e['id']}" if is_long else f"https://www.youtube.com/shorts/{e['id']}"
    ratio = "16/9" if is_long else "9/16"
    head_title = f"{ttl} | Squiggle Sim"
    if len(head_title) > 65:
        head_title = ttl
    desc = e["description"][:158].rsplit(" ", 1)[0] + ("..." if len(e["description"]) > 158 else "")
    story = "".join(f"<li>{E(x)}</li>" for x in e.get("story", []))
    chap = ("<p>Chapters:</p><ol class=\"chap\">" + "".join(f"<li>{E(c.split(':', 1)[-1].strip())}</li>" for c in e["chapters"]) + "</ol>") if e.get("chapters") else ""
    srcs = "".join(f'<li><a href="{E(s)}" rel="noopener" target="_blank">{E(short_link(s))}</a></li>' for s in e.get("sources", []))
    more = "".join(f'<a href="/{E(page_path(o))}"><img src="/{E(o["thumb"])}" alt="{E(o["title"])} thumbnail" loading="lazy" width="432" height="768"><p>{E(o["title"])}</p></a>' for o in others)
    crumbs = {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Squiggle Sim", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": "Simulations", "item": SITE + "/#episodes"},
        {"@type": "ListItem", "position": 3, "name": ttl, "item": url}]}
    webpage = {"@type": "WebPage", "@id": url, "url": url, "name": ttl, "isPartOf": {"@id": SITE + "/#website"},
               "datePublished": e["date"], "dateModified": upd, "publisher": ORG, "inLanguage": "en"}
    graph = [webpage, video_ld(e), crumbs]
    if ans:
        graph.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": ttl.replace(" (SIMULATION)", ""),
                      "acceptedAnswer": {"@type": "Answer", "text": ans}}]})
    data = {"@context": "https://schema.org", "@graph": graph}
    pager = '<div class="pager">' + (f'<a class="btn" href="/{E(page_path(prev_e))}">&larr; newer: {E(prev_e["title"])}</a>' if prev_e else "<span></span>") + \
            (f'<a class="btn" href="/{E(page_path(next_e))}">older: {E(next_e["title"])} &rarr;</a>' if next_e else "") + "</div>"
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(head_title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{E(url)}">
<meta name="robots" content="index, follow, max-image-preview:large, max-video-preview:-1">
<meta name="theme-color" content="#FFD63C">
<link rel="icon" href="/favicon.ico" sizes="any"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest">
<meta property="og:type" content="video.other"><meta property="og:site_name" content="Squiggle Sim">
<meta property="og:url" content="{E(url)}"><meta property="og:title" content="{E(ttl)}"><meta property="og:description" content="{E(desc)}">
<meta property="og:image" content="{E(og_img)}"><meta property="og:image:width" content="{1200 if e.get('og') else (960 if is_long else 432)}"><meta property="og:image:height" content="{630 if e.get('og') else (540 if is_long else 768)}"><meta property="og:image:alt" content="{E(ttl)}">
<meta property="og:video" content="https://www.youtube.com/embed/{E(e['id'])}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{E(ttl)}"><meta name="twitter:description" content="{E(desc)}"><meta name="twitter:image" content="{E(og_img)}">
<link rel="preload" href="/fonts/CaveatBrush-Regular.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/PatrickHand-Regular.woff2" as="font" type="font/woff2" crossorigin>
<style>{PAGE_CSS}</style>
{ld(data)}
</head>
<body>
<nav aria-label="Main"><div class="wrap"><a class="logo" href="/"><img src="/img/icon-192.png" alt="" width="44" height="44">squiggle sim</a>
<a class="btn red" href="{E(YT)}?sub_confirmation=1" target="_blank" rel="noopener">{YT_ICON}subscribe</a></div></nav>
<main>
<div class="wrap">
  <p class="crumbs"><a href="/">Home</a> / <a href="/#episodes">Simulations</a> / {E(ttl)}</p>
  <div class="top{' wide' if is_long else ''}">
    <div class="player" style="aspect-ratio:{ratio}" id="player">
      <img src="/{E(e['thumb'])}" alt="{E(ttl)} thumbnail" width="{960 if is_long else 432}" height="{540 if is_long else 768}">
      <button type="button" aria-label="Play {E(ttl)}"><span class="play"><svg viewBox="0 0 24 24" width="40" height="40" aria-hidden="true"><path d="M7 4v16l13-8Z" fill="#fff" stroke="#141414" stroke-width="2" stroke-linejoin="round"/></svg></span></button>
    </div>
    <div>
      <h1>{E(ttl)}</h1>
      <p class="meta">{"Full simulation" if is_long else "Episode " + str(e.get("n", ""))} &middot; <time datetime="{E(e['date'])}">{when:%B} {when.day}, {when.year}</time>{upd_html}</p>
      <p class="lede">{E(e['description'])}</p>
      {f'<p class="answer"><b>short answer</b>{E(ans)}</p>' if ans else ''}
      <div class="row"><a class="btn red" href="{E(watch)}" target="_blank" rel="noopener">{YT_ICON}watch on youtube</a><button class="btn" type="button" id="sugBtn">suggest a what-if</button></div>
    </div>
  </div>
</div>
<section class="story"><div class="wrap">
  <h2>the simulation, step by step</h2>
  {chap}
  <ol>{story}</ol>
</div></section>
{f'<section class="src"><div class="wrap"><h2>the real numbers</h2><p>Every figure in this simulation comes from these sources:</p><ul>{srcs}</ul></div></section>' if srcs else ''}
<section class="more"><div class="wrap">
  <h2>more what-ifs</h2>
  <div class="grid">{more}</div>
  {pager}
</div></section>
</main>
<dialog class="sug" id="sug" aria-labelledby="sugT">
  <h2 id="sugT">suggest a what-if</h2>
  <p>Kevin reads every comment. If we simulate your idea, you get credited in the video.</p>
  <label for="sugIn" class="vh">Your what-if</label>
  <textarea id="sugIn" rows="3" maxlength="200">What if </textarea>
  <p class="step"><b>1.</b> Hit the button: we copy your idea and open this video on YouTube.<br><b>2.</b> Paste it as a comment. Done.</p>
  <div class="row"><a class="btn red" id="sugGo" href="{E(watch)}" target="_blank" rel="noopener">copy it &amp; open YouTube</a><button class="btn" type="button" id="sugX">cancel</button></div>
  <p class="ok" id="sugOk" aria-live="polite"></p>
</dialog>
<footer><div class="wrap"><a href="/">Squiggle Sim home</a><a href="/about">About</a><a href="/#faq">FAQ</a><a href="{E(YT)}" target="_blank" rel="noopener">YouTube</a>{"".join(f'<a href="{E(D[k])}" target="_blank" rel="noopener">{n}</a>' for k, n in (("tiktok", "TikTok"), ("instagram", "Instagram")) if D.get(k))}<span>&copy; {NOW.year} Squiggle Sim. Real facts, ridiculous outcomes.</span></div></footer>
<script>
{{const p=document.getElementById("player");p.querySelector("button").addEventListener("click",()=>{{p.innerHTML='<iframe src="https://www.youtube-nocookie.com/embed/{E(e['id'])}?autoplay=1&rel=0" title="{E(ttl)}" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>';}});}}
{{const d=document.getElementById("sug"),t=document.getElementById("sugIn"),ok=document.getElementById("sugOk");
document.getElementById("sugBtn").addEventListener("click",()=>{{d.showModal();t.focus();t.setSelectionRange(t.value.length,t.value.length);}});
document.getElementById("sugX").addEventListener("click",()=>d.close());
document.getElementById("sugGo").addEventListener("click",()=>{{let v=t.value.trim();if(v&&!/[?!.]$/.test(v))v+="?";if(v.length>8&&navigator.clipboard){{navigator.clipboard.writeText(v).then(()=>{{ok.textContent="Copied! Paste it in the comments.";}},()=>{{}});}}}});}}
</script>
</body>
</html>
'''


def about_page():
    url = SITE + "/about"
    eps_live = [e for e in EPS if live(e)]
    first = min(datetime.fromisoformat(e["date"]) for e in eps_live) if eps_live else NOW
    desc = "What Squiggle Sim is, how each what-if simulation is made and fact-checked, who Kevin is, and how to reach us."
    socials = "".join(f'<li><a href="{E(D[k])}" target="_blank" rel="noopener">{n}</a></li>'
                      for k, n in (("youtube", "YouTube (new Short every day)"), ("tiktok", "TikTok"), ("instagram", "Instagram")) if D.get(k))
    data = {"@context": "https://schema.org", "@graph": [
        {"@type": "AboutPage", "@id": url, "url": url, "name": "About Squiggle Sim", "description": desc,
         "isPartOf": {"@id": SITE + "/#website"}, "about": ORG, "mainEntity": ORG, "inLanguage": "en",
         "dateModified": NOW.date().isoformat()},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Squiggle Sim", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "About", "item": url}]}]}
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>About Squiggle Sim | How the What-If Simulations Are Made</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{E(url)}">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta name="theme-color" content="#FFD63C">
<link rel="icon" href="/favicon.ico" sizes="any"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest">
<meta property="og:type" content="website"><meta property="og:site_name" content="Squiggle Sim">
<meta property="og:url" content="{E(url)}"><meta property="og:title" content="About Squiggle Sim"><meta property="og:description" content="{E(desc)}">
<meta property="og:image" content="{SITE}/img/og.png"><meta name="twitter:card" content="summary_large_image">
<link rel="preload" href="/fonts/CaveatBrush-Regular.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/PatrickHand-Regular.woff2" as="font" type="font/woff2" crossorigin>
<style>{PAGE_CSS}</style>
{ld(data)}
</head>
<body>
<nav aria-label="Main"><div class="wrap"><a class="logo" href="/"><img src="/img/icon-192.png" alt="" width="44" height="44">squiggle sim</a>
<a class="btn red" href="{E(YT)}?sub_confirmation=1" target="_blank" rel="noopener">{YT_ICON}subscribe</a></div></nav>
<main>
<section class="story about"><div class="wrap">
  <p class="crumbs"><a href="/">Home</a> / About</p>
  <h1>About Squiggle Sim</h1>
  <p class="lede">Squiggle Sim takes one ridiculous "what if" a day, finds the real numbers behind it, and simulates what would actually happen, in hand-drawn doodles.</p>

  <h2>what we make</h2>
  <p>Every day at 4:30 PM Eastern, a new YouTube Short asks one question, like what if everyone flushed at once, or what if gravity switched off for five seconds. The video runs the numbers step by step and ends on a twist. Some questions also get a full-length simulation. The channel started on {first:%B} {first.day}, {first.year}.</p>

  <h2>how the numbers are checked</h2>
  <p>The jokes are made up. The starting numbers are not. Before an episode goes out, every figure in the script (populations, weights, speeds, prices) is checked against a published source, and the arithmetic is redone. Those sources are listed under "the real numbers" on every episode page and in each YouTube description, so you can check them yourself.</p>
  <p>When a number is an estimate, like how many ants are on Earth, we say so and use the best published figure we can find. If you spot a mistake, tell us in the comments and we'll fix the page.</p>

  <h2>how it's made</h2>
  <p>Squiggle Sim is made by one independent developer using a custom studio of AI tools. They help research, write, draw and narrate each episode. A person picks the ideas, reviews every episode and decides what gets published.</p>

  <h2>who is Kevin?</h2>
  <p>Kevin is the stick figure who lives through every simulation. He gets launched, buried in nuggets and paid minimum wage for homework, but he's never really hurt. Kevin suffers so you don't have to.</p>

  <h2>suggest a what-if or get in touch</h2>
  <p>The best way to reach us is a comment on any Short. We read them all, and viewer ideas really do get simulated. Every episode page has a "suggest a what-if" button that copies your idea and opens the video so you can post it.</p>
  <ul>{socials}</ul>
  <div class="row"><a class="btn red" href="/#episodes">see every simulation</a></div>
</div></section>
</main>
<footer><div class="wrap"><a href="/">Squiggle Sim home</a><a href="/about">About</a><a href="/#faq">FAQ</a><a href="{E(YT)}" target="_blank" rel="noopener">YouTube</a><span>&copy; {NOW.year} Squiggle Sim. Real facts, ridiculous outcomes.</span></div></footer>
</body>
</html>
'''


def not_found():
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Page not found | Squiggle Sim</title><meta name="robots" content="noindex"><link rel="icon" href="/favicon.ico" sizes="any">
<style>{PAGE_CSS}main{{min-height:70vh;display:grid;place-items:center;text-align:center;padding:40px 20px}}h1{{font-size:clamp(60px,10vw,120px)}}</style></head>
<body><main><div><h1>404?!</h1><p class="lede">Kevin looked everywhere. This page got simulated out of existence.</p>
<div class="row" style="justify-content:center"><a class="btn red" href="/">back to the simulations</a></div></div></main></body></html>
'''


def main():
    p = ROOT / "index.html"
    s = p.read_text(encoding="utf-8")
    for tag, body in (("EPISODES", cards()), ("MERCH", merch()), ("FAQ", faq()), ("JSONLD", home_jsonld())):
        s = fill(s, tag, body)
    newest_short = next((e for e in EPS if live(e)), None)
    if newest_short:
        s = re.sub(r'(<a class="btn" id="send" href=")[^"]*(")', lambda m: m.group(1) + f"https://www.youtube.com/shorts/{newest_short['id']}" + m.group(2), s)
    p.write_text(s, encoding="utf-8")

    shown = [e for e in ALL if live(e)]
    eps_live = [e for e in EPS if live(e)]
    for e in ALL:   # pages for scheduled videos are written too, but stay out of the sitemap until they're public
        i = eps_live.index(e) if e in eps_live else -1
        prev_e = eps_live[i - 1] if i > 0 else None
        next_e = eps_live[i + 1] if 0 <= i < len(eps_live) - 1 else None
        near = [] if i < 0 else eps_live[max(0, i - 3):i] + eps_live[i + 1:i + 4]
        others = (near + [o for o in eps_live if o is not e and o not in near])[:6]
        out = ROOT / page_path(e) / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(episode_page(e, prev_e, next_e, others), encoding="utf-8")
    (ROOT / "404.html").write_text(not_found(), encoding="utf-8")
    (ROOT / "about").mkdir(exist_ok=True)
    (ROOT / "about" / "index.html").write_text(about_page(), encoding="utf-8")
    shop_urls = []
    if (ROOT / "data/store.json").exists() and (ROOT / "shop.py").exists():
        import sys
        sys.path.insert(0, str(ROOT))
        import shop
        shop_urls = shop.build(ROOT, SITE, YT, PAGE_CSS, E, ld, NOW)

    newest = max(datetime.fromisoformat(e["date"]) for e in eps_live).date().isoformat()
    urls = [f'''  <url>
    <loc>{SITE}/</loc>
    <lastmod>{newest}</lastmod>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
    <image:image><image:loc>{SITE}/img/og.png</image:loc></image:image>
  </url>''', f"  <url>\n    <loc>{SITE}/about</loc>\n    <lastmod>{NOW.date().isoformat()}</lastmod>\n  </url>"]
    for e in shown:
        urls.append(f'''  <url>
    <loc>{E(page_url(e))}</loc>
    <lastmod>{e.get("updated") or datetime.fromisoformat(e["date"]).date().isoformat()}</lastmod>
    <image:image><image:loc>{E(SITE + '/' + e['thumb'])}</image:loc></image:image>
    <video:video>
      <video:thumbnail_loc>{E(SITE + '/' + e['thumb'])}</video:thumbnail_loc>
      <video:title>{E(e['title'])}</video:title>
      <video:description>{E(e['description'])}</video:description>
      <video:player_loc>https://www.youtube.com/embed/{E(e['id'])}</video:player_loc>
      <video:publication_date>{E(e['date'])}</video:publication_date>
      <video:family_friendly>yes</video:family_friendly>
    </video:video>
  </url>''')
    for u in shop_urls:   # only once the shop is live
        urls.append(f"  <url>\n    <loc>{E(u)}</loc>\n  </url>")
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                                      'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1" '
                                      'xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">\n' + "\n".join(urls) + "\n</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /api/\n\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    (ROOT / "site.webmanifest").write_text(json.dumps({
        "name": "Squiggle Sim", "short_name": "Squiggle Sim", "start_url": "/", "display": "standalone",
        "background_color": "#FFD63C", "theme_color": "#FFD63C",
        "icons": [{"src": "/img/icon-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "/img/icon-512.png", "sizes": "512x512", "type": "image/png"}]}, indent=1), encoding="utf-8")
    if D.get("indexnow_key"):
        (ROOT / f"{D['indexnow_key']}.txt").write_text(D["indexnow_key"], encoding="utf-8")
    print(f"built: {len(EPS)} episodes, {len(shown)} public pages, newest {newest}")


if __name__ == "__main__":
    main()
