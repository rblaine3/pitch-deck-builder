"""Small helpers for building bespoke, editable decks with python-pptx.

Coordinates are in px on a 1600x900 canvas (13.333in x 7.5in), so layouts can be
sketched in the same units as the HTML drafts. Font sizes are in pt.
Usage: from pptx_kit import Deck  (add this folder to sys.path)
"""
import hashlib, html, io, os, pathlib, re, shutil, subprocess, sys, tempfile, urllib.request
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import ready; ready.use()
from PIL import Image
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.oxml.ns import qn
from lxml import etree

PX = 7620  # EMU per px on a 1600px-wide 13.333in slide
HERE = pathlib.Path(__file__).resolve().parent
# Lucide icons (ISC, see icons/LICENSE): the few the template uses are bundled in assets/icons; any other icon is
# downloaded once from the lucide-static package on jsDelivr into the cache. PITCH_DECK_LUCIDE_DIR points at a local
# lucide-static/icons folder instead (e.g. one from npm) to work offline.
LUCIDE_VERSION = os.environ.get("PITCH_DECK_LUCIDE_VERSION", "1.23.0")
LUCIDE_URL = "https://cdn.jsdelivr.net/npm/lucide-static@{version}/icons/{name}.svg"
BUNDLED_ICONS = HERE / "icons"
CACHE = pathlib.Path(os.environ.get("PITCH_DECK_CACHE", pathlib.Path.home() / ".cache/pitch-deck"))


def _find_app(env, names, mac_paths, what, install):
    """Locate an executable: $env, then PATH, then the usual macOS app bundles. Raises a clear error if missing."""
    if os.environ.get(env):
        return os.environ[env]
    for n in names:
        found = shutil.which(n)
        if found:
            return found
    for m in mac_paths:
        for base in (pathlib.Path("/Applications"), pathlib.Path.home() / "Applications"):
            if (base / m).exists():
                return str(base / m)
    raise RuntimeError(f"{what} not found. Install it ({install}), put it on PATH, or set {env} to its executable.")


def soffice():
    return _find_app("PITCH_DECK_SOFFICE", ["soffice", "libreoffice"], ["LibreOffice.app/Contents/MacOS/soffice"],
                     "LibreOffice", "https://www.libreoffice.org/download/ or brew install --cask libreoffice")


def chrome():
    return _find_app("PITCH_DECK_CHROME",
                     ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge"],
                     ["Google Chrome.app/Contents/MacOS/Google Chrome", "Chromium.app/Contents/MacOS/Chromium",
                      "Microsoft Edge.app/Contents/MacOS/Microsoft Edge"],
                     "Chrome or Chromium (used to render icons)", "https://www.google.com/chrome/ or your package manager")


def lucide_svg(name):
    """Return the SVG text of a Lucide icon: env folder, bundled copy, cache, then download on demand."""
    local = os.environ.get("PITCH_DECK_LUCIDE_DIR")
    for folder in ([pathlib.Path(local)] if local else []) + [BUNDLED_ICONS, CACHE / "lucide" / LUCIDE_VERSION]:
        f = folder / f"{name}.svg"
        if f.exists():
            return f.read_text()
    dest = CACHE / "lucide" / LUCIDE_VERSION / f"{name}.svg"
    url = LUCIDE_URL.format(version=LUCIDE_VERSION, name=name)
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            svg = r.read().decode()
    except Exception as e:
        raise RuntimeError(f"Lucide icon '{name}' is not bundled or cached and could not be downloaded from {url} ({e}). "
                           "Check the name at https://lucide.dev/icons or set PITCH_DECK_LUCIDE_DIR.") from e
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(svg)
    return svg


def px(v):
    return Emu(int(round(v * PX)))


def rgb(h):
    return RGBColor.from_string(h.lstrip("#"))


def icon_png(name, color, size=256, stroke=1.5):
    """Render a Lucide icon to a transparent PNG (cached) via headless Chrome."""
    icons = CACHE / "icons"
    icons.mkdir(parents=True, exist_ok=True)
    key = hashlib.md5(f"{name}{color}{size}{stroke}".encode()).hexdigest()[:10]
    out = icons / f"{name}-{key}.png"
    if out.exists():
        return out
    svg = re.sub(r"<!--.*?-->", "", lucide_svg(name), flags=re.S)
    svg = svg.replace('stroke="currentColor"', f'stroke="#{color.lstrip("#")}"').replace(
        'stroke-width="2"', f'stroke-width="{stroke}"')
    svg = svg.replace('width="24"', 'width="100%"').replace('height="24"', 'height="100%"')
    page = "<html><body style='margin:0;background:transparent'><div style='width:%dpx;height:%dpx'>%s</div></body></html>" % (size, size, svg)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write(page)
    subprocess.run([chrome(), "--headless", "--disable-gpu", "--hide-scrollbars", f"--window-size={size},{size}",
                    "--default-background-color=00000000", f"--screenshot={out}", pathlib.Path(f.name).as_uri()],
                   capture_output=True, timeout=60)
    if not out.exists():
        raise RuntimeError(f"Chrome did not render icon '{name}' to {out}")
    return out


