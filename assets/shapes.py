"""Clean drawn shapes, for when an idea needs one drawn. A drawing tool, not a source of ideas. Only needs Pillow.

    from shapes import Art, coil, drop
    a = Art()                        # see-through 1600 by 900; Art("#0B3D2E") for a solid ground
    a.ring(1300, 470, 560, 105, 130, 223, "#2FD9C0")
    a.save("looks/bg/ring-1.png")

Everything is in slide pixels (1600 by 900), may run off any edge, and comes out smooth.
"""
import math
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

SS = 2


class Art:
    def __init__(self, ground=None, w=1600, h=900):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w * SS, h * SS), ground or (0, 0, 0, 0))

    # ---- one shape at a time
    def _mask(self, draw):
        m = Image.new("L", self.im.size, 0)
        draw(ImageDraw.Draw(m)); return m

    def _lay(self, mask, color, shadow=0, edge=0):
        if shadow:
            s = mask.filter(ImageFilter.GaussianBlur(shadow * SS * .55))
            dx, dy = int(shadow * .35 * SS), int(shadow * .6 * SS)
            s = s.transform(s.size, Image.AFFINE, (1, 0, -dx, 0, 1, -dy), fillcolor=edge).point(lambda v: int(v * .4))
            self.im.alpha_composite(Image.merge("RGBA", [Image.new("L", self.im.size, v) for v in (6, 14, 14)] + [s]))
        c = Image.new("RGBA", self.im.size, color); c.putalpha(ImageChops.multiply(mask, c.getchannel("A")))
        self.im.alpha_composite(c); return self

    def poly(self, pts, color, shadow=0):
        return self._lay(self._mask(lambda d: d.polygon([(x * SS, y * SS) for x, y in pts], fill=255)), color, shadow)

    def rect(self, x, y, w, h, color, round=0, shadow=0):
        b = [x * SS, y * SS, (x + w) * SS - 1, (y + h) * SS - 1]
        return self._lay(self._mask(lambda d: d.rounded_rectangle(b, round * SS, fill=255)), color, shadow)

    def circle(self, cx, cy, r, color, shadow=0):
        return self._lay(self._mask(lambda d: d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], fill=255)), color, shadow)

    def line(self, pts, width, color, shadow=0):
        """One line through many points, round ends. Give it lots of points (coil, wave) so it's smooth."""
        q = [(x * SS, y * SS) for x, y in pts]; r = width * SS / 2
        def draw(d):
            d.line(q, fill=255, width=max(1, int(width * SS)), joint="curve")
            for x, y in (q[0], q[-1]): d.ellipse([x - r, y - r, x + r, y + r], fill=255)
        return self._lay(self._mask(draw), color, shadow)

    def ring(self, cx, cy, r, width, start, sweep, color, shadow=0):
        """Part of a ring with round ends. Angles in degrees, clockwise from the right."""
        n = max(60, int(abs(sweep) * 2))
        return self.line([(cx + r * math.cos(math.radians(start + sweep * i / n)), cy + r * math.sin(math.radians(start + sweep * i / n))) for i in range(n + 1)], width, color, shadow)

    def letter(self, text, font, height, x, y, color, index=0):
        """A huge letter or word. height is its real drawn height; x, y is its top left. Run it off an edge."""
        f = ImageFont.truetype(font, 1000, index=index); b = f.getbbox(text)
        f = ImageFont.truetype(font, int(1000 * height * SS / (b[3] - b[1])), index=index); b = f.getbbox(text)
        return self._lay(self._mask(lambda d: d.text((x * SS - b[0], y * SS - b[1]), text, font=f, fill=255)), color)

    def logo(self, path, cx, cy, height, color, shadow=0):
        """Their logo mark as one flat color at any size, edges kept sharp. path: a PNG with see-through or plain ground."""
        g = Image.open(path).convert("RGBA")
        m = g.getchannel("A")
        if m.getextrema()[0] > 250:
            p = g.convert("L"); m = p if p.getpixel((0, 0)) < 128 else ImageChops.invert(p)
        m = m.crop(m.getbbox()); k = height * SS / m.height
        m = m.resize((max(1, int(m.width * k)), int(height * SS)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(max(.1, k * .6)))
        m = m.point(lambda v: max(0, min(255, int((v - 128) * max(1, k) * 2 + 128))))
        full = Image.new("L", self.im.size, 0); full.paste(m, (int(cx * SS - m.width / 2), int(cy * SS - m.height / 2)))
        return self._lay(full, color, shadow)

    # ---- whole devices
    def blocks(self, x, y, w, h, colors, share=.5):
        """Color blocks: each takes `share` of what's left (a real fact: half, a third). The last fills the rest."""
        for i, c in enumerate(colors):
            if i == len(colors) - 1: self.rect(x, y, w + 1, h + 1, c); break
            if w >= h: a = w * share; self.rect(x + w - a, y, a + 1, h + 1, c); w -= a
            else: a = h * share; self.rect(x, y + h - a, w + 1, a + 1, c); h -= a
        return self

    def layers(self, outline, colors, scale=1.0, inner=.3, center=(800, 450), shadow=26):
        """Sheets of paper with an opening that gets smaller. outline(s) gives the opening's points around 0,0 at size s;
        colors run from the top sheet to the deepest. Four to six sheets."""
        full = Image.new("L", self.im.size, 255); n = len(colors)
        self._lay(full, colors[-1])
        for i in range(n - 2, -1, -1):
            s = scale * (1 - (1 - inner) * i / max(1, n - 2))
            hole = self._mask(lambda d: d.polygon([((center[0] + x) * SS, (center[1] + y) * SS) for x, y in outline(s)], fill=255))
            self._lay(ImageChops.invert(hole), colors[i], shadow, 255)
        return self

    def photo(self, path, x, y, w, h, focus=(.5, .5)):
        """One photo filling a box, never stretched. focus is the point to keep, 0 to 1."""
        p = Image.open(path).convert("RGBA"); k = max(w * SS / p.width, h * SS / p.height)
        p = p.resize((math.ceil(p.width * k), math.ceil(p.height * k)), Image.LANCZOS)
        l, t = int((p.width - w * SS) * focus[0]), int((p.height - h * SS) * focus[1])
        self.im.paste(p.crop((l, t, l + int(w * SS), t + int(h * SS))), (int(x * SS), int(y * SS))); return self

    def save(self, path):
        self.im.resize((self.w, self.h), Image.LANCZOS).save(path); return path


# ---- points for line() and layers()
def coil(cx, cy, outer, inner, turns, start=90):
    """A line winding in to a point. Put a straight run in front so it arrives from off the slide."""
    n = int(turns * 140)
    return [(cx + (outer + (inner - outer) * i / n) * math.cos(math.radians(start) - 2 * math.pi * turns * i / n),
             cy + (outer + (inner - outer) * i / n) * math.sin(math.radians(start) - 2 * math.pi * turns * i / n)) for i in range(n + 1)]


def wave(x0, x1, y, height, length, phase=0):
    return [(x, y + height * math.sin(2 * math.pi * (x - x0) / length + phase)) for x in range(int(x0), int(x1) + 1, 3)]


def drop(size, n=200):
    """A water drop, point up, `size` tall, centered on 0,0. Write one like this for the shape in their logo.
    Keep the round end in view: cut off, a drop reads as a flame."""
    r, cy = size * .31, size * .19; a = math.asin(r / (size / 2 + cy)); out = [(0, -size / 2)]
    for i in range(n + 1):
        t = -a + (math.pi + 2 * a) * i / n
        out.append((r * math.cos(t), cy + r * math.sin(t)))
    return out


def sheet(files, out, cols=3, w=640, gap=16):
    """Many pictures on one sheet, for looking at them side by side."""
    h = w * 9 // 16; rows = (len(files) + cols - 1) // cols
    s = Image.new("RGB", (cols * (w + gap) + gap, rows * (h + gap) + gap), (60, 60, 60))
    for i, f in enumerate(files):
        p = Image.open(f).convert("RGB").resize((w, h), Image.LANCZOS); s.paste(p, (gap + i % cols * (w + gap), gap + i // cols * (h + gap)))
    s.save(out); return out
