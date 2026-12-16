#!/usr/bin/env python3
"""Starter for a founder deck in the EDITORIAL PLATE system (one of several; see references/styles.md). Use it for
build conventions in every deck, but its layouts only when the deck's direction is Editorial plate. Copy to <workspace>/pptx/build.py, set BRAND from the brand read, then replace
the DEMO content with the slides in deck.md. Each archetype below is a proven layout from real deck review rounds;
adapt positions to the content, but keep the rules each one encodes.

Run it as-is to self-test: python3 template.py  (builds a demo deck with placeholder photos into /tmp).
"""
import pathlib, sys
# The kit lives next to this file in the skill; after copying this starter into a workspace, point this at the
# skill's assets folder (or set PITCH_DECK_ASSETS).
import os
sys.path.insert(0, os.environ.get("PITCH_DECK_ASSETS", str(pathlib.Path(__file__).resolve().parent)))
from pptx_kit import Deck, photo, icon_png, check, render, agent_view, memo, pdf_check, readability, empty_space

# ---- brand read (from the founder's site CSS, logo and photos; never invented; never the navy/teal/cream AI palette, see design-bar.md) ----
BRAND = dict(title_font="Montserrat Medium", body_font="Montserrat",
             paper="F5F5F3", ink="1D2126", ink2="4A5058", accent="2445D6", dark="1D2126",
             on_dark="FFFFFF", accent_on_dark="9DB1FF", rule="D9DBDE")   # a made-up sample brand
B = BRAND
D = Deck(B["title_font"], B["body_font"])
OUT = pathlib.Path("/tmp/pitch-deck-template"); BUILD = OUT / "build"


def title(s, text, x=80, y=146, w=1440, size=32, color=None):
    """Action title in the real title placeholder: full width, one or two lines, never a stub last line."""
    D.text(s, x, y, w, 110, text, size=size, color=color or B["ink"], font=B["title_font"], line=1.02, as_title=True)


def cover(img, headline_lines, wordmark, tagline, subline, notes):
    """Full-bleed real photo, soft floor, inset white frame, stacked headline bottom-left."""
    s = D.slide()
    D.image(s, photo(img, 1600, 900, BUILD / "cover.jpg", floor=200), 0, 0, 1600, 900, name="Cover photo",
            alt="Cover photograph")
    D.inset_frame(s, 0, 0, 1600, 900, inset=18)
    D.text(s, 72, 62, 500, 30, wordmark, size=13.5, color="FFFFFF", spacing=6, bold=True)
    D.text(s, 72, 100, 700, 30, tagline, size=13.5, color="FFFFFF")
    D.text(s, 72, 500, 1100, 240, headline_lines, size=42.7, color="FFFFFF", font=B["title_font"], line=1.02, as_title=True)
    D.text(s, 72, 806, 700, 30, subline, size=13.5, color="E6E1DA")
    D.notes(s, notes)
    return s


def labeled_scene(n, img, box, labels, kicker, headline, points, notes, alt):
    """Photo half with every real product in it labeled (the preferred layout), argument on the other half.
    labels: [(x, y, text, dx, dy)] in slot px. points: [(icon, heading, body)]."""
    s = D.slide(B["paper"])
    D.image(s, photo(img, 680, 900, BUILD / f"scene{n}.jpg", box=box), 0, 0, 680, 900, name="Scene", alt=alt)
    D.inset_frame(s, 0, 0, 680, 900, inset=18)
    for x, y, t, dx, dy in labels:
        D.callout(s, x, y, t, dx, dy)
    D.kicker(s, 740, 72, kicker, B["accent"])
    title(s, headline, x=740, w=780)
    for i, (ic, h, b) in enumerate(points):
        y = 330 + i * 190
        D.image(s, icon_png(ic, B["accent"]), 740, y, 40, 40)
        D.text(s, 800, y, 700, 34, h, size=18, font=B["title_font"], color=B["ink"])
        D.text(s, 800, y + 40, 700, 90, b, size=13.5, color=B["ink2"], line=1.12)
    D.page_number(s, n, B["ink"]); D.notes(s, notes)
    return s