class Deck:
    def __init__(self, title_font, body_font):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = px(1600), px(900)
        # "Title Only" layout: every slide's title lives in a real title placeholder, so PowerPoint, PDF
        # export and AI agents reading the file all know which text is the slide's headline.
        self.blank = self.prs.slide_layouts[5]
        self.tf, self.bf = title_font, body_font
        self._callouts = {}

    def slide(self, bg=None):
        s = self.prs.slides.add_slide(self.blank)
        if bg:
            f = s.background.fill
            f.solid()
            f.fore_color.rgb = rgb(bg)
        return s

    def image(self, s, path, x, y, w=None, h=None, name=None, alt=None):
        """alt: what the image shows and why it is there. Agents reading the deck only see this text."""
        pic = s.shapes.add_picture(str(path), px(x), px(y), px(w) if w else None, px(h) if h else None)
        if name:
            pic.name = name
        # python-pptx writes the file name as alt text; agents would read "bot-2f49.png". Decorative images get none.
        pic._element.nvPicPr.cNvPr.set("descr", alt or "")
        return pic

    def notes(self, s, text):
        """Speaker notes: the slide's point in plain sentences, every number with its source. Agents read these."""
        s.notes_slide.notes_text_frame.text = text

    def rect(self, s, x, y, w, h, fill=None, line=None, lw=0.75, shape=MSO_SHAPE.RECTANGLE, name=None):
        r = s.shapes.add_shape(shape, px(x), px(y), px(w), px(h))
        if fill:
            r.fill.solid(); r.fill.fore_color.rgb = rgb(fill)
        else:
            r.fill.background()
        if line:
            r.line.color.rgb = rgb(line); r.line.width = Pt(lw)
        else:
            r.line.fill.background()
        r.shadow.inherit = False
        # Same as line(): LibreOffice draws the theme's effectRef shadow under shapes even with an empty effect list,
        # so circles and boxes get a soft drop shadow in the PDF. Fill and line are set explicitly, so drop the style.
        st = r._element.find(qn("p:style"))
        if st is not None:
            r._element.remove(st)
        if name:
            r.name = name
        return r

    def oval(self, s, x, y, d, **kw):
        return self.rect(s, x, y, d, d, shape=MSO_SHAPE.OVAL, **kw)

    def line(self, s, x1, y1, x2, y2, color, lw=0.75, head=None, tail=None, dash=None):
        c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, px(x1), px(y1), px(x2), px(y2))
        c.line.color.rgb = rgb(color); c.line.width = Pt(lw)
        # The default theme styles connectors with effectRef 1, a soft shadow that LibreOffice and PDF exports draw
        # even when the shape's own effect list is empty: hairlines come out smudged. Drop the theme style.
        st = c._element.find(qn("p:style"))
        if st is not None:
            c._element.remove(st)
        ln = c.line._get_or_add_ln()
        if dash:
            d = etree.SubElement(ln, qn("a:prstDash")); d.set("val", dash)
        for tag, kind in (("a:headEnd", head), ("a:tailEnd", tail)):
            if kind:
                e = etree.SubElement(ln, qn(tag)); e.set("type", kind); e.set("w", "med"); e.set("len", "med")
        return c

    def text(self, s, x, y, w, h, runs, size=14, color="1E2622", font=None, bold=False, italic=False,
             align="l", anchor="t", spacing=None, line=None, after=None, name=None, as_title=False, halo=False):
        """runs: str, or list of paragraphs; a paragraph is a str or a list of (text, {opts}) tuples.
        as_title=True puts the text in the slide's title placeholder (use it for every slide headline)."""
        if as_title:
            tb = s.shapes.title
            tb.left, tb.top, tb.width, tb.height = px(x), px(y), px(w), px(h)
            tb.text_frame.clear()
            tb.text_frame.auto_size = MSO_AUTO_SIZE.NONE
            # The layout puts the title placeholder first (bottom of the stack); move it above anything
            # already drawn, such as a full-bleed cover photo, so it is never hidden behind an image.
            el = tb._element; tree = el.getparent(); tree.remove(el); tree.append(el)
        else:
            tb = s.shapes.add_textbox(px(x), px(y), px(w), px(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
        paras = runs if isinstance(runs, list) else [runs]
        for i, para in enumerate(paras):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            for r0 in list(p.runs):
                r0._r.getparent().remove(r0._r)
            p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
            if line:
                p.line_spacing = line
            if after is not None:
                p.space_after = Pt(after)
            parts = para if isinstance(para, list) else [(para, {})]
            for t, o in parts:
                r = p.add_run(); r.text = t
                f = r.font
                f.size = Pt(o.get("size", size)); f.name = o.get("font", font or self.bf)
                f.bold = o.get("bold", bold); f.italic = o.get("italic", italic)
                f.color.rgb = rgb(o.get("color", color))
                if halo:  # soft dark glow behind light text on photos: readable without a box or pill
                    rPr = r._r.get_or_add_rPr()
                    eff = etree.Element(qn("a:effectLst"))  # schema order: after the fill, before latin/ea/cs
                    nxt = next((e for e in rPr if e.tag in {qn("a:highlight"), qn("a:latin"), qn("a:ea"), qn("a:cs"), qn("a:sym"), qn("a:hlinkClick")}), None)
                    (nxt.addprevious(eff) if nxt is not None else rPr.append(eff))
                    sh = etree.SubElement(eff, qn("a:outerShdw"))
                    sh.set("blurRad", "63500"); sh.set("dist", "0"); sh.set("algn", "ctr"); sh.set("rotWithShape", "0")
                    clr = etree.SubElement(sh, qn("a:srgbClr")); clr.set("val", "000000")
                    a_ = etree.SubElement(clr, qn("a:alpha")); a_.set("val", "65000")
                sp = o.get("spacing", spacing)
                if sp is not None:
                    # Over 1.5pt of tracking, PDF text extraction splits words ("A P A C  1 0 0"), so AI readers
                    # and search get garbage. Cap it.
                    sp = min(sp, 1.5)
                    r._r.get_or_add_rPr().set("spc", str(int(sp * 100)))
        if name:
            tb.name = name
        return tb

    def polyline(self, s, pts, color, lw=1.0, name=None):
        """Open freeform line through [(x, y), ...] px points (traces, step lines, sparklines)."""
        ff = s.shapes.build_freeform(px(pts[0][0]), px(pts[0][1]), scale=1.0)
        ff.add_line_segments([(px(x), px(y)) for x, y in pts[1:]], close=False)
        sh = ff.convert_to_shape()
        sh.fill.background(); sh.line.color.rgb = rgb(color); sh.line.width = Pt(lw)
        sh.shadow.inherit = False
        if name:
            sh.name = name
        return sh

    # ---------- native, editable charts in the deck's style ----------
    def chart(self, s, kind, x, y, w, h, categories, series, colors, ink="32373C", muted="9AA0A6", font=None,
              size=11.5, labels=False, number_format='General', name="Chart", grid="E6E7E8", x_title=None, y_title=None):
        """Native PowerPoint chart (editable in PowerPoint), styled quietly: no chart title or legend, faint
        horizontal gridlines only, muted axis labels, the brand colors. kind: 'line', 'bar' (vertical), 'barh'.
        series: [(name, [values])]. Put the takeaway on the slide as text next to the data, not in a legend.
        colors: one hex per series; give every series but the hero a muted color."""
        from pptx.chart.data import CategoryChartData
        from pptx.enum.chart import XL_CHART_TYPE, XL_TICK_LABEL_POSITION
        cd = CategoryChartData(); cd.categories = categories
        for nm, vals in series:
            cd.add_series(nm, vals)
        ct = {"line": XL_CHART_TYPE.LINE_MARKERS, "bar": XL_CHART_TYPE.COLUMN_CLUSTERED, "barh": XL_CHART_TYPE.BAR_CLUSTERED}[kind]
        gf = s.shapes.add_chart(ct, px(x), px(y), px(w), px(h), cd); gf.name = name
        ch = gf.chart
        ch.has_title = False; ch.has_legend = False
        f = ch.font; f.size = Pt(size); f.name = font or self.bf; f.color.rgb = rgb(muted)
        va, ca = ch.value_axis, ch.category_axis
        va.has_major_gridlines = True
        va.major_gridlines.format.line.color.rgb = rgb(grid); va.major_gridlines.format.line.width = Pt(0.5)
        va.format.line.fill.background(); ca.format.line.color.rgb = rgb(muted); ca.format.line.width = Pt(0.75)
        va.tick_labels.number_format = number_format; va.tick_labels.number_format_is_linked = False
        for ax, t in ((ca, x_title), (va, y_title)):
            if t:
                ax.has_title = True; tf = ax.axis_title.text_frame; tf.text = t; r = tf.paragraphs[0].runs[0]
                r.font.size = Pt(size); r.font.bold = False; r.font.name = font or self.bf; r.font.color.rgb = rgb(muted)
        for i, pl in enumerate(ch.plots):
            for j, ser in enumerate(pl.series):
                c = rgb(colors[j % len(colors)])
                if kind == "line":
                    ser.format.line.color.rgb = c; ser.format.line.width = Pt(2.25 if j == 0 else 1.5)
                    ser.smooth = False
                    ser.marker.format.fill.solid(); ser.marker.format.fill.fore_color.rgb = c
                    ser.marker.format.line.color.rgb = c; ser.marker.size = 5
                else:
                    ser.format.fill.solid(); ser.format.fill.fore_color.rgb = c
            if kind != "line":
                pl.gap_width = 60
            if labels:
                pl.has_data_labels = True
                dl = pl.data_labels; dl.font.size = Pt(size); dl.font.color.rgb = rgb(ink)
                dl.number_format = number_format; dl.number_format_is_linked = False
        return gf


    def callout(self, s, px_, py, label, dx, dy, color="FFFFFF", size=11.5, font=None):
        """A ring on the real thing, one short leader, then a rule exactly as wide as its label, label on it.
        dx > 0 runs the label right, dx < 0 left. Raises if it collides with another callout on the slide."""
        tw = int(len(label) * 15 * size / 11.5 + 30)  # caps with 1.5pt tracking run ~14px a character at 11.5pt
        ex, ey = px_ + dx, py + dy
        x0 = ex if dx > 0 else ex - tw
        boxes = self._callouts.setdefault(id(s), [])
        mine = [(x0, ey - 32, x0 + tw, ey + 4), (px_ - 9, py - 9, px_ + 9, py + 9)]
        for bx in boxes:
            for m in mine:
                if m[0] < bx[2] and bx[0] < m[2] and m[1] < bx[3] and bx[1] < m[3]:
                    raise ValueError(f"Callout '{label}' overlaps another callout on this slide; move it")
        boxes.extend(mine)
        self.oval(s, px_ - 7, py - 7, 14, line=color, lw=1.25, name="Callout ring")
        self.oval(s, px_ - 2.5, py - 2.5, 5, fill=color, name="Callout dot")
        self.line(s, px_ + (5 if dx > 0 else -5), py + (5 if dy > 0 else -5), ex, ey, color, lw=1)
        self.line(s, ex, ey, ex + (tw if dx > 0 else -tw), ey, color, lw=1)
        self.text(s, x0, ey - 28, tw, 24, label.upper(), size=size, color=color, spacing=2, bold=True,
                  align="l" if dx > 0 else "r", name=f"Callout: {label}", font=font, halo=True)

    def inset_frame(self, s, x, y, w, h, color="FFFFFF", inset=16):
        """Hairline rectangle just inside a photo's edge: marks the photo as a deliberate plate."""
        return self.rect(s, x + inset, y + inset, w - 2 * inset, h - 2 * inset, line=color, lw=0.75, name="Inset frame")

    def corners(self, s, x, y, w, h, which=("tl", "br"), color="32373C", off=12, arm=46):
        """Corner brackets outside a picture; rotate which corners from slide to slide."""
        x0, y0, x1, y1 = x - off, y - off, x + w + off, y + h + off
        for c in which:
            cx, cy = {"tl": (x0, y0), "tr": (x1, y0), "bl": (x0, y1), "br": (x1, y1)}[c]
            self.line(s, cx, cy, cx + (arm if c in ("tl", "bl") else -arm), cy, color, lw=1)
            self.line(s, cx, cy, cx, cy + (arm if c in ("tl", "tr") else -arm), color, lw=1)

    def dimension(self, s, xs, y, labels, color="32373C", label_color=None, size=13.5):
        """Dimension line measuring a real span: slash ticks at each x, a label centered over each interval."""
        self.line(s, xs[0], y, xs[-1], y, color, lw=0.75)
        for x in xs:
            self.line(s, x - 8, y + 8, x + 8, y - 8, color, lw=1)
        for (a, b), t in zip(zip(xs, xs[1:]), labels):
            self.text(s, a, y - 38, b - a, 26, t, size=size, color=label_color or color, align="c")

    def kicker(self, s, x, y, text, color, w=None, font=None, caps=False, size=13.5):
        """Section label above a title, in the brand accent. Sentence case by default; caps=True only when the
        founder's own brand sets labels in caps (tracking stays capped at 1.5pt for PDF readability).
        size defaults to the body size of craft.md's 1.333 scale (10.5, 13.5, 18, 24, 32, ...)."""
        self.text(s, x, y, w or min(880, 1520 - x), 30, text.upper() if caps else text, size=size,
                  color=color, bold=True, font=font, spacing=1.5 if caps else None)

    def page_number(self, s, n, color, font=None, size=10.5, halo=False):
        """Plain page number, lower right, at the scale's caption size. Never 'n of N', never on the cover.
        halo=True when it sits on a photo."""
        self.text(s, 1420, 846, 100, 26, str(n), size=size, color=color, align="r", name="Page number", font=font, halo=halo)

    def meta(self, title, subject, author="", keywords=""):
        """Document properties: they become the PDF's title and keywords, the first thing an indexing agent reads."""
        cp = self.prs.core_properties
        cp.title, cp.subject, cp.author, cp.keywords = title, subject, author, keywords

    def save(self, path):
        for s in self.prs.slides:  # page numbers last in reading order, so extracted text isn't "Traction 4 Demand..."
            tree = s.shapes._spTree
            for sh in [sh for sh in s.shapes if sh.name == "Page number"]:
                tree.remove(sh._element); tree.append(sh._element)
        for s in self.prs.slides:  # drop title placeholders a slide never filled
            t = s.shapes.title
            if t is not None and not t.text_frame.text.strip():
                t._element.getparent().remove(t._element)
        self.prs.save(path)


def _flat(blob):
    """True when a picture holds nothing but one opaque color (a cut-out whose transparency was lost)."""
    try:
        im = Image.open(io.BytesIO(blob)).convert("RGBA").resize((200, 200))
    except Exception:
        return False
    return all(hi - lo <= 6 for lo, hi in im.getextrema())


def empty_space(pdf, limit=0.28):
    """Flag slides whose largest blank rectangle (below the title zone) is over `limit` of the slide."""
    import fitz
    out = []
    for n, pg in enumerate(fitz.open(pdf), 1):
        pm = pg.get_pixmap(matrix=fitz.Matrix(320 / pg.rect.width, 320 / pg.rect.width), colorspace=fitz.csGRAY)
        im = Image.frombytes("L", (pm.width, pm.height), pm.samples)
        C, R = 32, 18; cw, ch = pm.width / C, pm.height / R
        blank = []
        for r in range(R):
            row = []
            for c in range(C):
                lo, hi = im.crop((int(c * cw), int(r * ch), int((c + 1) * cw), int((r + 1) * ch))).getextrema()
                row.append(hi - lo < 10)
            blank.append(row)
        best, h = (0,), [0] * C
        for r in range(3, R):                     # rows 0-2 are the title zone
            for c in range(C):
                h[c] = h[c] + 1 if blank[r][c] else 0
            for a in range(C):
                m = h[a]
                for b in range(a, C):
                    m = min(m, h[b])
                    if not m: break
                    best = max(best, (m * (b - a + 1), a, r - m + 1, b - a + 1, m))
        if best[0] / (C * R) > limit:
            _, x, y, w, hh = best
            out.append(f"{n}\tEMPTY\t{best[0] / (C * R):.0%} of the slide is one blank area ({w * 50}x{hh * 50} at {x * 50},{y * 50}); "
                       "give the main visual more room or rebalance the layout, don't add filler")
    return out


def check(path):
    """Flag pictures that came out blank, shapes past the slide edge (except ones named "Bleed ...", which run off on purpose) and text under 10.5pt."""
    prs = Presentation(path)
    W, H = prs.slide_width, prs.slide_height
    out = []
    for i, s in enumerate(prs.slides, 1):
        for sh in s.shapes:
            if sh.left is None:
                continue
            if not sh.name.startswith("Bleed") and (sh.left < -PX or sh.top < -PX or sh.left + sh.width > W + PX or sh.top + sh.height > H + PX):
                out.append(f"{i}\tOFF\t{sh.name}")
            if sh.shape_type == 13 and _flat(sh.image.blob):
                out.append(f"{i}\tBLANK\t{sh.name}: the picture is one solid color, so it shows as an empty box")
            if sh.has_text_frame:
                for p in sh.text_frame.paragraphs:
                    for r in p.runs:
                        if r.text.strip() and r.font.size and r.font.size.pt < 10.5:
                            out.append(f"{i}\tSMALL\t{r.font.size.pt}pt '{r.text[:30]}'")
    return out


def narrow_text(pdf, skip=()):
    """Text that wraps partway across while the rest of its row is empty. skip: slides where a narrow column was chosen on purpose."""
    import fitz
    out = []
    with fitz.open(pdf) as d:
        for n, pg in enumerate(d, 1):
            if n in (1, len(d)) or n in skip: continue        # the cover and the contact slide set their own layout
            W, H = pg.rect.width, pg.rect.height; m = .05 * W
            lines = [(fitz.Rect(l["bbox"]), max(s["size"] for s in l["spans"]), "".join(s["text"] for s in l["spans"]).strip())
                     for b in pg.get_text("dict")["blocks"] if b["type"] == 0 for l in b["lines"]]
            lines = sorted((l for l in lines if l[2]), key=lambda l: (l[0].y0, l[0].x0)); groups = []
            for r, z, t in lines:                             # stack lines that share a left edge, a size and normal line spacing
                g = next((g for g in groups if abs(g[0].x0 - r.x0) < 3 and abs(g[1] - z) < 1 and -z < r.y0 - g[0].y1 < z * .7), None)
                if g: g[0] |= r; g[2].append(t)
                else: groups.append([fitz.Rect(r), z, [t]])
            solid = [fitz.Rect(i["bbox"]) for i in pg.get_image_info()] + [fitz.Rect(x["rect"]) for x in pg.get_drawings()]
            solid = [r for r in solid if r.width * r.height < .8 * W * H and r.height > 2]
            for r, z, t in groups:
                if len(t) < 2 or max(map(len, t)) < 18 or r.y0 > .9 * H: continue
                row = [o for o in solid + [l[0] for l in lines] if o.x1 > r.x1 + 4 and o.y0 < r.y1 and o.y1 > r.y0 and not (o.x0 <= r.x0 + 2 and o.x1 < W - m)]
                edge = min([max(o.x0, r.x1) for o in row] + [W - m])
                if edge - r.x1 > .3 * W: out.append(f"{n}\tNARROW\t\"{t[0][:44]}\" wraps at {r.x1 / W:.0%} of the slide with nothing beside it; run it across, or put something there")
    return out


def _all_shapes(shapes):
    for sh in shapes:
        yield sh
        if sh.shape_type == 6: yield from _all_shapes(sh.shapes)


def template_check(path, pdf, appendix=0):
    """What should hold across the whole deck. Name the logo picture "Logo". appendix: how many slides at the end to leave out."""
    import fitz
    prs = Presentation(path); slides = list(prs.slides); n = len(slides) - appendix; out, spots, words = [], {}, ""; pdf_doc = fitz.open(pdf)
    for i, s in enumerate(slides[:n], 1):
        logo = [sh for sh in s.shapes if "logo" in sh.name.lower()]
        if not logo: out.append(f"{i}\tLOGO\tno logo on this slide (name the picture \"Logo\")")
        if logo and 1 < i < n:                                 # the logo has its own space: nothing runs into it or under it
            z = prs.slide_width / pdf_doc[i - 1].rect.width; g = .012 * prs.slide_width
            box = fitz.Rect((logo[-1].left - g) / z, logo[-1].top / z, (logo[-1].left + logo[-1].width + g) / z, (logo[-1].top + logo[-1].height) / z)
            hit = [w[4] for w in pdf_doc[i - 1].get_text("words") if fitz.Rect(w[:4]).intersects(box)]
            if hit: out.append(f"{i}\tLOGO\t'{' '.join(hit)[:40]}' runs into the logo; end the title before it or wrap it")
            for sh in s.shapes:
                if sh.shape_type != 13 or sh.shape_id == logo[-1].shape_id or sh.width * sh.height > .9 * prs.slide_width * prs.slide_height: continue
                both = fitz.Rect(sh.left / z, sh.top / z, (sh.left + sh.width) / z, (sh.top + sh.height) / z) & box
                if not both.is_empty and both.get_area() > .05 * box.get_area(): out.append(f"{i}\tLOGO\tthe logo sits across the edge of '{sh.name}'; start that picture below it"); break
        if logo and 1 < i < n: spots.setdefault(tuple(round(v / 12700) for v in (logo[-1].left, logo[-1].top, logo[-1].width)), []).append(i)
        text = " ".join(sh.text_frame.text for sh in s.shapes if sh.has_text_frame)
        if re.search(r"\b(TAM|SAM|SOM)\b", text) or re.search(r"\bmarket\b", text[:40], re.I): words += " " + text
        title = s.shapes.title; big = lambda t: max([r.font.size.pt for q in t.text_frame.paragraphs for r in q.runs if r.font.size] or [0])
        if title is not None and 1 < i < n and big(title):
            for sh in s.shapes:                                # a second sentence as big as the title: nobody knows which to read
                t = sh.text_frame.text.strip() if sh.has_text_frame and sh.shape_id != title.shape_id else ""
                if max([len(q.text.split()) for q in sh.text_frame.paragraphs] if t else [0]) >= 6 and .78 <= big(sh) / big(title) <= 1.3: out.append(f"{i}\tHEADLINES\t'{t[:44]}' is nearly as big as the title; make it body size, or fold it into the title")
        if len(re.findall(r"\b(?:TAM|SAM|SOM)\b", text)) > 1:
            for sh in s.shapes:
                if sh.shape_type == 13 and "logo" not in sh.name.lower() and "icon" not in sh.name.lower() and .9 < sh.width / max(1, sh.height) < 1.12 and sh.width < .6 * prs.slide_width:
                    out.append(f"{i}\tMARKET\ta picture fills one of the market circles; make all three plain solid colors")
        for sh in s.shapes:
            if not sh.has_chart: continue
            for ax, nm in (("category_axis", "bottom"), ("value_axis", "side")):
                a = getattr(sh.chart, ax)
                if not a.visible: continue                     # hidden axes are fine when every bar carries its own number
                if not a.has_title: out.append(f"{i}\tCHART\tthe {nm} axis has no name; say what it measures and the unit (x_title, y_title)")
    if len(spots) > 1:
        home = max(spots.values(), key=len)
        out += [f"{k}\tLOGO\tnot in the same place or size as on the other slides" for v in spots.values() if v is not home for k in v]
    lost = [w for w in ("TAM", "SAM", "SOM") if not re.search(rf"\b{w}\b", words)]
    if lost: out.append(f"0\tMARKET\t{', '.join(lost)} not named anywhere; label all three on the market slide")
    if n > 7 and not any(sh.name.lower().startswith("icon") for s in slides[:n] for sh in _all_shapes(s.shapes)):
        out.append("0\tICONS\tno icon anywhere. Find the two to four slides with parallel things, steps or numbers nobody can picture (design-bar.md, section 4), and name each picture \"Icon\"")
    plain = []
    with fitz.open(pdf) as d:
        for i, pg in enumerate(list(d)[:n], 1):                # plain: nearly all of it is one near-white or near-black
            px = pg.get_pixmap(matrix=fitz.Matrix(160 / pg.rect.width, 160 / pg.rect.width))
            im = Image.frombytes("RGB", (px.width, px.height), px.samples); k, c = max(im.getcolors(1 << 20))
            if k > .62 * px.width * px.height and (min(c) > 235 or max(c) < 30) and max(c) - min(c) < 14: plain.append(i)
    if len(plain) > n / 3: out.append(f"0\tPLAIN\t{len(plain)} of {n} slides have a plain white or black ground ({', '.join(map(str, plain))}); give some the brand (styles.md, Through the deck)")
    out += [f"{a}\tPLAIN\tthird plain slide in a row" for a in plain if a - 1 in plain and a - 2 in plain]
    return out + same_background(path) + small_pictures(path) + flat_deck(pdf, appendix)


def small_pictures(path):
    """Slides that show the real thing only as a row of stamps. If the pictures are worth showing, one of them leads."""
    prs = Presentation(path); area = prs.slide_width * prs.slide_height; out = []
    for i, s in enumerate(prs.slides, 1):
        pics = [sh.width * sh.height / area for sh in _all_shapes(s.shapes) if sh.shape_type == 13 and not re.search(r"logo|icon|portrait|headshot", sh.name, re.I)]
        words = " ".join(sh.text_frame.text for sh in s.shapes if sh.has_text_frame)
        if len(pics) > 2 and max(pics) < .05 and not re.search(r"\b(team|founders?|advisors?|CEO|CTO)\b", words, re.I):
            out.append(f"{i}\tSTAMPS\t{len(pics)} pictures and none is bigger than a stamp; let one fill the slide, or half of it, and put the words on it (design-bar.md, \"See the scene first\")")
    return out


def look_over(pdf, appendix=None):
    """For each slide: its background color (None when a picture or many colors fill it), and whether something on it is huge."""
    import fitz
    rows = []
    with fitz.open(pdf) as d:
        if appendix is None:                               # everything after a slide that says Appendix
            appendix = next((len(d) - i for i, p in enumerate(d) if re.search(r"(?im)^\s*appendix\b", p.get_text()[:200])), 0)
        for p in list(d)[:len(d) - appendix]:
            W, H = p.rect.width, p.rect.height; px = p.get_pixmap(matrix=fitz.Matrix(160 / W, 160 / W))
            im = Image.frombytes("RGB", (px.width, px.height), px.samples).quantize(24).convert("RGB"); seen = im.getcolors(1 << 20); area = px.width * px.height
            top = max(seen)[1]; share = sum(k for k, c in seen if max(abs(a - b) for a, b in zip(c, top)) < 14) / area
            pic = max([(min(x[2], W) - max(x[0], 0)) * (min(x[3], H) - max(x[1], 0)) / (W * H) for x in (i["bbox"] for i in p.get_image_info()) if min(x[2], W) > max(x[0], 0) and min(x[3], H) > max(x[1], 0)] or [0])
            big = any((s["bbox"][2] - s["bbox"][0]) > .5 * W and s["size"] > .24 * H for b in p.get_text("dict")["blocks"] for l in b.get("lines", []) for s in l["spans"] if s["text"].strip())
            rows.append((top if share > .3 else None, pic >= .85 and share < .25 or big))
    return rows


def flat_deck(pdf, appendix=None):
    """Why a deck of good slides can still feel flat: one ground over and over, and no slide where something is huge."""
    rows = look_over(pdf, appendix)
    n, out, run = len(rows), [], 1
    if n < 6: return out
    same = lambda a, b: a is not None and b is not None and max(abs(x - y) for x, y in zip(a, b)) < 26
    for i in range(1, n):
        run = run + 1 if same(rows[i][0], rows[i - 1][0]) else 1
        if run == 3: out.append(f"{i + 1}\tFLAT\tthird slide in a row on the same background; give it their light, their full color or a picture that fills the slide")
    most = max((sum(same(g, r[0]) for r in rows) for g, _ in rows), default=0)
    if most > n / 2: out.append(f"0\tFLAT\t{most} of {n} slides have the same background; no more than half should")
    need, got = max(1, round((n - 2) / 4)), [i + 1 for i, r in enumerate(rows) if r[1] and 0 < i < n - 1]
    if len(got) < need: out.append(f"0\tFLAT\t{len(got) or 'no'} big moment{'s' if len(got) != 1 else ''} between the cover and the ending, and this deck needs {need}: a picture that fills the whole slide, or one number or word more than half the slide wide")
    return out


def missing_fonts(pptx_path, pdf):
    """Typefaces the deck asks for that the render didn't use. LibreOffice swaps a missing font without a word."""
    import fitz, zipfile
    flat = lambda t: re.sub(r"[^a-z0-9]", "", t.lower())
    with zipfile.ZipFile(pptx_path) as z:
        asked = {html.unescape(f) for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)
                 for f in re.findall(r'<a:latin typeface="([^"+]+)', z.read(n).decode("utf8", "ignore"))}
    with fitz.open(pdf) as d:
        used = {flat(f[3].split("+")[-1]) for pg in d for f in pg.get_fonts()}
    return sorted(a for a in asked if not any(flat(a) in u for u in used))


def render(pptx_path, out_dir, dpi=60):
    """PPTX -> PDF via LibreOffice -> one PNG per slide. Returns PNG paths."""
    import fitz
    out_dir = pathlib.Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    pdf = out_dir / (pathlib.Path(pptx_path).stem + ".pdf")
    pdf.unlink(missing_ok=True)  # never read a stale render
    # Own LibreOffice profile per call: a second soffice running elsewhere otherwise makes this one silently do nothing.
    profile = pathlib.Path(tempfile.mkdtemp(prefix="lo-profile-"))
    subprocess.run([soffice(), f"-env:UserInstallation={profile.as_uri()}",
                    "--headless", "--convert-to",
                    # Tagged PDF carries image alt text and reading order; bookmarks come from slide titles.
                    'pdf:impress_pdf_Export:{"UseTaggedPDF":{"type":"boolean","value":"true"},"ExportBookmarks":{"type":"boolean","value":"true"}}',
                    "--outdir", str(out_dir), str(pptx_path)], capture_output=True, timeout=240)
    if not pdf.exists():
        raise RuntimeError(f"LibreOffice did not produce {pdf}")
    for f in missing_fonts(pptx_path, pdf):
        print(f"FONT MISSING: {f} isn't installed here, so these pictures show a stand-in. Install it and render again, or pick another.")
    pngs = []
    for i, p in enumerate(fitz.open(pdf), 1):
        f = out_dir / f"slide-{i:02d}.png"; p.get_pixmap(dpi=dpi).save(f); pngs.append(f)
    return pngs


def agent_view(path):
    """What an AI agent reading the file gets, slide by slide: title, body text, image alt text, notes.
    Read it end to end: the deck's story must come through from this alone."""
    prs = Presentation(path); out = []
    for i, s in enumerate(prs.slides, 1):
        t = s.shapes.title.text_frame.text if s.shapes.title is not None else "(no title)"
        body, alts = [], []
        for sh in s.shapes:
            if sh == s.shapes.title:
                continue
            if sh.has_text_frame and sh.text_frame.text.strip():
                body.append(sh.text_frame.text.replace("\n", " / "))
            d = sh._element.xpath("./*[1]/p:cNvPr/@descr")
            if d and d[0].strip():
                alts.append(d[0])
        notes = s.notes_slide.notes_text_frame.text if s.has_notes_slide else ""
        out.append(f"--- Slide {i}: {t}\n  text: {' | '.join(body)}\n  images: {' | '.join(alts) or '-'}\n  notes: {notes or '-'}")
    return "\n".join(out)


def logo(src, out, ground, color=None, outline=0, h=400):
    """Someone's logo cut out for the slide it sits on, as a see-through PNG `h` px tall: no white box, tile or plate behind it, ever.
    ground: the hex color right behind it. On a dark ground the logo comes out white, on a light one near-black, so a row of them
    matches. color=None decides by itself: a logo made of three or more colors (or a photo-like badge) keeps them, since one ink
    would melt it into a blob; True and False force it. Parts too close to the ground to see are switched to the ink.
    outline: px of white (or near-black) edge around the shape, at `h` px tall, like a sticker, for a colored logo that still sinks in."""
    import numpy as np
    from PIL import ImageFilter
    lum = lambda c: (lambda v: .2126 * v[..., 0] + .7152 * v[..., 1] + .0722 * v[..., 2])(np.where(c / 255 <= .04045, c / 255 / 12.92, ((c / 255 + .055) / 1.055) ** 2.4))
    contrast = lambda a, b: (np.maximum(a, b) + .05) / (np.minimum(a, b) + .05)
    g = ground.lstrip("#"); g = np.array([int(g[i:i + 2], 16) for i in (0, 2, 4)], float); dark = float(lum(g)) < .25; ink = np.array([255, 255, 255] if dark else [17, 20, 24], float)
    im = Image.open(src).convert("RGBA"); k = 2 * h / im.height
    if k != 1: im = im.resize((max(1, round(im.width * k)), 2 * h), Image.LANCZOS)
    a = np.asarray(im).astype(float); rgb, al = a[..., :3], a[..., 3] / 255
    H, W = al.shape; edge = np.zeros((H, W), bool); m = max(2, H // 60); edge[:m] = edge[-m:] = True; edge[:, :m] = edge[:, -m:] = True
    bg = None
    if (al[edge] > .9).mean() > .6: bg = np.median(rgb[edge & (al > .9)], 0)                   # a flat picture: what's around the logo is its background
    elif al.max() > 0:
        ys, xs = np.where(al > .5); box = al[ys.min():ys.max() + 1, xs.min():xs.max() + 1] > .5
        if box.mean() > .75:                                                                     # a tile with something drawn on it: the tile's own color goes, if a mark is left
            q = (rgb[al > .9] // 24).astype(int); vals, n = np.unique(q, axis=0, return_counts=True); top = vals[n.argmax()] * 24 + 12.
            if .4 < n.max() / n.sum() < .95: bg = np.median(rgb[(al > .9) & (np.abs(rgb - top).max(-1) < 26)], 0)
    if bg is not None:
        d = np.sqrt(((rgb - bg) ** 2).sum(-1)); t = np.clip((d - 14) / 70, 0, 1); al = al * t
        rgb = np.clip(np.where(t[..., None] > .02, (rgb - bg * (1 - t[..., None])) / np.maximum(t[..., None], .02), rgb), 0, 255)      # take the old background out of the soft edges
    on = al > .5
    if not on.any(): raise ValueError("logo: nothing left after cutting it out. Use a cleaner file of it: %s" % src)
    if color is None:
        mx, mn = rgb.max(-1), rgb.min(-1); sat = on & (mx - mn > 50); r, gg, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]; c = np.maximum(mx - mn, 1)
        hue = np.where(mx == r, ((gg - b) / c) % 6, np.where(mx == gg, (b - r) / c + 2, (r - gg) / c + 4)); share = np.histogram(hue[sat], 12, (0, 6))[0] / max(1, on.sum())
        color = int((share > .08).sum()) >= 3
    rgb = np.where((contrast(lum(rgb), float(lum(g))) < 1.5)[..., None], ink, rgb) if color else np.broadcast_to(ink, rgb.shape)
    res = Image.fromarray(np.dstack([rgb, al * 255]).clip(0, 255).astype("uint8"))
    if outline:
        p = 2 * outline + 4; big = Image.new("RGBA", (res.width + 2 * p, res.height + 2 * p)); big.paste(res, (p, p)); halo = big.getchannel("A").filter(ImageFilter.GaussianBlur(outline)).point(lambda v: min(255, int(v * 6)))
        under = Image.new("RGBA", big.size, tuple(int(v) for v in ink) + (0,)); under.putalpha(halo); res = Image.alpha_composite(under, big)
    res = res.crop(res.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox())
    res = res.resize((max(1, round(res.width * h / res.height)), h), Image.LANCZOS); pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True); res.save(out); return str(out)


def photo(src, w, h, out, box=None, anchor=(0.5, 0.5), floor=0, tint=None, tint_amount=0.45, floor_color=(20, 22, 24), floor_start=0.62):
    """Crop a real photo to a w x h px slot (2x resolution) and save it.
    box: crop to a region first (keep the whole meaningful thing; never crop away meaning).
    floor: 0-255 strength of a soft bottom fade so white text reads on any photo; floor_color fades toward the
    brand's dark color (not black), floor_start is where the fade begins (0.62 for labels, ~0.45 for a text block).
    tint: (r, g, b) to tone a clashing image toward the deck palette."""
    from PIL import Image, ImageDraw
    im = Image.open(src).convert("RGB")
    if box:
        im = im.crop(box)
    r = w / h
    up = max(w / im.width, h / im.height)
    if up > 1.4:
        print(f"photo: {pathlib.Path(src).name} is enlarged {up:.1f}x for a {w}x{h} slot and will look soft; use a smaller slot or a bigger original")
    if im.width / im.height > r:
        nw = int(im.height * r); x0 = int((im.width - nw) * anchor[0]); im = im.crop((x0, 0, x0 + nw, im.height))
    else:
        nh = int(im.width / r); y0 = int((im.height - nh) * anchor[1]); im = im.crop((0, y0, im.width, y0 + nh))
    im = im.resize((int(w * 2), int(h * 2)), Image.LANCZOS)
    if tint:
        im = Image.blend(im, Image.new("RGB", im.size, tint), tint_amount)
    if floor:
        m = Image.new("L", im.size, 0); d = ImageDraw.Draw(m)
        for yy in range(im.height):
            d.line([(0, yy), (im.width, yy)], fill=min(255, max(0, int((yy - im.height * floor_start) / (im.height * (1 - floor_start)) * floor))))
        im = Image.composite(Image.new("RGB", im.size, floor_color), im, m)
    pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True)
    im.save(out, quality=88)
    return out


