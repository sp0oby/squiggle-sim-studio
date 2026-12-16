"""The Squiggle Sim shop: pages built from data/store.json by build.py.

Writes shop/index.html, shop/<product>/index.html, shop/thanks/index.html, shop/shop.css, shop/cart.js
and api/_catalog.js (the price list the checkout function trusts; the browser never sets prices).

While "live" is false in data/store.json the pages carry a preview banner and noindex, nothing links to them,
and the checkout function refuses orders unless STORE_LIVE=true is set in Vercel. See docs/Store-Setup.md.
"""
import json
from pathlib import Path

SHOP_CSS = """
.ribbon{background:var(--red);color:#fff;text-align:center;font-size:17px;padding:8px 16px;border-bottom:4px solid var(--ink)}
.navcart{display:inline-flex;align-items:center;gap:10px;min-height:50px;padding:6px 16px;border:4px solid var(--ink);border-radius:14px 18px 12px 20px/18px 12px 20px 14px;background:var(--paper);font:400 22px/1 "Brush",cursive;cursor:pointer;box-shadow:5px 6px 0 var(--ink);color:var(--ink)}
.navcart b{display:inline-grid;place-items:center;min-width:30px;height:30px;padding:0 6px;border-radius:15px;background:var(--red);color:#fff;font:400 18px/1 "Brush",cursive;border:3px solid var(--ink)}
.navcart:hover{transform:translate(-2px,-3px);box-shadow:8px 9px 0 var(--ink)}
fieldset{border:0;padding:0;margin:0 0 22px}
legend{font-size:18px;margin-bottom:10px;display:flex;gap:14px;align-items:baseline}
legend button{background:none;border:0;padding:0;font:inherit;text-decoration:underline;text-underline-offset:3px;cursor:pointer;color:var(--ink)}
.sizes{display:flex;flex-wrap:wrap;gap:12px}
.sizes label{position:relative}
.sizes input{position:absolute;opacity:0;pointer-events:none}
.sizes span{display:grid;place-items:center;min-width:62px;height:56px;padding:0 12px;border:4px solid var(--ink);border-radius:14px 10px 16px 12px;background:var(--paper);font:400 24px/1 "Brush",cursive;cursor:pointer;transition:transform .12s}
.sizes input:checked+span{background:var(--ink);color:var(--yel);transform:rotate(-2deg)}
.sizes input:focus-visible+span{outline:4px dashed var(--red);outline-offset:3px}
.buy{display:flex;gap:16px;flex-wrap:wrap;align-items:center;margin:6px 0 26px}
.qty{display:flex;align-items:center;border:4px solid var(--ink);border-radius:14px;background:var(--paper);height:58px}
.qty button{width:48px;height:100%;border:0;background:none;font:400 30px/1 "Brush",cursive;cursor:pointer;color:var(--ink)}
.qty output{min-width:34px;text-align:center;font:400 26px/1 "Brush",cursive}
.btn.big{min-height:58px;font-size:26px;padding:8px 28px;border-radius:16px 12px 18px 14px}
.btn[disabled]{opacity:.55;cursor:not-allowed;transform:none!important}
dialog.chart{border:5px solid var(--ink);border-radius:20px;padding:26px 30px;box-shadow:10px 12px 0 var(--ink);max-width:min(520px,92vw)}
dialog.chart::backdrop{background:rgba(20,20,20,.55)}
dialog.chart table{border-collapse:collapse;width:100%;font-size:19px;margin:12px 0 18px}
dialog.chart th,dialog.chart td{border-bottom:3px solid var(--ink);padding:8px 10px;text-align:left}
.drawer{position:fixed;inset:0;z-index:50;visibility:hidden;overflow:hidden}
.drawer.open{visibility:visible}
.drawer .shade{position:absolute;inset:0;background:rgba(20,20,20,.5);opacity:0;transition:opacity .25s}
.drawer.open .shade{opacity:1}
.drawer aside{position:absolute;top:0;right:0;height:100%;width:min(440px,100%);background:var(--yel);border-left:5px solid var(--ink);display:flex;flex-direction:column;transform:translateX(105%);transition:transform .3s cubic-bezier(.2,.9,.3,1.2)}
.drawer.open aside{transform:none}
.drawer header{display:flex;justify-content:space-between;align-items:center;padding:20px 22px;border-bottom:4px solid var(--ink)}
.drawer header h2{font-size:44px}
.x{width:50px;height:50px;border:4px solid var(--ink);border-radius:50%;background:var(--paper);font:400 26px/1 "Brush",cursive;cursor:pointer;color:var(--ink)}
.lines{flex:1;overflow:auto;padding:12px 22px;margin:0;list-style:none}
.lines li{display:grid;grid-template-columns:76px 1fr auto;gap:14px;align-items:center;padding:14px 0;border-bottom:3px solid var(--ink)}
.lines img{width:76px;height:76px;object-fit:cover;border:3px solid var(--ink);border-radius:12px;background:var(--paper)}
.lines h3{font-size:24px}.lines p{margin:2px 0 6px;font-size:16px}
.lines .qty{height:42px;border-width:3px}.lines .qty button{width:34px;font-size:24px}.lines .qty output{min-width:24px;font-size:20px}
.lines .rm{background:none;border:0;font:inherit;font-size:15px;text-decoration:underline;cursor:pointer;color:var(--ink);padding:0;margin-left:10px}
.empty{padding:40px 22px;font-size:20px}
.foot{border-top:4px solid var(--ink);padding:18px 22px 24px;background:var(--paper)}
.foot .sum{display:flex;justify-content:space-between;font:400 30px/1 "Brush",cursive;margin-bottom:6px}
.foot small{display:block;font-size:15px;margin-bottom:14px}
.foot .btn{width:100%;justify-content:center}
.note{margin:14px 0 0;font-size:17px;padding:12px 14px;border:3px solid var(--ink);border-radius:12px;background:var(--yel)}
.toast{position:fixed;left:50%;bottom:26px;translate:-50% 220%;visibility:hidden;background:var(--ink);color:var(--yel);font:400 24px/1 "Brush",cursive;padding:16px 24px;border-radius:16px;border:4px solid var(--yel);transition:translate .3s;z-index:60}
.toast.on{translate:-50% 0;visibility:visible}
.logo{white-space:nowrap}
@media(max-width:480px){nav .wrap>a.btn{display:none}}
@media(max-width:820px){.pp{grid-template-columns:1fr;gap:34px}.thumbs button{width:76px;height:76px}}
@media (prefers-reduced-motion:reduce){.drawer aside,.prod .ph{transition:none}}

/* ---------- hero ---------- */
.shero{overflow:hidden;border-bottom:4px solid var(--ink);position:relative}
.shero .wrap{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:30px;align-items:center;min-height:560px;padding-top:30px;padding-bottom:40px}
.hand{font:400 34px/1 "Brush",cursive;color:var(--red);margin:0 0 4px;transform:rotate(-4deg);display:inline-block}
.shero h1{font-size:clamp(84px,13vw,176px);line-height:.82;margin:0 0 22px;letter-spacing:-.01em}
.shero .lede{font-size:22px;max-width:40ch;margin:0 0 28px}
.sh-art{position:relative;aspect-ratio:1;max-width:540px;width:100%;justify-self:center}
.sh-art .rays{position:absolute;inset:-6%;width:112%;height:112%;animation:spin 60s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.hero-tee{position:absolute;left:8%;top:14%;width:68%;height:auto;border:5px solid var(--ink);border-radius:26px;box-shadow:12px 14px 0 var(--ink);transform:rotate(-5deg);background:#fff}
.kev{position:absolute;right:0;bottom:2%;width:42%;transform:rotate(8deg);animation:peek 3.2s ease-in-out infinite}
@keyframes peek{50%{transform:rotate(3deg) translateY(-10px)}}
.bubble{position:absolute;right:2%;top:2%;background:#fff;border:4px solid var(--ink);border-radius:22px;padding:12px 18px;font:400 26px/1.05 "Brush",cursive;box-shadow:6px 7px 0 var(--ink);transform:rotate(5deg);margin:0}
.bubble::after{content:"";position:absolute;left:30px;bottom:-20px;border:12px solid transparent;border-top:14px solid var(--ink)}
.star{position:absolute;width:46px;animation:twk 2.4s ease-in-out infinite}.star.s1{left:0;bottom:16%}.star.s2{left:62%;top:-2%;width:34px;animation-delay:-1.2s}
@keyframes twk{50%{transform:scale(1.25) rotate(20deg)}}
/* ---------- ticker band ---------- */
.bandwrap{overflow:hidden;margin-top:-20px;padding:10px 0;position:relative;z-index:3}
.sticker-band{background:var(--red);color:#fff;border-block:4px solid var(--ink);overflow:hidden;white-space:nowrap;transform:rotate(-1.4deg);margin:0 -10px}
.sticker-band .tk{display:inline-block;padding:14px 0;font:400 28px/1 "Brush",cursive;animation:tick 26s linear infinite}
.sticker-band span{margin:0 22px}.sticker-band i{font-style:normal;color:var(--yel)}
@keyframes tick{to{transform:translateX(-50%)}}
/* ---------- product drop (black band) ---------- */
.drop{background:var(--ink);color:var(--yel);padding:90px 0 100px;margin-top:-30px}
.dh{margin-bottom:40px}.dh h2{font-size:clamp(50px,7vw,92px);display:inline-block;position:relative}
.squig{position:absolute;left:0;bottom:-14px;width:100%;height:20px}
.dh p{font-size:21px;margin:18px 0 0;max-width:50ch}
.drop .dh p{color:#fff}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:32px}
.grid.two{grid-template-columns:repeat(auto-fill,minmax(250px,340px))}
.prod{display:flex;flex-direction:column;text-decoration:none;color:var(--ink);background:var(--paper);border:4px solid var(--ink);border-radius:22px;box-shadow:8px 9px 0 var(--yel);transition:transform .2s,box-shadow .2s}
.prod:nth-child(odd){transform:rotate(-1deg)}.prod:nth-child(even){transform:rotate(.8deg)}
a.prod:hover{transform:rotate(0) translateY(-8px);box-shadow:12px 15px 0 var(--red)}
.prod .ph{position:relative;border-bottom:4px solid var(--ink);border-radius:18px 18px 0 0;overflow:hidden}
.prod img{display:block;width:100%;height:auto;aspect-ratio:1;object-fit:cover}
.prod .alt{position:absolute;inset:0;opacity:0;transition:opacity .25s}a.prod:hover .alt{opacity:1}
.pricetag{position:absolute;left:14px;top:14px;background:var(--red);color:#fff;border:4px solid var(--ink);border-radius:50px;padding:8px 16px;font:400 26px/1 "Brush",cursive;transform:rotate(-8deg);box-shadow:3px 4px 0 var(--ink)}
.pricetag.soon{background:var(--yel);color:var(--ink)}
.cb{padding:18px 20px 20px;display:flex;flex-direction:column;gap:6px;flex:1}
.cb h3{font-size:34px}.cb p{margin:0;font-size:17px;line-height:1.35;flex:1}
.go{display:inline-flex;align-items:center;gap:8px;font:400 22px/1 "Brush",cursive;color:var(--red);margin-top:8px}
a.prod:hover .go svg{transform:translateX(5px)}.go svg{transition:transform .2s}
/* ---------- perks ---------- */
.perks2{padding:70px 0}
.perks2 .wrap{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:26px}
.perk{background:var(--paper);border:4px solid var(--ink);border-radius:18px 24px 16px 22px;padding:22px 24px;box-shadow:6px 7px 0 var(--ink)}
.perk svg{width:46px;height:46px}.perk h3{font-size:32px;margin:8px 0 4px}.perk p{margin:0;font-size:18px}
/* ---------- coming later ---------- */
.later{background:var(--paper);border-top:4px solid var(--ink);padding:80px 0 90px}
.soonitem{box-shadow:8px 9px 0 var(--ink);border-style:dashed}
.soonitem img{filter:saturate(.85)}
/* ---------- product page ---------- */
.pwrap{position:relative}
.crumbs{font-size:17px;margin:22px 0 0}
.pp{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);gap:50px;padding:24px 0 80px;align-items:start}
.gal{position:sticky;top:96px}
.gal .main{position:relative;border:5px solid var(--ink);border-radius:26px;background:var(--paper);box-shadow:12px 14px 0 var(--ink);transform:rotate(-1.2deg)}
.gal .main img{display:block;width:100%;height:auto;aspect-ratio:1;object-fit:cover;border-radius:21px}
.gal .star{right:-16px;top:-18px;left:auto;bottom:auto;width:56px}
.thumbs{display:flex;gap:14px;margin-top:26px}
.thumbs button{width:92px;height:92px;padding:0;border:4px solid var(--ink);border-radius:14px;overflow:hidden;background:var(--paper);cursor:pointer;opacity:.6}
.thumbs button[aria-pressed=true]{opacity:1;box-shadow:4px 5px 0 var(--ink)}
.thumbs img{width:100%;height:100%;object-fit:cover;display:block}
.info{background:var(--paper);border:5px solid var(--ink);border-radius:22px 28px 20px 26px;padding:34px 34px 30px;box-shadow:12px 14px 0 var(--ink)}
.info h1{font-size:clamp(48px,5.6vw,74px);margin:0 0 12px}
.price{margin:0 0 18px}.price span{display:inline-block;background:var(--red);color:#fff;border:4px solid var(--ink);border-radius:50px;padding:8px 20px;font:400 38px/1 "Brush",cursive;transform:rotate(-3deg);box-shadow:4px 5px 0 var(--ink)}
.info .blurb{font-size:20px;margin:0 0 24px}
.facts{list-style:none;padding:20px 0 0;margin:0 0 22px;font-size:17px;border-top:3px dashed var(--ink)}
.facts li{padding-left:30px;position:relative;margin:0 0 8px}
.facts li::before{content:"";position:absolute;left:4px;top:.5em;width:12px;height:12px;border-radius:50%;background:var(--red);border:2px solid var(--ink)}
.ship{display:flex;gap:12px;align-items:center;background:var(--yel);border:3px solid var(--ink);border-radius:14px;padding:12px 16px;font-size:16px;margin:0}
.ship svg{flex:none}
.review{background:var(--yel);border-top:4px solid var(--ink);padding:60px 0}
.review .wrap{display:flex;gap:34px;align-items:center;max-width:900px}
.rk{width:150px;flex:none;transform:rotate(-8deg)}
.review blockquote{margin:0;background:var(--paper);border:4px solid var(--ink);border-radius:24px;padding:24px 30px;box-shadow:8px 9px 0 var(--ink);position:relative}
.review blockquote::before{content:"";position:absolute;left:-26px;top:40%;border:13px solid transparent;border-right:16px solid var(--ink)}
.review p{font:400 clamp(26px,3vw,36px)/1.15 "Brush",cursive;margin:0 0 10px}
.review cite{font-style:normal;font-size:17px}
@media(max-width:860px){.shero .wrap{grid-template-columns:1fr;min-height:0}.sh-art{max-width:420px}.pp{grid-template-columns:1fr;gap:34px}.gal{position:static}.info{padding:26px 22px}}
@media(max-width:560px){.review .wrap{flex-direction:column;text-align:center}.rk{width:110px}.review blockquote::before{display:none}.bubble{font-size:20px}}
@media (prefers-reduced-motion:reduce){.sh-art .rays,.kev,.star,.sticker-band .tk{animation:none}}
"""

