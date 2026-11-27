# Tiny SVG kit for the profile cards: blueprint tokens, embedded subset fonts, text widths, and the drawing
# shapes (sheet, card, chip, pill, mark). Every colour comes from scripts/tokens.json.
# Style rules, applied here so every card gets them: corners are sharp (radius capped at 2), and a "shadow"
# (a rect filled with the line colour and no stroke) is drawn as a dashed hidden-line offset instead.
import base64, io, json, os
from collections import defaultdict
from xml.sax.saxutils import escape
from fontTools.ttLib import TTFont
from fontTools import subset

HERE = os.path.dirname(os.path.abspath(__file__))
TOK = json.load(open(os.path.join(HERE, "tokens.json"), encoding="utf8"))

FONTS = {  # key: (family, weight, file): the whole sheet is lettered in IBM Plex Mono
    "f500": ("ZF", 500, "IBMPlexMono-Medium.ttf"),
    "f600": ("ZF", 600, "IBMPlexMono-SemiBold.ttf"),
    "f700": ("ZF", 700, "IBMPlexMono-Bold.ttf"),
    "m400": ("ZM", 400, "IBMPlexMono-Regular.ttf"),
    "m500": ("ZM", 500, "IBMPlexMono-Medium.ttf"),
}
_tt = {k: TTFont(os.path.join(HERE, "fonts", f)) for k, (_, _, f) in FONTS.items()}


def text_width(s, font, size):
    tt = _tt[font]
    cmap = tt.getBestCmap(); hmtx = tt["hmtx"]; upm = tt["head"].unitsPerEm
    w = 0
    for ch in s:
        g = cmap.get(ord(ch))
        w += hmtx[g][0] if g else upm * 0.55
    return w * size / upm


def wrap(s, font, size, maxw):
    words, lines, cur = s.split(" "), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if text_width(t, font, size) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def _subset_b64(font_key, chars):
    path = os.path.join(HERE, "fonts", FONTS[font_key][2])
    f = TTFont(path, recalcTimestamp=False)   # keep the font's own timestamp: the same input must give the same bytes
    opts = subset.Options(); opts.flavor = "woff2"; opts.layout_features = ["kern", "liga"]
    sub = subset.Subsetter(opts); sub.populate(text="".join(sorted(chars)) + " "); sub.subset(f)
    buf = io.BytesIO(); f.flavor = "woff2"; f.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


def mix(a, b, t):
    """t of colour a over colour b (both #rrggbb), like CSS color-mix."""
    a = [int(a[i:i + 2], 16) for i in (1, 3, 5)]; b = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x * t + y * (1 - t)):02x}" for x, y in zip(a, b))


def img_b64(path, mime=None):
    with open(path, "rb") as f:
        data = f.read()
    mime = mime or {"png": "image/png", "webp": "image/webp", "jpg": "image/jpeg"}[path.rsplit(".", 1)[1]]
    return f"data:{mime};base64," + base64.b64encode(data).decode()


