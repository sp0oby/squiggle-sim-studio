"""Print-ready merch art for Squiggle Sim. Vector SVG -> 300 dpi transparent PNG."""
import cairosvg, sys
from pathlib import Path
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
INK, YEL, RED, WHITE = "#141414", "#FFD63C", "#E61E28", "#FFFFFF"

def face(x, y, s, line=INK, fill=WHITE, q=True, sweat=True):
    """Kevin's shocked face, 400-unit design placed at x,y scaled by s."""
    g = f'''<g transform="translate({x} {y}) scale({s})">
<path d="M200 50 C290 46 352 110 350 200 C356 290 292 352 200 348 C110 352 46 292 50 200 C44 110 108 52 200 50Z" fill="{fill}" stroke="{line}" stroke-width="13" stroke-linejoin="round"/>
<ellipse cx="148" cy="170" rx="44" ry="48" fill="{fill}" stroke="{line}" stroke-width="10"/>
<ellipse cx="252" cy="170" rx="44" ry="48" fill="{fill}" stroke="{line}" stroke-width="10"/>
<circle cx="152" cy="176" r="12" fill="{line}"/><circle cx="256" cy="176" r="12" fill="{line}"/>
<ellipse cx="200" cy="272" rx="30" ry="40" fill="{line}"/>'''
    if q:
        g += f'<text x="330" y="92" font-family="Caveat Brush" font-size="130" fill="{RED}" transform="rotate(14 340 60)">?</text>'
    if sweat:
        g += f'<ellipse cx="358" cy="238" rx="9" ry="13" fill="#5AAAFF" stroke="{line}" stroke-width="3"/>'
    return g + "</g>"

def lines(cx, cy, r0, r1, n, color, w, gap=(-75, -20)):
    import math
    out = []
    for i in range(n):
        a = i / n * 2 * math.pi + (0.07 if i % 2 else 0)
        if gap[0] <= math.degrees(a) - 360 * (math.degrees(a) > 180) <= gap[1]:
            continue   # leave room for the red question mark
        rr = r1 if i % 2 == 0 else r1 * 0.82
        out.append(f'<line x1="{cx+r0*math.cos(a):.1f}" y1="{cy+r0*math.sin(a):.1f}" x2="{cx+rr*math.cos(a):.1f}" y2="{cy+rr*math.sin(a):.1f}" stroke="{color}" stroke-width="{w}" stroke-linecap="round"/>')
    return "".join(out)

def text(x, y, t, size, color, anchor="middle", rot=0, font="Caveat Brush"):
    t = t.replace("&", "&amp;").replace("'", "&#8217;")
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{color}" text-anchor="{anchor}" transform="rotate({rot} {x} {y})">{t}</text>'

def save(name, w, h, body):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{body}</svg>'
    (OUT / f"{name}.svg").write_text(svg)
    cairosvg.svg2png(bytestring=svg.encode(), write_to=str(OUT / f"{name}.png"), output_width=w, output_height=h, dpi=300)
    print(name, w, h)

# 1. Tee front (12x16 in @300dpi): Kevin with burst + wordmark. Printed on a yellow tee.
W, H = 3600, 4800
save("tee-front", W, H,
     lines(1800, 1750, 1150, 1650, 28, INK, 34) + face(1800 - 1250, 1750 - 1250, 6.25) +
     text(1800, 3880, "squiggle sim", 720, INK) + text(1800, 4480, "real facts. ridiculous outcomes.", 250, INK, font="Patrick Hand"))

# 2. Hoodie front (12x12 in): white-line Kevin + "what if?" for a black hoodie.
W = H = 3600
save("hoodie-front", W, H,
     lines(1800, 1350, 950, 1300, 20, WHITE, 30) + face(1800 - 1000, 1350 - 1000, 5.0, line=WHITE, fill=INK) +
     text(1800, 3350, "what if?", 1050, WHITE))

# 3. Mug wrap (11 oz, 9 x 3.5 in): face on each side, line in the middle. White mug.
W, H = 2700, 1050
save("mug-wrap", W, H,
     face(60, 125, 2.0) + face(W - 860, 125, 2.0) +
     text(W / 2, 420, "kevin suffers", 150, INK) + text(W / 2, 600, "so you don't", 150, INK) + text(W / 2, 780, "have to", 150, INK) +
     text(W / 2, 960, "squiggle sim", 110, RED))

# 4. Sticker sheet (5.83 x 8.27 in): six die-cut stickers, white borders drawn in.
W, H = 1750, 2480
def sticker_bg(x, y, w, h, r=60, fill=WHITE):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{INK}" stroke-width="12"/>'
sheet = ""
sheet += f'<circle cx="460" cy="470" r="380" fill="{YEL}" stroke="{INK}" stroke-width="14"/>' + face(160, 170, 1.5, q=False)
sheet += sticker_bg(930, 150, 700, 330, fill=YEL) + text(1280, 375, "what if?", 190, INK)
sheet += sticker_bg(930, 560, 700, 320, fill=RED) + text(1280, 780, "we simulated it", 120, WHITE)
sheet += f'<circle cx="460" cy="1350" r="330" fill="{WHITE}" stroke="{INK}" stroke-width="14"/>' + text(470, 1560, "?", 600, RED)
sheet += sticker_bg(930, 1020, 700, 620, fill=WHITE) + face(1080, 1040, 1.0, q=False, sweat=False) + text(1280, 1590, "kevin", 110, INK)
sheet += sticker_bg(140, 1820, 1490, 520, fill=INK) + text(885, 2050, "real facts.", 210, YEL) + text(885, 2260, "ridiculous outcomes.", 160, WHITE)
save("sticker-sheet", W, H, sheet)