CART_ICON = '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="M3 4h2.6l2.3 11h10.4L21 7H7" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/><circle cx="9.5" cy="19.5" r="1.7" fill="currentColor"/><circle cx="17" cy="19.5" r="1.7" fill="currentColor"/></svg>'
PERKS = [('<path d="M3 7h11v9H3zM14 10h4l3 3v3h-7" fill="none" stroke="#141414" stroke-width="2.4" stroke-linejoin="round"/><circle cx="7" cy="18" r="2" fill="#E61E28" stroke="#141414" stroke-width="1.6"/><circle cx="17" cy="18" r="2" fill="#E61E28" stroke="#141414" stroke-width="1.6"/>', "free US shipping over $75"),
         ('<path d="M12 3c4 3 6 6 6 10a6 6 0 0 1-12 0c0-4 2-7 6-10Z" fill="#fff" stroke="#141414" stroke-width="2.4"/><path d="M9 14c1 2 2 2.5 3 2.5" fill="none" stroke="#E61E28" stroke-width="2.4" stroke-linecap="round"/>', "printed when you order, nothing wasted"),
         ('<rect x="4" y="9" width="16" height="11" rx="2" fill="#fff" stroke="#141414" stroke-width="2.4"/><path d="M8 9V7a4 4 0 0 1 8 0v2" fill="none" stroke="#141414" stroke-width="2.4"/><circle cx="12" cy="14.5" r="1.8" fill="#E61E28"/>', "secure checkout by Stripe")]