def _sig(im):
    return list(im.convert("RGB").resize((8, 8)).tobytes())


def distinct(files, apart=14):
    """The pictures that really look different. Two hundred frames of one video are about five pictures; this returns the five."""
    from PIL import Image
    keep = []
    for f in files:
        try: v = _sig(Image.open(f))
        except Exception: continue                             # not a picture
        if max(v) - min(v) < 24: continue                      # blank
        if all(sum(abs(a - b) for a, b in zip(v, o)) / 192 > apart for _, o in keep): keep.append((f, v))
    return [f for f, _ in keep]


def mosaic(files, w, h, out=None, tile=(72, 48), colors=None, keep=0.35, need=60, seed=1):
    """A wall of small pictures, w x h px on the slide (saved at 2x). Uses each picture once before any comes back, and
    never puts the same one near itself. Fewer than `need` different pictures is an error: it would read as a handful repeated.
    colors: (dark, light) hex, the brand's two colors; keep: how much of each picture's own color stays. Returns the image."""
    import random
    from PIL import Image, ImageOps
    files = distinct(files)
    if len(files) < need:
        raise ValueError(f"mosaic: only {len(files)} of these pictures are really different, and a wall needs {need}. Find more (styles.md, Through the deck) or use another idea")
    rnd = random.Random(seed); tw, th = tile[0] * 2, tile[1] * 2; W, H = int(w * 2), int(h * 2); cut = {}
    for f in files:
        t = ImageOps.fit(Image.open(f).convert("RGB"), (tw - 4, th - 4), Image.LANCZOS, centering=(.5, .4))
        if colors:
            lo, hi = ("#" + c.lstrip("#") for c in colors)
            t = Image.blend(ImageOps.colorize(ImageOps.autocontrast(ImageOps.grayscale(t), cutoff=1), lo, hi), t, keep)
        cut[f] = t
    im = Image.new("RGB", (W, H), "#" + colors[0].lstrip("#") if colors else "#000000"); bag, grid = [], {}
    for r in range(-(-H // th)):
        for c in range(-(-W // tw)):
            if len(bag) < 12: more = files[:]; rnd.shuffle(more); bag = more + bag
            near = {grid.get((r - a, c + b)) for a in range(4) for b in range(-5, 6)}
            i = next((i for i in range(len(bag) - 1, -1, -1) if bag[i] not in near), len(bag) - 1)
            grid[r, c] = f = bag.pop(i); im.paste(cut[f], (c * tw, r * th))
    if out: im.save(out, quality=88)
    return im


def same_background(path, most=3):
    """Pictures used behind more than `most` slides. One picture behind everything gets old by the fourth slide."""
    import io
    from PIL import Image
    prs = Presentation(path); area = prs.slide_width * prs.slide_height; seen = []
    for i, s in enumerate(prs.slides, 1):
        for sh in s.shapes:
            if not hasattr(sh, "image") or sh.width * sh.height < .5 * area: continue
            try: v = _sig(Image.open(io.BytesIO(sh.image.blob)))
            except Exception: continue
            for o, at in seen:
                if sum(abs(a - b) for a, b in zip(v, o)) / 192 < 14: at.add(i); break
            else: seen.append((v, {i}))
    return [f"0\tSAME\tone background picture sits behind {len(at)} slides ({', '.join(map(str, sorted(at)))}); keep it for {most} at most and leave the rest calm (styles.md, Through the deck)" for _, at in seen if len(at) > most]


def memo(path, out, company):
    """Plain-text companion for AI readers: every slide's title and speaker notes, in order. Send it with the deck
    (or paste it into a data room) so an agent gets the full story with sources, not just what it can OCR."""
    prs = Presentation(path); lines = [f"# {company}: investor deck, text version", ""]
    for i, s in enumerate(prs.slides, 1):
        t = s.shapes.title.text_frame.text.replace("\n", " ") if s.shapes.title is not None else ""
        n = s.notes_slide.notes_text_frame.text if s.has_notes_slide else ""
        lines += [f"## {i}. {t}", "", n, ""]
    pathlib.Path(out).write_text("\n".join(lines))
    return out


def contact_sheet(pngs, out, cols=2, gap=10):
    """All rendered slides on one image, for review and the reply."""
    from PIL import Image
    ims = [Image.open(p) for p in pngs]; w, h = ims[0].size; rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (w * cols + gap * (cols - 1), (h + gap) * rows - gap), "white")
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % cols) * (w + gap), (i // cols) * (h + gap)))
    sheet.save(out); return out


def before_after(original_pdf, pairs, new_pngs, out, width=640):
    """Original slide beside its new version, one row per pair [(original_page, new_slide)], 1-based."""
    import fitz
    from PIL import Image
    doc = fitz.open(original_pdf); h = int(width * 9 / 16); g = 12
    sheet = Image.new("RGB", (width * 2 + g * 3, (h + g) * len(pairs) + g), "#e9e5dd")
    for i, (o, n) in enumerate(pairs):
        y = g + i * (h + g)
        pm = doc[o - 1].get_pixmap(dpi=72); orig = Image.frombytes("RGB", (pm.width, pm.height), pm.samples)
        sheet.paste(orig.resize((width, h)), (g, y))
        sheet.paste(Image.open(new_pngs[n - 1]).convert("RGB").resize((width, h)), (width + 2 * g, y))
    sheet.save(out); return out


def pdf_check(pdf, max_words=55, margin=6):
    """Check the RENDERED deck, where overflow actually shows: text running off the page, lines of text
    colliding or running across the edge of a photo, and slides with too many words to skim. Returns a list of problems; empty means clean."""
    import fitz
    out = []
    for i, p in enumerate(fitz.open(pdf), 1):
        W, H = p.rect.width, p.rect.height
        lines, words = [], 0
        for b in p.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                t = "".join(sp["text"] for sp in l["spans"]).strip()
                if not t:
                    continue
                x0, _, x1, _ = l["bbox"]
                # visible glyph band from the baseline, not the line box (which includes leading)
                base = max(sp["origin"][1] for sp in l["spans"]); sz = max(sp["size"] for sp in l["spans"])
                y0, y1 = base - 0.72 * sz, base + 0.2 * sz
                lines.append((x0, y0, x1, y1, t)); words += sum(1 for k in t.split() if any(c.isalnum() for c in k))
                if x1 > W - margin or y1 > H - margin or x0 < margin or y0 < margin:
                    out.append(f"{i}\tOFF PAGE\t'{t[:40]}'")
        for a in range(len(lines)):
            for c in range(a + 1, len(lines)):
                A, C = lines[a], lines[c]
                ix = min(A[2], C[2]) - max(A[0], C[0]); iy = min(A[3], C[3]) - max(A[1], C[1])
                if ix > 3 and iy > 1:
                    out.append(f"{i}\tCOLLIDE\t'{A[4][:30]}' / '{C[4][:30]}'")
        pics = [im["bbox"] for im in p.get_image_info() if 0.04 * W * H < (im["bbox"][2] - im["bbox"][0]) * (im["bbox"][3] - im["bbox"][1]) < 0.9 * W * H]
        for x0, y0, x1, y1, t in lines:
            for a0, b0, a1, b1 in pics:
                ix, iy = min(x1, a1) - max(x0, a0), min(y1, b1) - max(y0, b0)
                part = ix > 3 and iy > 1 and (3 < ix < x1 - x0 - 3 or 1.5 < iy < y1 - y0 - 1.5)
                if part:
                    out.append(f"{i}\tPHOTO EDGE\t'{t[:40]}' runs across the edge of a photo; keep it fully on or fully off")
                    break
        if words > max_words:
            out.append(f"{i}\tDENSE\t{words} words (keep it near {max_words}; cut words or split the slide)")
    return out


def _lum(c):
    c = [v / 255 for v in c]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def readability(pdf, max_words=55):
    """Readability report for a rendered deck, slide by slide, measured the way a reader meets it:
    - SIZE: text under 10.5pt, or sentence-length text (6+ words) under 13pt
    - CONTRAST: text against what is actually behind it (sampled from the render) under WCAG 4.5:1
      (3:1 for text 18pt and up)
    - LINE: lines over ~85 characters (hard to track across a slide)
    - SIZES: more than five distinct text sizes on one slide (title, heading, body, label, page number)
    - WORDS: more than max_words on the slide
    - PANEL: a large light screenshot, card or diagram on a dark slide (or dark on light)
    Returns (problems, per-slide summary). Fix every problem; the summary helps judge the deck as a whole."""
    import fitz
    from PIL import Image
    out, summary = [], []
    doc = fitz.open(pdf)
    for i, p in enumerate(doc, 1):
        pix = p.get_pixmap(dpi=72); img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        sizes, words, worst = set(), 0, 21.0
        for b in p.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                spans = [sp for sp in l["spans"] if sp["text"].strip()]
                if not spans:
                    continue
                t = "".join(sp["text"] for sp in spans).strip(); n = sum(1 for w_ in t.split() if any(ch.isalnum() for ch in w_)); words += n
                sz = max(sp["size"] for sp in spans); sizes.add(round(sz))
                if sz < 10.4 or (n >= 6 and sz < 12.9):
                    out.append(f"{i}\tSIZE\t{sz:.1f}pt '{t[:40]}'")
                if len(t) > 85:
                    out.append(f"{i}\tLINE\t{len(t)} characters '{t[:40]}...'")
                c = spans[0]["color"]; fg = ((c >> 16) & 255, (c >> 8) & 255, c & 255)
                x0, y0, x1, y1 = [int(v) for v in l["bbox"]]
                region = img.crop((max(0, x0), max(0, y0), min(img.width, x1 + 1), min(img.height, y1 + 1)))
                px_ = list(region.getdata())
                if not px_:
                    continue
                far = [q for q in px_ if sum(abs(a - b) for a, b in zip(q, fg)) > 120] or px_
                # background = the half of the surrounding pixels that contrasts most with the text, so a soft
                # halo or shade drawn behind light text counts, while flat low-contrast backgrounds still fail
                far.sort(key=lambda q: abs(_lum(q) - _lum(fg)), reverse=True)
                far = far[: max(1, len(far) // 2)]
                bg = tuple(sorted(v)[len(v) // 2] for v in zip(*far))
                L1, L2 = sorted((_lum(fg), _lum(bg)), reverse=True)
                ratio = (L1 + 0.05) / (L2 + 0.05); worst = min(worst, ratio)
                need = 3.0 if sz >= 18 else 4.5
                if ratio < need:
                    out.append(f"{i}\tCONTRAST\t{ratio:.1f}:1 (needs {need}) '{t[:40]}'")
        # PANEL: a large light block (screenshot, card or diagram) on a dark slide, or a large dark block on a
        # light one. The eye adapts to the bright block, so the slide's own text and the block's small text both
        # get harder to read. Put light screens on light slides, or use the product's dark mode, or zoom-crop.
        W, H = img.width, img.height
        edge = [img.getpixel((x, y)) for x in range(0, W, 8) for y in (6, H - 7)] + \
               [img.getpixel((x, y)) for y in range(0, H, 8) for x in (6, W - 7)]
        field = sorted(_lum(q) for q in edge)[len(edge) // 2]
        blocks = [fitz.Rect(d["bbox"]) for d in p.get_image_info()]
        blocks += [d["rect"] for d in p.get_drawings() if d.get("fill") and d["rect"].width * d["rect"].height > 0]
        for r in blocks:
            r = r & p.rect
            if r.is_empty or r.width * r.height < 0.05 * p.rect.width * p.rect.height or r.width * r.height > 0.8 * p.rect.width * p.rect.height:
                continue
            reg = img.crop((int(r.x0), int(r.y0), int(r.x1), int(r.y1))).resize((40, 40))
            mean = sum(_lum(q) for q in reg.getdata()) / 1600
            if (field < 0.12 and mean > 0.5) or (field > 0.6 and mean < 0.08):
                out.append(f"{i}\tPANEL\t{'light' if mean > 0.5 else 'dark'} block {int(r.width)}x{int(r.height)}pt at "
                           f"({int(r.x0)},{int(r.y0)}) on a {'dark' if field < 0.12 else 'light'} slide; match the slide's field, use dark mode, or zoom-crop")
                break
        if len(sizes) > (6 if max(sizes or {0}) >= 60 else 5):  # a hero-number slide gets one extra size
            out.append(f"{i}\tSIZES\t{len(sizes)} text sizes ({sorted(sizes)}); use the slide's title, heading and body (plus label and page number)")
        if words > max_words:
            out.append(f"{i}\tWORDS\t{words} words; aim for {max_words}, move detail to the notes")
        summary.append((i, words, len(sizes), round(worst, 1)))
    return out, summary
