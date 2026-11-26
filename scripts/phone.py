# Phone variants for every picture. The README gives each a <source media="(max-width: 600px)">; a phone
# shows the README column at about 330 px. The big boards (hero, GitHub board, whoami) are 440 wide with no
# text under 15 px. The project cards (shown at 49% of the column) and the section labels are redrawn with
# fewer, bigger words: the same viewBox as their desktop card, so the image widths and the per-card links
# stay as they are.
from board import FILLS, ICON_OF, ROT, counters, icon, board_label, sticker
from cards import (app_label, app_fact, balloon, fit_size, hero_label, name_line, sticker_link, terminal_height,
                   whoami_label, whoami_lines, _terminal)
from svgkit import Svg, mix, text_width, wrap


def hero_phone(t, data, P):
    tag_lines = wrap(P["tagline"]["value"], "f500", 17, 388)
    chip_y0 = 136 + 24 * len(tag_lines)
    places, cx, cy = [], 26, chip_y0
    for lab, fill in P["tags"]:
        w = text_width(lab, "f600", 14) + 26
        if cx + w > 414:
            cx, cy = 26, cy + 42
        places.append((cx, cy, lab, fill))
        cx += w + 12
    s = Svg(440, int(cy + 32 + 28), t, hero_label(P, data))
    s.board()
    s.mark(26, 30, 76, P["name"][:1])
    name_line(s, 120, 84, 34, P["name"])
    ly = 134
    for line in tag_lines:
        s.text(26, ly, line, "f500", 17, "muted")
        ly += 24
    for px, py, lab, fill in places:
        s.chip(px, py, lab, fill, "f600", 14, 32, 13, 1.5, 2, 3)
    return s


def whoami_phone(t, data, P):
    L, _ = whoami_lines(data, P, phone=True)
    L += [[("$ ", "accent", "m500")]]
    h = terminal_height(L, 15, 25, 408, 18)
    s = Svg(440, h + 36, t, whoami_label(data, P))
    s.board()
    _terminal(s, 14, 16, 408, h, f"{P['user']}@blueprint: ~", L, 15, 25, 18)
    return s


def github_board_phone(t, data):
    cs = counters(data)
    s = Svg(440, 534, t, board_label(data))
    s.board()
    s.text(26, 54, "ON GITHUB", "f700", 28)
    s.text(414, 52, "redrawn nightly", "m400", 14, "muted", "end")
    # the big one, full width
    sticker(s, 26, 78, 388, 100, FILLS[0], ROT[0])
    s.text(44, 130, cs[0][0], "f700", 46)
    nw = text_width(cs[0][0], "f700", 46)
    icon(s, ICON_OF[0], 26 + 388 - 14 - 32, 78 + 12, 32)
    for k, line in enumerate(wrap(cs[0][1], "m400", 15, 388 - 44 - nw - 16 - 36)[:3]):
        s.text(44 + nw + 14, 118 + k * 20, line, "m400", 15)
    s.add("</g>")
    y = 198
    for k in range(1, 7):
        col, row = (k - 1) % 2, (k - 1) // 2
        x, yy = 26 + col * 200, y + row * 106
        sticker(s, x, yy, 188, 92, FILLS[k], ROT[k])
        icon(s, ICON_OF[k], x + 188 - 12 - 24, yy + 8, 24)
        s.text(x + 14, yy + 42, cs[k][0], "f700", 32)
        for m, line in enumerate(wrap(cs[k][1], "m400", 15, 188 - 28)[:2]):
            s.text(x + 14, yy + 64 + m * 18, line, "m400", 15)
        s.add("</g>")
    return s


# ---------------------------------------------------------------- project cards and labels
def app_phone(t, a, data, P, index=1):
    """A project card for a phone: the balloon, the name (two lines allowed) and the language tag. Same 440
    viewBox as the desktop card; the description, chips and fact line are left to the alt text."""
    s = Svg(440, 236, t, app_label(a, app_fact(a, data, P)))
    s.board(stroke=False)
    x, y, w, h = 16, 16, 408, 204
    s.card(x, y, w, h, mix(s.col(a["tint"]), s.col("card"), 0.5))
    row_y, row_h, r = y + 22, 100, 36
    balloon(s, x + 22 + r, row_y + row_h / 2, r, index)
    nx, avail = x + 22 + 2 * r + 16, w - 22 - 2 * r - 16 - 14
    size = 36
    while size > 22 and max(text_width(l, "f700", size) for l in wrap(a["name"], "f700", size, avail)) > avail:
        size -= 1
    lines = wrap(a["name"], "f700", size, avail)
    lh = size + 4
    base = row_y + (row_h - len(lines) * lh) / 2 + size * 0.82
    for k, line in enumerate(lines):
        s.text(nx, base + k * lh, line, "f700", size)
    status = a.get("status_phone", a["status"])
    psize = fit_size(status, "m500", 28, w - 44 - 28, 20)
    s.chip(x + 22, row_y + row_h + 16, status, "card", "m500", psize, psize + 12, 14, 1.5, 2, 0)
    return s


def label_phone(t, title, fill):
    """A section label for a phone: the title at 34 px on its tag, no chip. 440 wide."""
    title = title.upper()
    s = Svg(440, 80, t, title.capitalize())
    w = text_width(title, "f700", 32) + 40
    s.rect(16, 16, w, 54, "line", 2)
    s.rect(12, 12, w, 54, fill, 2, "line", 2)
    s.text(32, 50, title, "f700", 32)
    return s
