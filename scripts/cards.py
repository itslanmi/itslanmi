# Draws the blueprint cards, light and dark, from fetched data and profile.json.
# Every function returns an Svg; build.py renders and writes them. Layout sizes are in px of the SVG
# itself: boards are 880 wide, phone variants 440 wide, project cards 440.
from datetime import date

from svgkit import Svg, mix, text_width, wrap

THEMES = ("light", "dark")


def fmt(n):
    return f"{n:,}"


def short_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b')}"


def long_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b %Y')}"


def fit_size(text, font, size, maxw, floor):
    """The largest size from `size` down to `floor` where the text fits maxw."""
    while size > floor and text_width(text, font, size) > maxw:
        size -= 1
    return size


# ---------------------------------------------------------------- shared pieces
def sticker_link(s, x, y, w, h, size, label):
    """The one emphasised tag: solid ink with the profile address in paper colour."""
    s.rect(x + 4, y + 4, w, h, "line", 2)
    s.rect(x, y, w, h, "pop", 2, "line", 2)
    s.text(x + w / 2, y + h / 2 + size * 0.36, label, "f600", size, "on-pop", "middle")


def name_line(s, x, base, size, name):
    """'Hi, I'm Milan' with the name boxed like a callout."""
    lead = "Hi, I'm "
    w1 = text_width(lead, "f700", size)
    wz = text_width(name, "f700", size)
    s.rect(x + w1 - size * 0.12, base - size * 0.86, wz + size * 0.24, size * 1.1, "yt", 2, "line", 1.5)
    s.text(x, base, lead + name, "f700", size)


def hero_label(P, data):
    return f"Hi, I'm {P['name']}. {P['tagline']['value']}"


# ---------------------------------------------------------------- hero
def hero(t, data, P):
    s = Svg(880, 244, t, hero_label(P, data))
    s.board()
    s.mark(42, 44, 104, P["name"][:1])
    x0 = 176
    name_line(s, x0, 104, 52, P["name"])
    tag = P["tagline"]["value"]
    s.text(x0, 150, tag, "f500", fit_size(tag, "f500", 19, 880 - x0 - 40, 14), "muted")
    cx = x0
    for lab, fill in P["tags"]:
        cx += s.chip(cx, 172, lab, fill, "f600", 14, 32, 13, 1.5, 2, 3) + 14
    label = f"github.com/{P['user']}"
    w = text_width(label, "f600", 17) + 28
    sticker_link(s, 880 - 44 - w, 40, w, 40, 17, label)
    return s


# ---------------------------------------------------------------- badges
def badge(t, label, handle, fill):
    w = 26 + text_width(label, "f600", 17) + (10 + text_width(handle, "m400", 15) if handle else 0) + 10
    s = Svg(int(w) + 8, 46, t, f"{label} {handle}".strip())
    s.rect(4, 7, w - 4, 36, "line", 2)
    s.rect(1, 3, w - 4, 36, fill, 2, "line", 2)
    x = 15
    x += s.text(x, 27, label, "f600", 17) + 10
    if handle:
        s.text(x, 26, handle, "m400", 15)
    return s


# ---------------------------------------------------------------- whoami terminal
def terminal_rows(lines, size, maxw):
    """Wraps terminal lines to maxw. A one-run line wraps plainly; a [prefix, text] line (the arrows)
    wraps with a hanging indent, so continuation rows line up under the text."""
    rows = []
    for line in lines:
        plain = "".join(t for t, _, _ in line) if line else ""
        if line is None or text_width(plain, "m400", size) <= maxw:
            rows.append(line)
        elif len(line) == 1:
            rows += [[(part, line[0][1], line[0][2])] for part in wrap(plain, "m400", size, maxw)]
        elif len(line) == 2:
            (p, pf, pfont), (t, tf, tfont) = line
            parts = wrap(t, "m400", size, maxw - text_width(p, "m400", size))
            rows.append([(p, pf, pfont), (parts[0], tf, tfont)])
            rows += [[(" " * len(p), tf, None), (part, tf, tfont)] for part in parts[1:]]
        else:
            rows.append(line)
    return rows


def terminal_height(lines, size, lh, w, pad=24):
    rows = terminal_rows(lines, size, w - pad * 2)
    return int(38 + pad + size * 0.7 + sum(lh * 0.45 if r is None else lh for r in rows) - lh * 0.2 + pad)


def _terminal(s, x, y, w, h, title, lines, size, lh, pad=24):
    s.rect(x + 4, y + 4, w, h, "line", 2)
    s.rect(x, y, w, h, "screen", 2, "line", 2)
    s.add(f'<line x1="{x}" y1="{y + 38}" x2="{x + w}" y2="{y + 38}" stroke="{s.col("line")}" stroke-width="1.5"/>')
    for i in range(3):                      # three small drawing-sheet squares instead of window dots
        s.rect(x + 16 + i * 18, y + 13, 11, 11, "none", 0, "line", 1.5)
    s.text(x + w / 2, y + 25, title, "m400", 15, "on-screen-muted", "middle")
    ly = y + 38 + pad + size * 0.7
    maxw = w - pad * 2
    for line in terminal_rows(lines, size, maxw):
        if line is None:
            ly += lh * 0.45
            continue
        s.tspans(x + pad, ly, line, "m400", size)
        ly += lh
    cx = x + pad + text_width("$ ", "m500", size)
    s.rect(cx, ly - lh - size * 0.8, size * 0.55, size * 1.05, "on-screen", 0, extra='class="cur"')
    s.css.append("@keyframes blink{50%{opacity:0}}.cur{animation:blink 1.1s steps(1) infinite}"
                 "@media (prefers-reduced-motion:reduce){.cur{animation:none}}")