ARROW = '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M4 12h15M13 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>'
STAR = '<svg viewBox="0 0 40 40" aria-hidden="true"><path d="M20 3 24 15 37 16 27 24 30 37 20 30 10 37 13 24 3 16 16 15Z" fill="#E61E28" stroke="#141414" stroke-width="3" stroke-linejoin="round"/></svg>'
TRUCK = '<svg viewBox="0 0 24 24" width="30" height="30" aria-hidden="true"><path d="M3 7h11v9H3zM14 10h4l3 3v3h-7" fill="#fff" stroke="#141414" stroke-width="2.2" stroke-linejoin="round"/><circle cx="7" cy="18" r="2" fill="#E61E28" stroke="#141414" stroke-width="1.6"/><circle cx="17" cy="18" r="2" fill="#E61E28" stroke="#141414" stroke-width="1.6"/></svg>'
KEVIN = '''<svg viewBox="0 0 400 400" aria-hidden="true"><path d="M200 50 C290 46 352 110 350 200 C356 290 292 352 200 348 C110 352 46 292 50 200 C44 110 108 52 200 50Z" fill="#fff" stroke="#141414" stroke-width="14" stroke-linejoin="round"/>
<ellipse cx="148" cy="170" rx="44" ry="48" fill="#fff" stroke="#141414" stroke-width="10"/><ellipse cx="252" cy="170" rx="44" ry="48" fill="#fff" stroke="#141414" stroke-width="10"/>
<circle class="pu" cx="160" cy="186" r="13" fill="#141414"/><circle class="pu" cx="264" cy="186" r="13" fill="#141414"/><ellipse cx="200" cy="272" rx="30" ry="40" fill="#141414"/>
<path d="M330 40c18-18 52-8 46 18-4 16-24 18-24 36" fill="none" stroke="#E61E28" stroke-width="16" stroke-linecap="round"/><circle cx="352" cy="124" r="9" fill="#E61E28"/>
<ellipse cx="362" cy="236" rx="9" ry="13" fill="#5AAAFF" stroke="#141414" stroke-width="3"/></svg>'''