def hero_number(n, kicker, headline, number, number_label, notes_left, notes_right, notes):
    """Number slide: one hero number, the rest annotated off it with leaders. Never a grid of stats.
    notes_left/right: (group heading, [(value, label)])."""
    s = D.slide(B["paper"])
    D.kicker(s, 80, 72, kicker, B["accent"]); title(s, headline)
    D.text(s, 74, 290, 760, 210, number, size=124, color=B["accent"], font=B["body_font"], line=0.9)
    D.text(s, 84, 540, 900, 40, number_label, size=13.5, color=B["ink"])
    for (h, rows), (py, ty) in zip((notes_left, notes_right), ((360, 300), (450, 470))):
        D.oval(s, 753, py - 7, 14, line=B["ink"], lw=1.25); D.oval(s, 757.5, py - 2.5, 5, fill=B["ink"])
        D.line(s, 760, py, 940, ty, B["ink"], lw=0.75); D.line(s, 940, ty, 990, ty, B["ink"], lw=0.75)
        D.text(s, 1000, ty - 14, 520, 26, h, size=13.5, color=B["ink2"], bold=True)
        for i, (v, l) in enumerate(rows):
            y = ty + 34 + i * 72
            D.text(s, 1000, y, 200, 54, v, size=32, font=B["body_font"], color=B["ink"], anchor="m")
            D.text(s, 1210, y, 315, 54, l, size=13.5, color=B["ink2"], anchor="m")
    D.page_number(s, n, B["ink"]); D.notes(s, notes)
    return s


def sequence_and_band(n, kicker, headline, img, img_alt, steps, band_title, band_lead, band_rest, notes):
    """Two points, two places: how it works (picture + a short sequence on a thin line) and a labeled band
    across the full width for the second point (economics, use of funds)."""
    s = D.slide(B["paper"])
    D.kicker(s, 80, 72, kicker, B["accent"]); title(s, headline)
    D.image(s, photo(img, 920, 399, BUILD / f"seq{n}.jpg"), 80, 262, 920, 399, name="Picture", alt=img_alt)
    D.inset_frame(s, 80, 262, 920, 399, inset=14)
    D.line(s, 1067, 282, 1067, 520, B["rule"], lw=1)
    for i, (h, b) in enumerate(steps):
        y = 262 + i * 132
        hot = i == 1
        D.oval(s, 1060, y + 8, 14, fill=B["accent"] if hot else B["paper"], line=B["accent"] if hot else B["ink2"], lw=1)
        D.text(s, 1094, y, 426, 30, h, size=18, font=B["title_font"], color=B["accent"] if hot else B["ink"])
        D.text(s, 1094, y + 34, 426, 76, b, size=13.5, color=B["ink2"], line=1.08)
    D.line(s, 80, 716, 1520, 716, B["rule"], lw=0.75)
    D.text(s, 80, 740, 280, 30, band_title, size=18, font=B["title_font"], color=B["ink"])
    D.text(s, 380, 740, 320, 30, band_lead, size=18, font=B["title_font"], color=B["accent"])
    D.text(s, 720, 744, 800, 30, band_rest, size=13.5, color=B["ink2"])
    D.page_number(s, n, B["ink"]); D.notes(s, notes)
    return s