class Svg:
    def __init__(self, w, h, theme, label):
        self.w, self.h, self.theme, self.label = w, h, theme, label
        self.c = TOK["color"][theme]
        self.parts, self.defs, self.css = [], [], []
        self.used = defaultdict(set)
        self._id = 0
        self.min_size = 999      # smallest font size drawn, checked by the tests
        self.overflow = []       # text that runs past the right edge, checked by the tests

    def uid(self, p="i"):
        self._id += 1
        return f"{p}{self._id}"

    def col(self, k):
        return self.c.get(k, k)

    def add(self, s):
        self.parts.append(s)

    def _track(self, s, x, font, size, anchor="start"):
        w = text_width(s, font, size)
        left = x - w if anchor == "end" else x - w / 2 if anchor == "middle" else x
        if left < -0.5 or left + w > self.w + 0.5:
            self.overflow.append(s)
        self.min_size = min(self.min_size, size)

    def text(self, x, y, s, font="f700", size=16, fill="text", anchor="start", cls="", extra=""):
        self.used[font].update(s)
        self._track(s, x, font, size, anchor)
        fam, wt, _ = FONTS[font]
        c = f' class="{cls}"' if cls else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-weight="{wt}" font-size="{size}" '
                 f'fill="{self.col(fill)}" text-anchor="{anchor}"{c} {extra}>{escape(s)}</text>')
        return text_width(s, font, size)

    def tspans(self, x, y, runs, font="m400", size=15, extra=""):
        """runs: list of (text, fill, font or None); one line of mixed colours."""
        fam, wt, _ = FONTS[font]
        out = []
        self._track("".join(t for t, _, _ in runs), x, font, size)
        for t, fill, f in runs:
            f = f or font
            self.used[f].update(t)
            out.append(f'<tspan font-weight="{FONTS[f][1]}" fill="{self.col(fill)}">{escape(t)}</tspan>')
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" xml:space="preserve" {extra}>{"".join(out)}</text>')

    def rect(self, x, y, w, h, fill="card", r=0, stroke=None, sw=2, extra=""):
        r = min(r, 2)
        if fill == "line" and not stroke:        # a hard shadow becomes a dashed hidden-line offset
            self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="none" '
                     f'stroke="{self.col("line")}" stroke-width="1" stroke-dasharray="4 3" opacity="0.7" {extra}/>')
            return
        s = f' stroke="{self.col(stroke)}" stroke-width="{sw}"' if stroke else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{self.col(fill)}"{s} {extra}/>')

    def board(self, x=1, y=1, w=None, h=None, dots=True, stroke=True):
        """The drawing sheet: paper, a dot grid, and (with stroke) a border, an inner frame and corner crosses."""
        w = w or self.w - 2; h = h or self.h - 2
        pid = self.uid("dots")
        if dots:
            dot = self.col("muted")
            self.defs.append(f'<pattern id="{pid}" width="20" height="20" patternUnits="userSpaceOnUse">'
                             f'<circle cx="10" cy="10" r="1.1" fill="{dot}" opacity="{0.34 if self.theme == "light" else 0.30}"/></pattern>')
        self.rect(x, y, w, h, "bg", 2, "line" if stroke else None, 2)
        if dots:
            self.add(f'<rect x="{x + 1}" y="{y + 1}" width="{w - 2}" height="{h - 2}" rx="1" fill="url(#{pid})"/>')
        if stroke and w > 200 and h > 100:
            ln, m = self.col("line"), 7
            gx = "".join(f"M{x + k} {y + m}V{y + h - m}" for k in range(80, int(w) - m, 80))
            gy = "".join(f"M{x + m} {y + k}H{x + w - m}" for k in range(80, int(h) - m, 80))
            self.add(f'<path d="{gx}{gy}" stroke="{ln}" stroke-width="0.6" opacity="0.14"/>')
            ticks = "".join(f"M{x + k} {y + m}v4M{x + k} {y + h - m}v-4" for k in range(20, int(w) - m, 20))
            ticks += "".join(f"M{x + m} {y + k}h4M{x + w - m} {y + k}h-4" for k in range(20, int(h) - m, 20))
            self.add(f'<path d="{ticks}" stroke="{ln}" stroke-width="0.8" opacity="0.45"/>')
            self.add(f'<rect x="{x + m}" y="{y + m}" width="{w - 2 * m}" height="{h - 2 * m}" fill="none" stroke="{ln}" stroke-width="0.8" opacity="0.55"/>')
            for cx, cy in ((x + m, y + m), (x + w - m, y + m), (x + m, y + h - m), (x + w - m, y + h - m)):
                self.add(f'<path d="M{cx - 6} {cy}H{cx + 6}M{cx} {cy - 6}V{cy + 6}" stroke="{self.col("hot")}" stroke-width="1.4"/>')

    def card(self, x, y, w, h, fill="card", r=2, shadow=4, sw=2, rot=0, dashed=False, extra=""):
        g = f'<g transform="rotate({rot} {x + w / 2:.1f} {y + h / 2:.1f})">' if rot else "<g>"
        self.add(g)
        if shadow:
            self.rect(x + shadow, y + shadow, w, h, "line", r)
        d = ' stroke-dasharray="7 5"' if dashed else ""
        self.rect(x, y, w, h, fill, r, "line", sw, d + extra)
        self.add("</g>")

    def chip(self, x, y, label, fill="card", font="m500", size=11, h=20, pad=7, sw=1.5, r=6, shadow=0, tcol="text"):
        w = text_width(label, font, size) + pad * 2
        if shadow:
            self.rect(x + shadow, y + shadow, w, h, "line", r)
        self.rect(x, y, w, h, fill, r, "line", sw)
        self.text(x + w / 2, y + h / 2 + size * 0.36, label, font, size, tcol, "middle")
        return w

    def pill(self, x, y, label, fill="go", tcol=None, size=11):
        tcol = tcol or ("#062b16" if fill == "go" else "text")
        return self.chip(x, y, label, fill, "m500", size, 20, 10, 1.5, 10, 0, tcol)

    def mark(self, x, y, size, letter="M"):
        """The monogram: a drawing-frame square with centre ticks and one big letter."""
        ln = self.col("line")
        self.rect(x + 4, y + 4, size, size, "line", 2)
        self.rect(x, y, size, size, "card", 2, "line", 2.5)
        t = size * 0.14
        for ax, ay, bx, by in ((x + size / 2, y, x + size / 2, y + t), (x + size / 2, y + size - t, x + size / 2, y + size),
                               (x, y + size / 2, x + t, y + size / 2), (x + size - t, y + size / 2, x + size, y + size / 2)):
            self.add(f'<path d="M{ax:.1f} {ay:.1f}L{bx:.1f} {by:.1f}" stroke="{ln}" stroke-width="2"/>')
        if letter:
            self.text(x + size / 2, y + size * 0.69, letter, "f700", int(size * 0.56), "text", "middle")
            return
        # a top-view aircraft drawn as a technical outline: centre line, body, wings, tail, wing-span dimension
        k, ox, oy = size / 100, x, y
        sw = max(1.2, 1.6 * k)
        body = ("M50 10C54 16 55 26 55 36V72L52 88H48L45 72V36C45 26 46 16 50 10Z"
                "M55 40L90 58V63L55 55ZM45 40L10 58V63L45 55ZM54 78L68 87V90L53 86ZM46 78L32 87V90L47 86Z")
        tint = self.col("lx")
        self.add(f'<g transform="translate({ox:.1f} {oy:.1f}) scale({k:.3f})">'
                 f'<path d="M50 3V97" stroke="{ln}" stroke-width="0.8" stroke-dasharray="6 3 1 3" opacity="0.7"/>'
                 f'<path d="{body}" fill="{tint}" stroke="{ln}" stroke-width="{sw / k:.2f}" stroke-linejoin="miter"/>'
                 f'<path d="M10 70H90M10 66V74M90 66V74" stroke="{self.col("hot")}" stroke-width="1.2"/>'
                 f'<circle cx="50" cy="30" r="3.2" fill="{self.col("hot")}" stroke="{ln}" stroke-width="0.8"/></g>')

    def image(self, x, y, w, h, href, r=0, stroke=True, pixel=False):
        cid = self.uid("clip")
        self.defs.append(f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath>')
        st = ' style="image-rendering:pixelated"' if pixel else ""
        self.add(f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="{href}" clip-path="url(#{cid})" preserveAspectRatio="xMidYMid slice"{st}/>')
        if stroke:
            self.rect(x, y, w, h, "none", r, "line", 2)

    def render(self):
        faces = []
        for k, chars in self.used.items():
            fam, wt, _ = FONTS[k]
            faces.append(f"@font-face{{font-family:{fam};font-weight:{wt};src:url(data:font/woff2;base64,{_subset_b64(k, chars)}) format('woff2')}}")
        css = "".join(faces) + "".join(self.css)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" '
                f'role="img" aria-label="{escape(self.label)}"><title>{escape(self.label)}</title>'
                f'<defs><style>{css}</style>{"".join(self.defs)}</defs>{"".join(self.parts)}</svg>')

    def save(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf8") as f:
            f.write(self.render())