def _rays():
    import math
    out = []
    for i in range(24):
        a = i / 24 * 2 * math.pi
        r1 = 98 if i % 2 else 80
        out.append(f'<line x1="{38 * math.cos(a):.1f}" y1="{38 * math.sin(a):.1f}" x2="{r1 * math.cos(a):.1f}" y2="{r1 * math.sin(a):.1f}" stroke="#141414" stroke-width="{3 if i % 2 else 4.5}" stroke-linecap="round"/>')
    return "".join(out)


RAYS = _rays()


def money(c):
    return f"${c / 100:.2f}".replace(".00", "")


def variants(p):
    sizes = p.get("options", {}).get("size") or [None]
    out = []
    for s in sizes:
        sku = p["slug"] + (f"-{s.lower()}" if s else "")
        out.append({"sku": sku, "size": s, "price_cents": p["price_cents"] + p.get("upcharge_cents", {}).get(s, 0)})
    return out


def build(root, site, yt, page_css, E, ld, now):
    store = json.loads((root / "data/store.json").read_text(encoding="utf-8"))
    live, prods = store.get("live", False), store["products"]
    sellable = [p for p in prods if not p.get("later")]
    sh = store["shipping"]

    catalog = {}
    for p in sellable:
        for v in variants(p):
            catalog[v["sku"]] = {"name": p["name"] + (f" ({v['size']})" if v["size"] else ""), "price_cents": v["price_cents"],
                                 "img": "/" + p["images"][0], "slug": p["slug"], "size": v["size"]}
    api = root / "api"
    api.mkdir(exist_ok=True)
    (api / "_catalog.js").write_text("// generated by shop.py from data/store.json: the only prices checkout trusts\nmodule.exports = "
                                     + json.dumps({"currency": store["currency"], "shipping": sh, "site": site,
                                                   "items": {k: {"name": v["name"], "price_cents": v["price_cents"]} for k, v in catalog.items()}},
                                                  indent=1) + ";\n", encoding="utf-8")

    out = root / "shop"
    out.mkdir(exist_ok=True)
    (out / "shop.css").write_text(page_css + SHOP_CSS, encoding="utf-8")
    (out / "cart.js").write_text(CART_JS.replace("__CAT__", json.dumps(catalog)).replace("__FREE__", str(sh.get("free_over_cents", 0))), encoding="utf-8")

    robots = "index, follow, max-image-preview:large" if live else "noindex, nofollow"
    ribbon = "" if live else '<div class="ribbon">Preview: the shop isn\'t open yet, so checkout is switched off.</div>'

    def page(title, desc, path, body, extra_head=""):
        return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{E(site + path)}">