def timeline_and_band(n, kicker, headline, phases, band_title, band_items, notes, spans=None):
    """The raise: time and money only. A dimension line measuring the plan, phases on their ticks,
    use of funds as its own labeled band. No repeated product imagery.
    spans: labels between ticks (e.g. ["12 months", "12 months"]) only when the founder has given the timing;
    leave None and the line shows the sequence without invented durations."""
    s = D.slide(B["paper"])
    D.kicker(s, 80, 72, kicker, B["accent"]); title(s, headline)
    xs = [80 + i * 480 for i in range(len(phases))]
    D.dimension(s, xs, 330, spans or [""] * (len(xs) - 1), color=B["ink"], label_color=B["ink2"])
    for i, ((h, b), x) in enumerate(zip(phases, xs)):
        D.text(s, x, 370, 430, 30, h, size=18, font=B["title_font"], color=B["accent"] if i == 0 else B["ink"])
        D.text(s, x, 406, 430, 90, b, size=13.5, color=B["ink2"], line=1.08)
    D.line(s, 80, 640, 1520, 640, B["rule"], lw=0.75)
    D.text(s, 80, 666, 300, 30, band_title, size=18, font=B["title_font"], color=B["ink"])
    for i, t in enumerate(band_items):
        D.text(s, 340 + (i % 2) * 520, 670 + (i // 2) * 36, 500, 30, t, size=13.5, color=B["ink2"])
    D.page_number(s, n, B["ink"]); D.notes(s, notes)
    return s


def team(n, kicker, headline, people, notes, photo_dir=None):
    """Standard team slide: a headshot (or an initials slot if missing) per cofounder, name, role, and what they've done.
    people: [(name, role, initials, track_record_text, track_image_or_None, track_label)]."""
    s = D.slide(B["paper"]); D.kicker(s, 80, 72, kicker, B["accent"]); title(s, headline)
    for i, (nm, role, ini, text, img, lab) in enumerate(people):
        x = 80 + i * 500
        head = pathlib.Path(photo_dir or ".") / f"headshot-{ini.lower()}.jpg"
        if photo_dir and head.exists():
            D.image(s, photo(head, 120, 120, BUILD / f"head-{ini}.jpg"), x, 250, 120, 120, alt=f"Photo of {nm}")
        else:
            D.oval(s, x, 250, 120, fill=B["rule"], name=f"Photo needed {nm}")
            D.text(s, x, 250, 120, 120, ini, size=18, color=B["ink2"], font=B["title_font"], align="c", anchor="m")
        D.text(s, x + 140, 266, 300, 36, nm, size=18, font=B["title_font"], color=B["ink"])
        D.text(s, x + 140, 304, 300, 50, role, size=13.5, color=B["accent"] if i == 0 else B["ink2"])
        y = 390
        if img:
            D.image(s, photo(img, 440, 200, BUILD / f"track-{ini}.jpg"), x, y, 440, 200, alt=f"{nm}'s background: {lab}")
            y += 210
        D.text(s, x, y, 440, 26, lab, size=13.5, color=B["ink2"])
        D.text(s, x, y + 30, 430, 140, text, size=13.5, color=B["ink"], line=1.12)
    D.page_number(s, n, B["ink"]); D.notes(s, notes)
    return s


def market_circles(n, kicker, headline, rings, notes):
    """Standard market slide: TAM, SAM, SOM as nested circles sized by area. rings: [(label, value_or_None, text)]
    outermost first. SOM is always present: if the founders lack one, compute it bottom-up (units x 5-year share x price,
    sourced inputs or named assumptions), put the arithmetic in its text and call it an estimate (the ask to confirm goes in todo.json)."""
    import math
    from lxml import etree
    from pptx.oxml.ns import qn
    s = D.slide(B["paper"]); D.kicker(s, 80, 72, kicker, B["accent"]); title(s, headline)
    cx, cy, R = 400, 540, 280
    top = rings[0][1]
    for i, (lab, val, text) in enumerate(rings):
        r = R * math.sqrt(val / top) if val else 34
        o = D.oval(s, cx - r, cy - r, 2 * r, fill=B["paper"] if not val else ["EEEFF0", "DCDEE0", "C4C7CA"][min(i, 2)],
                   line=B["accent"] if val else B["ink"], lw=1)
        if not val:
            d = etree.SubElement(o.line._get_or_add_ln(), qn("a:prstDash")); d.set("val", "dash")
        py, ly = cy - r + (24 if val else 0), 250 + i * 150
        D.line(s, cx, py, 760, ly + 18, B["ink"], lw=0.75); D.line(s, 760, ly + 18, 800, ly + 18, B["ink"], lw=0.75)
        D.text(s, 812, ly, 700, 36, f"{lab}  " + (text.split('|')[0] if val else "to come"), size=24, font=B["title_font"], color=B["ink"])
        D.text(s, 812, ly + 50, 700, 60, text.split('|')[-1], size=13.5, color=B["ink2"])
    D.page_number(s, n, B["ink"]); D.notes(s, notes)
    return s


if __name__ == "__main__":
    from PIL import Image, ImageDraw
    BUILD.mkdir(parents=True, exist_ok=True)
    demo = BUILD / "demo.jpg"
    im = Image.new("RGB", (1600, 1000), (120, 110, 100)); d = ImageDraw.Draw(im)
    for i in range(0, 1600, 80):
        d.rectangle([i, 300, i + 60, 900], fill=(90 + i % 120, 80, 70))
    im.save(demo)
    cover(demo, ["Demo headline that states", "what the company does."], "COMPANY", "Their own tagline", "Seed investor presentation", "Cover notes.")
    labeled_scene(2, demo, None, [(120, 140, "Product one", 60, 60), (200, 520, "Product two", 60, -50)], "Their phrase as kicker",
                  "The problem, stated as a full-width action title.", [("search-x", "Pain one", "One sentence."), ("pencil-ruler", "Pain two", "One sentence.")],
                  "Problem notes.", "Demo scene")
    hero_number(3, "Traction", "People are lining up for this.", "3,100+", "waitlist signups",
                ("Where it comes from", [("120K", "subscribers")]), ("Fulfilled so far", [("$85K", "revenue"), ("40", "orders")]), "Traction notes.")
    sequence_and_band(4, "Business model", "How the marketplace works.", demo, "Demo map", [("Customer", "Does a thing."), ("Company", "Does the key thing."), ("Supplier", "Does a thing.")],
                      "The economics", "18% take rate", "Monthly contracts · self-serve setup", "Model notes.")
    timeline_and_band(5, "The raise", "Raising a seed round to reach the next milestone.", [("Today", "Now."), ("12 months", "Next."), ("24 months", "Then.")],
                      "Use of funds", ["Product", "Sales", "Supply chain", "Operations"], "Raise notes.", spans=["12 months", "12 months"])
    team(6, "Team", "The people who will win this market.", [("Founder One", "Cofounder, CEO · full-time", "FO", "What they built before.", None, "Past company"),
         ("Founder Two", "Cofounder, CTO", "FT", "What they built before.", demo, "Past company")], "Team notes.")
    market_circles(7, "Market", "A large market with a clear first wedge.", [("TAM", 5.0, "$5.0B|Whole market, source"), ("SAM", 0.6, "$600M|Reachable segment, source"), ("SOM", 0.012, "~$12M|1M units x 10% x $2-5 a year. Our estimate")], "Market notes.")
    D.meta("Company seed investor deck", "One-sentence description of what the company does.", "Company", "company, category, stage")
    out = OUT / "template-demo.pptx"; D.save(out); memo(out, OUT / "template-demo_text.md", "Company")
    print("\n".join(check(out)) or "check OK"); print(len(render(out, BUILD / "render")), "slides rendered"); print("\n".join(pdf_check(BUILD / "render" / "template-demo.pdf")) or "pdf_check OK"); print("\n".join(readability(BUILD / "render" / "template-demo.pdf")[0]) or "readability OK"); print("\n".join(empty_space(BUILD / "render" / "template-demo.pdf")) or "empty_space OK"); print(agent_view(out)[:300])
