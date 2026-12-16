#!/usr/bin/env python3
"""Turn rendered decks into pages a founder can scroll through. No server, nothing to install beyond
PyMuPDF (and python-pptx for speaker notes). Each command writes one self-contained HTML file (images
inlined), so it opens anywhere and can be sent to a cofounder as is.

  present.py options <options.json> [--out FILE] [--open]
      options.json: {"company": "...", "intro": "...",
                     "options": [{"name": "...", "why": "...", "pdf": "path", "pages": [1, 3, 4]}, ...]}
      Paths in options.json are relative to the json file.
  present.py deck <deck.pdf> [--pptx deck.pptx] [--company NAME] [--out FILE] [--open]
      Every slide large, with its title and speaker notes, and links to the PowerPoint and PDF.

Feedback happens in the chat ("slide 3: bigger photo"); the page tells the reader how.
"""
import argparse, base64, html, io, os, re, subprocess, sys, webbrowser
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(os.path.dirname(HERE), "assets"))
import ready; ready.use()
W = 1600  # render width in px


def slides(pdf, pages=None):
    import fitz
    from PIL import Image
    doc = fitz.open(pdf)
    out = []
    for n in pages or range(1, len(doc) + 1):
        page = doc[n - 1]
        z = W / page.rect.width
        pix = page.get_pixmap(matrix=fitz.Matrix(z, z))
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        buf = io.BytesIO(); img.save(buf, "JPEG", quality=86, optimize=True)
        out.append({"n": n, "src": "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(),
                    "ratio": pix.height / pix.width})
    return out


def notes(pptx):
    if not pptx:
        return []
    try:
        from pptx import Presentation
    except ImportError:
        return []
    rows = []
    for s in Presentation(pptx).slides:
        t = s.shapes.title.text_frame.text if s.shapes.title is not None else ""
        n = s.notes_slide.notes_text_frame.text if s.has_notes_slide else ""
        rows.append((re.sub(r"\s+", " ", t).strip(), n.strip()))
    return rows


def page(title, body, script=""):
    css = open(os.path.join(HERE, "present.css")).read()
    return ("<!doctype html><html lang=en><head><meta charset=utf-8>"
            "<meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>{html.escape(title)}</title><style>{css}</style></head><body>{body}"
            f"<div class=viewer hidden><img alt=''><span class=count></span></div>"
            f"<script>{open(os.path.join(HERE, 'present.js')).read()}{script}</script></body></html>")


def esc(s):
    return html.escape(s or "")


def paras(text):
    return "".join(f"<p>{esc(p.strip())}</p>" for p in re.split(r"\n\s*\n|\n", text or "") if p.strip())


def img(s, alt, n):
    return (f"<img class=slide src='{s['src']}' alt='{esc(alt)}' data-n='{n}' "
            f"style='aspect-ratio:{1/s['ratio']:.4f}' loading=lazy>")


def build_options(spec_path):
    import json
    base = os.path.dirname(os.path.abspath(spec_path))
    spec = json.load(open(spec_path))
    company = spec.get("company", "Your company")
    opts = spec["options"]
    letters = "ABCDEFG"
    nav = "".join(f"<a href='#opt-{letters[i]}'>{letters[i]} <span>{esc(o['name'])}</span></a>" for i, o in enumerate(opts))
    sections = []
    for i, o in enumerate(opts):
        L = letters[i]
        pdf = o["pdf"] if os.path.isabs(o["pdf"]) else os.path.join(base, o["pdf"])
        ss = slides(pdf, o.get("pages") or [1, 2, 3])
        cover, rest = ss[0], ss[1:]
        pair = "".join(f"<figure>{img(s, o['name'], k + 2)}</figure>" for k, s in enumerate(rest))
        sections.append(
            f"<section class=option id='opt-{L}'>"
            f"<header><div class=letter>{L}</div><div><h2>{esc(o['name'])}</h2><p class=why>{esc(o.get('why'))}</p></div></header>"
            f"<figure class=cover>{img(cover, o['name'] + ' cover', 1)}</figure>"
            f"<div class=pair>{pair}</div>"
            f"</section>")
    n = len(opts)
    words = {2: "Two", 3: "Three", 4: "Four"}.get(n, str(n))
    body = (f"<main class=options>"
            f"<div class=top><span class=company>{esc(company)}</span><nav>{nav}</nav></div>"
            f"<div class=intro><h1>{words} ways your deck could look</h1>"
            f"<p>{esc(spec.get('intro') or 'Same story and numbers in each. Only the design changes. Click any slide to see it full screen.')}</p></div>"
            + "".join(sections) +
            f"<footer class=reply><h2>Pick one in the chat</h2>"
            f"<p>Reply with a letter, like <q>B</q>. Or mix them, like <q>B, with the cover from A</q>. "
            f"The full deck gets built in the one you choose.</p></footer></main>")
    return page(f"{company}: deck directions", body)


def build_deck(pdf, pptx=None, company=None, out=None):
    ss = slides(pdf)
    nt = notes(pptx)
    company = company or re.sub(r"[_-]+", " ", os.path.splitext(os.path.basename(pdf))[0]).replace(" Investor Deck", "")
    rel = lambda p: os.path.relpath(os.path.abspath(p), os.path.dirname(os.path.abspath(out))) if p else None
    links = "".join(f"<a href='{esc(rel(p))}' download>{lab}</a>" for p, lab in ((pptx, "PowerPoint"), (pdf, "PDF")) if p)
    items = []
    for i, s in enumerate(ss):
        t, n = nt[i] if i < len(nt) else ("", "")
        items.append(
            f"<article class=s id='s{i+1}'>"
            f"<figure>{img(s, t or f'Slide {i+1}', i + 1)}</figure>"
            f"<div class=meta><div class=num>{i+1:02d}</div>"
            f"<div><h3>{esc(t)}</h3><div class=notes>{paras(n)}</div></div></div></article>")
    body = (f"<main class=deck>"
            f"<div class=top><span class=company>{esc(company)}</span>"
            f"<span class=sub>Investor deck, {date.today():%B %Y}</span><span class=links>{links}</span></div>"
            + "".join(items) +
            f"<footer class=reply><h2>Want something changed?</h2>"
            f"<p>Say it in the chat with the slide number, like <q>slide 4: the chart should lead</q>. "
            f"The deck, this page and the .pptx update together.</p></footer></main>")
    return page(f"{company} investor deck", body)


def finish(text, out, open_it):      # only with --open: a founder already has their page, and a second one is confusing
    with open(out, "w") as f:
        f.write(text)
    print(os.path.abspath(out))
    if open_it:
        if sys.platform == "darwin":
            subprocess.run(["open", out], check=False)
        else:
            webbrowser.open("file://" + os.path.abspath(out))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("options"); o.add_argument("spec"); o.add_argument("--out"); o.add_argument("--open", action="store_true")
    d = sub.add_parser("deck"); d.add_argument("pdf"); d.add_argument("--pptx"); d.add_argument("--company")
    d.add_argument("--out"); d.add_argument("--open", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "options":
        out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.spec)), "options.html")
        finish(build_options(a.spec), out, a.open)
    else:
        out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.pdf)), "deck.html")
        finish(build_deck(a.pdf, a.pptx, a.company, out), out, a.open)


if __name__ == "__main__":
    main()