<meta name="theme-color" content="#FFD63C">
<link rel="icon" href="/favicon.ico" sizes="any"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta property="og:site_name" content="Squiggle Sim"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{E(site + path)}">
<link rel="preload" href="/fonts/CaveatBrush-Regular.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/PatrickHand-Regular.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/shop/shop.css">
{extra_head}
</head>
<body>
{ribbon}
<nav aria-label="Main"><div class="wrap"><a class="logo" href="/"><img src="/img/icon-192.png" alt="" width="44" height="44">squiggle sim</a>
<a class="btn" href="/shop" style="box-shadow:none;border-color:transparent;background:none">shop</a>
<button class="navcart" type="button" data-open-cart aria-label="Open cart">{CART_ICON}cart <b data-count>0</b></button></div></nav>
<main>
{body}
</main>
<div class="drawer" id="cart" aria-hidden="true">
  <div class="shade" data-close-cart></div>
  <aside role="dialog" aria-modal="true" aria-labelledby="cart-title">
    <header><h2 id="cart-title">your cart</h2><button class="x" type="button" data-close-cart aria-label="Close cart">x</button></header>
    <ul class="lines" id="lines"></ul>
    <div class="foot">
      <div class="sum"><span>subtotal</span><span id="subtotal">$0</span></div>
      <small id="shipnote">Shipping and any tax are added at checkout.</small>
      <button class="btn red big" type="button" id="checkout">check out</button>
      <p class="note" id="cartnote" hidden></p>
    </div>
  </aside>