def whoami_lines(data, P, phone=False):
    who = ([[(P["handle"], "on-screen", "m500"), ("  ·  " + P["role"], "on-screen-muted", None)]] if not phone else
           [[(P["handle"], "on-screen", "m500")], [(P["role"], "on-screen-muted", None)]])
    L = [
        [("$ ", "accent", "m500"), ("whoami", "on-screen", "m500")],
        *who,
        [(P["whoami_line"], "on-screen-muted", None)],
        None,
        [("$ ", "accent", "m500"), ("cat now.txt", "on-screen", "m500")],
    ]
    L += [[("→ ", "accent", None), (n, "on-screen-muted", None)] for n in P["now"]]
    return L, P["now"]


def whoami_label(data, P):
    return f"whoami: {P['handle']}, {P['role']}. {P['whoami_line']} Now: " + ". ".join(P["now"]) + "."


def whoami(t, data, P):
    L, _ = whoami_lines(data, P)
    L += [[("$ ", "accent", "m500")]]
    h = terminal_height(L, 17, 28, 826)
    s = Svg(880, h + 44, t, whoami_label(data, P))
    s.board()
    _terminal(s, 24, 22, 826, h, f"{P['user']}@blueprint: ~", L, 17, 28)
    return s


# ---------------------------------------------------------------- section labels
def label(t, title, chip, fill, chip_fill):
    """A section heading: boxed lettering, like the title of a drawing view."""
    title = title.upper()
    s = Svg(880, 66, t, title.capitalize())
    w = text_width(title, "f700", 26) + 36
    s.rect(16, 14, w, 44, "line", 2)
    s.rect(12, 10, w, 44, fill, 2, "line", 2)
    s.text(30, 41, title, "f700", 26)
    if chip:
        s.chip(w + 36, 20, chip, chip_fill, "m500", 14, 30, 11, 1.5, 2)
    return s


# ---------------------------------------------------------------- project cards
def arrow(s, x, y, size=30):
    """The one emphasised square on a card: an up-right arrow, drawn like a leader line."""
    s.rect(x + 2, y + 2, size, size, "line", 2)
    s.rect(x, y, size, size, "pop", 2, "line", 2)
    c = s.col("on-pop")
    m = size * 0.3
    e = size - m
    s.add(f'<path d="M{x + m:.1f} {y + e:.1f} L{x + e:.1f} {y + m:.1f} M{x + m + 2:.1f} {y + m:.1f} H{x + e:.1f} V{y + e - 2:.1f}" '
          f'stroke="{c}" stroke-width="2.4" fill="none" stroke-linecap="square" stroke-linejoin="miter"/>')


def app_fact(a, data, P):
    """The mono fact line of a project card, in parts; a part with no real value is left out."""
    repo = data["repos"]["repos"].get(a.get("repo", ""), {})
    parts = []
    for key in a["fact"]:
        if key == "tag" and repo.get("tag"):
            parts.append(repo["tag"])
        elif key == "downloads" and repo.get("downloads"):
            parts.append(f"{fmt(repo['downloads'])} downloads")
        elif key == "stars" and repo.get("stars"):
            parts.append(f"{fmt(repo['stars'])} stars")
        elif key == "path" and a.get("repo"):
            parts.append(f"{P['user']}/{a['repo']}")
        elif key not in ("tag", "downloads", "stars", "path"):
            parts.append(key)
    return parts


def app_label(a, parts):
    return f"{a['name']}: {a['line']} {a['status'].capitalize()}, {', '.join(parts)}."


def balloon(s, cx, cy, r, n):
    """A numbered item balloon, the circle-and-number of a parts list."""
    s.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{s.col("pop")}" stroke="{s.col("line")}" stroke-width="2"/>')
    size = int(r * 0.95)
    s.text(cx, cy + size * 0.36, f"{n:02d}", "f700", size, "on-pop", "middle")


def app(t, a, data, P, index=1):
    parts = app_fact(a, data, P)
    s = Svg(440, 304, t, app_label(a, parts))
    s.board(stroke=False)
    x, y, w, h = 16, 16, 408, 274
    s.card(x, y, w, h, mix(s.col(a["tint"]), s.col("card"), 0.5))
    balloon(s, x + 20 + 34, y + 24 + 36, 34, index)
    nx = x + 108
    size = fit_size(a["name"], "f700", 26, w - 108 - 60, 16)
    s.text(nx, y + 62, a["name"], "f700", size)
    s.chip(nx, y + 76, a["status"], "card", "m500", 13, 24, 10, 1.5, 2, 0)
    arrow(s, x + w - 46, y + 14, 28)
    size = 16
    lines = wrap(a["line"], "f500", size, w - 40)
    if len(lines) > 2:
        raise ValueError(f"{a['name']}: description needs {len(lines)} lines, shorten it")
    ly = y + 134
    for line in lines:
        s.text(x + 20, ly, line, "f500", size)
        ly += 24
    cx = x + 20
    for lab, fill in a["chips"]:
        cx += s.chip(cx, y + 190, lab, fill, "m500", 13, 26, 9, 1.5, 2) + 8
    # a dimension line above the fact row, like the size callouts of a drawing
    ln = s.col("line")
    s.add(f'<path d="M{x + 20} {y + 228}H{x + w - 20}M{x + 20} {y + 224}V{y + 232}M{x + w - 20} {y + 224}V{y + 232}" '
          f'stroke="{ln}" stroke-width="1" opacity="0.6"/>')
    text = "  ·  ".join(parts)
    while len(parts) > 1 and text_width(text, "m400", 14) > w - 40:
        parts = parts[:-1]
        text = "  ·  ".join(parts)
    s.text(x + 20, y + 254, text, "m400", 14, "muted")
    return s