</div>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
<footer><div class="wrap"><a href="/">Squiggle Sim home</a><a href="/shop">Shop</a><a href="{E(yt)}" target="_blank" rel="noopener">YouTube</a><span>&copy; {now.year} Squiggle Sim. Real facts, ridiculous outcomes.</span></div></footer>
<script src="/shop/cart.js" defer></script>
</body>
</html>
'''

    def tag(p):
        if p.get("later"):
            return '<span class="pricetag soon">soon</span>'
        return f'<span class="pricetag">{"from " if p.get("upcharge_cents") else ""}{money(p["price_cents"])}</span>'

    def card(p, small=False):
        imgs = p["images"]
        alt_img = f'<img class="alt" src="/{E(imgs[1])}" alt="" loading="lazy" width="1000" height="1000">' if len(imgs) > 1 else ""
        inner = f'''<div class="ph"><img src="/{E(imgs[0])}" alt="{E(p['name'])}" loading="lazy" width="640" height="640">{alt_img}{tag(p)}</div>
<div class="cb"><h3>{E(p['name'])}</h3><p>{E(p['blurb'].split('. ')[0].rstrip('.'))}.</p>{'' if p.get('later') else '<span class="go">see it ' + ARROW + '</span>'}</div>'''
        cls = "prod soonitem" if p.get("later") else "prod"
        return f'<div class="{cls}">{inner}</div>' if p.get("later") else f'<a class="{cls}" href="/shop/{E(p["slug"])}">{inner}</a>'

    later = [p for p in prods if p.get("later")]
    tick = "".join(f"<span>{t}</span><i>*</i>" for t in ["printed when you order", "free US shipping over " + money(sh["free_over_cents"]), "kevin approved", "secure checkout by stripe", "nothing sits in a warehouse"]) * 2
    perks = "".join(f'<div class="perk"><svg viewBox="0 0 24 24" aria-hidden="true">{svg}</svg><h3>{h}</h3><p>{t}</p></div>' for (svg, t), h in zip(PERKS, ["free shipping", "made fresh", "safe checkout"]))
    body = f'''<header class="shero"><div class="wrap">
  <div class="sh-copy">
    <p class="hand">the official</p>
    <h1>merch<br>shop</h1>
    <p class="lede">Kevin's face, on things you can actually own. Everything is printed the moment you order it and shipped straight to your door.</p>
    <div class="row"><a class="btn red big" href="#drop">shop the first drop</a><a class="btn big" href="#later">what's coming</a></div>
  </div>
  <div class="sh-art" aria-hidden="true">
    <svg class="rays" viewBox="-100 -100 200 200">{RAYS}</svg>
    <img class="hero-tee" src="/{E(sellable[0]['images'][0])}" alt="" width="640" height="640">
    <div class="kev">{KEVIN}</div>
    <p class="bubble">wait... is that<br>MY face?!</p>
    <span class="star s1">{STAR}</span><span class="star s2">{STAR}</span>
  </div>
</div></header>
<div class="bandwrap" aria-hidden="true"><div class="sticker-band"><div class="tk">{tick}</div></div></div>
<section class="drop" id="drop"><div class="wrap">
  <div class="dh"><h2>the first drop<svg class="squig" viewBox="0 0 300 20" preserveAspectRatio="none"><path d="M3 12 C40 2 60 20 100 10 S160 2 200 11 S260 18 297 7" fill="none" stroke="#E61E28" stroke-width="6" stroke-linecap="round"/></svg></h2>
  <p>{len(sellable)} things. All of them have Kevin on them. That's the whole idea.</p></div>
  <div class="grid">{"".join(card(p) for p in sellable)}</div>
</div></section>
<section class="perks2"><div class="wrap">{perks}</div></section>
{f'<section class="later" id="later"><div class="wrap"><div class="dh"><h2>coming as limited drops</h2><p>Kevin in plush and vinyl. These get made in one batch, so they open for a short time only. <a href="{E(yt)}?sub_confirmation=1" target="_blank" rel="noopener">Subscribe on YouTube</a> to hear first.</p></div><div class="grid two">{"".join(card(p) for p in later)}</div></div></section>' if later else ""}'''
    (out / "index.html").write_text(page("Shop | Squiggle Sim", "Squiggle Sim merch: the shocked tee, the what if? hoodie, the Kevin mug and stickers.", "/shop", body), encoding="utf-8")

    for p in sellable:
        vs = variants(p)
        imgs = p["images"]
        thumbs = "".join(f'<button type="button" aria-pressed="{str(i == 0).lower()}" data-img="/{E(im)}" aria-label="Show photo {i + 1}"><img src="/{E(im)}" alt="" width="92" height="92"></button>' for i, im in enumerate(imgs))
        sizes = ""
        chart = ""
        if p.get("options", {}).get("size"):
            radios = "".join(f'<label><input type="radio" name="size" value="{E(v["sku"])}" data-price="{v["price_cents"]}"{" checked" if v["size"] == "M" else ""}><span>{E(v["size"])}</span></label>' for v in vs)
            sc = p.get("size_chart")
            chart_btn = '<button type="button" data-chart>size guide</button>' if sc else ""
            sizes = f'<fieldset><legend>pick a size {chart_btn}</legend><div class="sizes">{radios}</div></fieldset>'
            if sc:
                rows = "".join(f"<tr><td>{E(k)}</td>" + "".join(f"<td>{x}</td>" for x in v) + "</tr>" for k, v in sc["rows"].items())
                chart = f'''<dialog class="chart" id="chart"><h2 style="font-size:40px">size guide</h2><p style="margin:4px 0 0">Measured flat, in {E(sc["unit"])}. Width is armpit to armpit.</p>
<table><thead><tr><th>size</th>{"".join(f"<th>{E(c)}</th>" for c in sc["cols"])}</tr></thead><tbody>{rows}</tbody></table>
<form method="dialog"><button class="btn" type="submit">got it</button></form></dialog>'''
        default = next((v for v in vs if v["size"] == "M"), vs[0])
        facts = "".join(f"<li>{E(d)}</li>" for d in p.get("details", []))
        others = [o for o in prods if o is not p][:3]
        data = {"@context": "https://schema.org", "@type": "Product", "name": p["name"], "description": p["blurb"],
                "image": [site + "/" + i for i in imgs], "brand": {"@type": "Brand", "name": "Squiggle Sim"}, "sku": default["sku"],
                "offers": {"@type": "Offer", "priceCurrency": store["currency"].upper(), "price": f"{default['price_cents'] / 100:.2f}",
                           "availability": "https://schema.org/InStock" if live else "https://schema.org/PreOrder",
                           "url": f"{site}/shop/{p['slug']}"}}
        body = f'''<div class="pwrap"><div class="wrap">
<p class="crumbs"><a href="/shop">Shop</a> / {E(p["name"])}</p>
<div class="pp">
  <div class="gal"><div class="main"><img id="mainimg" src="/{E(imgs[0])}" alt="{E(p['name'])}" width="1000" height="1000"><span class="star s1">{STAR}</span></div><div class="thumbs">{thumbs}</div></div>
  <form class="info" id="buy" data-sku="{E(default['sku'])}">
    <h1>{E(p["name"])}</h1>
    <p class="price"><span id="price">{money(default["price_cents"])}</span></p>
    <p class="blurb">{E(p["blurb"])}</p>
    {sizes}
    <div class="buy"><div class="qty"><button type="button" data-q="-1" aria-label="One fewer">-</button><output id="q">1</output><button type="button" data-q="1" aria-label="One more">+</button></div>
    <button class="btn red big" type="submit">{CART_ICON}add to cart</button></div>
    <ul class="facts">{facts}</ul>
    <p class="ship">{TRUCK}<span>Printed when you order, then ships in 3 to 8 business days. {money(sh["standard_cents"])} US shipping, free over {money(sh["free_over_cents"])}.</span></p>
  </form>
</div></div></div>
<section class="review"><div class="wrap"><div class="rk">{KEVIN}</div><blockquote><p>&ldquo;{E(p.get("kevin", ""))}&rdquo;</p><cite>Kevin, professional simulation survivor &middot; &#9733;&#9733;&#9733;&#9733;&#9733;</cite></blockquote></div></section>
<section class="drop"><div class="wrap"><div class="dh"><h2>more kevin</h2></div><div class="grid">{"".join(card(o) for o in others)}</div></div></section>
{chart}'''
        d = out / p["slug"]
        d.mkdir(exist_ok=True)
        (d / "index.html").write_text(page(f'{p["name"]} | Squiggle Sim shop', p["blurb"][:155], f"/shop/{p['slug']}", body, ld(data)), encoding="utf-8")

    d = out / "thanks"
    d.mkdir(exist_ok=True)
    (d / "index.html").write_text(page("Thanks for your order | Squiggle Sim", "Order received.", "/shop/thanks",
        f'''<div class="wrap" style="padding:90px 20px 120px;text-align:center"><h1 style="font-size:clamp(60px,9vw,110px)">order received!</h1>
<p style="font-size:22px;max-width:46ch;margin:10px auto 30px">Kevin is already panicking about getting it printed. You'll get a receipt by email now, and tracking once it ships.</p>
<div class="row" style="justify-content:center"><a class="btn red big" href="/">back to the simulations</a><a class="btn big" href="/shop">keep shopping</a></div></div>
<script>try{{localStorage.removeItem("ss-cart")}}catch(e){{}}</script>'''), encoding="utf-8")
    return [f"{site}/shop"] + [f"{site}/shop/{p['slug']}" for p in sellable] if live else []


CART_JS = r"""(()=>{
const CAT=__CAT__, FREE=__FREE__, KEY="ss-cart";
const $=s=>document.querySelector(s);
const money=c=>"$"+(c/100).toFixed(2).replace(".00","");
let cart=[];
try{cart=JSON.parse(localStorage.getItem(KEY)||"[]").filter(l=>CAT[l.sku]&&l.qty>0)}catch(e){cart=[]}
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(cart))}catch(e){}};
const drawer=$("#cart"),lines=$("#lines");
let lastFocus=null;
function render(){
  const n=cart.reduce((a,l)=>a+l.qty,0);
  document.querySelectorAll("[data-count]").forEach(b=>b.textContent=n);
  if(!cart.length){lines.innerHTML='<li class="empty" style="display:block;border:0">Your cart is empty. Kevin is shocked, but not surprised.</li>';}
  else lines.innerHTML=cart.map((l,i)=>{const c=CAT[l.sku];return `<li><img src="${c.img}" alt=""><div><h3>${c.name.replace(/ \(.*/,"")}</h3><p>${c.size?("size "+c.size+" · "):""}${money(c.price_cents)}</p>
  <div style="display:flex;align-items:center"><div class="qty"><button type="button" data-i="${i}" data-d="-1" aria-label="One fewer">-</button><output>${l.qty}</output><button type="button" data-i="${i}" data-d="1" aria-label="One more">+</button></div><button class="rm" type="button" data-rm="${i}">remove</button></div></div><b style="font:400 24px/1 Brush,cursive">${money(c.price_cents*l.qty)}</b></li>`}).join("");
  const sub=cart.reduce((a,l)=>a+CAT[l.sku].price_cents*l.qty,0);
  $("#subtotal").textContent=money(sub);
  $("#shipnote").textContent=FREE&&sub>=FREE?"Free US shipping on this order. Any tax is added at checkout.":(FREE?`Add ${money(FREE-sub)} more for free US shipping. Shipping and any tax are added at checkout.`:"Shipping and any tax are added at checkout.");
  $("#checkout").disabled=!cart.length;
}
function open(){lastFocus=document.activeElement;drawer.classList.add("open");drawer.setAttribute("aria-hidden","false");$("#cartnote").hidden=true;setTimeout(()=>drawer.querySelector(".x").focus(),50)}
function close(){drawer.classList.remove("open");drawer.setAttribute("aria-hidden","true");lastFocus&&lastFocus.focus()}
document.addEventListener("click",e=>{
  const t=e.target.closest("button,[data-close-cart]");if(!t)return;
  if(t.matches("[data-open-cart]"))open();
  if(t.matches("[data-close-cart]"))close();
  if(t.dataset.d){const l=cart[+t.dataset.i];l.qty=Math.max(0,Math.min(10,l.qty+ +t.dataset.d));cart=cart.filter(x=>x.qty>0);save();render()}
  if(t.dataset.rm){cart.splice(+t.dataset.rm,1);save();render()}
});
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&drawer.classList.contains("open"))close()});
function toast(msg){const t=$("#toast");t.textContent=msg;t.classList.add("on");clearTimeout(toast.h);toast.h=setTimeout(()=>t.classList.remove("on"),2200)}
const form=$("#buy");
if(form){
  let q=1;const qo=$("#q");
  form.querySelectorAll("[data-q]").forEach(b=>b.addEventListener("click",()=>{q=Math.max(1,Math.min(10,q+ +b.dataset.q));qo.textContent=q}));
  form.querySelectorAll('input[name=size]').forEach(r=>r.addEventListener("change",()=>{$("#price").textContent=money(+r.dataset.price)}));
  form.addEventListener("submit",e=>{e.preventDefault();
    const r=form.querySelector("input[name=size]:checked");const sku=r?r.value:form.dataset.sku;
    const l=cart.find(x=>x.sku===sku);if(l)l.qty=Math.min(10,l.qty+q);else cart.push({sku,qty:q});
    save();render();toast("added to cart!");open()});
  document.querySelectorAll(".thumbs button").forEach(b=>b.addEventListener("click",()=>{
    $("#mainimg").src=b.dataset.img;document.querySelectorAll(".thumbs button").forEach(x=>x.setAttribute("aria-pressed",x===b))}));
  const cb=document.querySelector("[data-chart]");if(cb)cb.addEventListener("click",()=>$("#chart").showModal());
}
$("#checkout").addEventListener("click",async()=>{
  const btn=$("#checkout"),note=$("#cartnote");btn.disabled=true;btn.textContent="one sec...";note.hidden=true;
  try{
    const r=await fetch("/api/checkout",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({items:cart})});
    const j=await r.json().catch(()=>({}));
    if(r.ok&&j.url){location.href=j.url;return}
    note.textContent=j.message||"Checkout didn't start. Please try again in a minute.";note.hidden=false;
  }catch(e){note.textContent="Couldn't reach checkout. Check your connection and try again.";note.hidden=false}
  btn.textContent="check out";btn.disabled=!cart.length;
});
render();
})();
"""
