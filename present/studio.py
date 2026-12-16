#!/usr/bin/env python3
"""The founder's studio: one local page where they drop their deck, see it marked up the way an investor would
read it, approve the plan for a better one, pick a look, and edit the result. The agent runs every command; the founder only uses the page.

Agent commands (all take the deck workspace folder):
  studio.py setup                          (no folder) get this computer ready, and say what is missing. Safe to run again
  studio.py open <ws> [--company NAME]     start the page if it isn't running, open it in the browser
  studio.py inbox <ws> [--wait SECONDS]    print what the founder did since last time (JSON lines);
                                           waits up to SECONDS for something new (exit 3 if nothing)
  studio.py status <ws> "<text>" [--stage S]  what the founder sees while they wait ("Reading your deck")
  studio.py read <ws> <read.json> [--so-far]   mark up their deck. --so-far shows slides as you finish reading them:
                                           {"verdict","summary","best":3,"fixes":[{"title","detail"}],
                                            "design":{"title","detail"},
                                            "slides":[{"n","call","skim":"yes"|"no","title","take","notes":[{"title","text",
                                              "find":"words on the slide" or "box":[x,y,w,h] as 0-1,
                                              "mark":"circle"|"underline"|"strike"|"bracket","about":"design","ask":{"id","q","prefill"}}]}],
                                            "missing":[{"name","title","take","ask"}]}
  studio.py squint <ws>                    every slide small and blurred: what a skimming investor sees first
  studio.py site <ws> <address>            read a website you found yourself, as if they had typed it in
  studio.py ask <ws> <questions.json>      ask on the page, one question at a time:
                                           [{"id","q","why","type":"text"|"choice"|"multi",
                                             "options":[{"label","detail"}],"prefill","source"}]
  studio.py story <ws> <story.json>        show the outline to approve:
                                           {"line", "skipped", "slides":[{"part":"Problem","title","point","visual","from":[2,3],"new":"from your site","open":"the round size"}]}
  studio.py options <ws> <options.json>    show the styles; run it again as covers and endings are drawn (format: SKILL.md, step 4)
  studio.py draft <ws> <pdf>               show the slides finished so far while the rest are being built
  studio.py marks <ws> <marks.json>        put the red pen on your own draft: {"slides":[{"n","notes":[{"title","find" or "box","mark"}]}]}.
                                           A note shows as fixed once the slide changes in the next draft
  studio.py deck <ws> <pdf> --pptx <pptx> [--note "what changed"]   show the deck, editable
  studio.py stop <ws>

Founder actions arrive in the inbox as {"type": "start" | "website" | "file" | "reply" | "answers" | "plan-note" |
"story" | "choice" | "change" | "edit", ...}. Text edits are applied to the PPTX right away and re-rendered; the agent must carry each "edit"
into its build script before the next rebuild so nothing the founder typed is lost.
"""
import hashlib, argparse, base64, json, math, os, re, shutil, signal, socket, subprocess, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, quote

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.append(os.path.join(os.path.dirname(HERE), "assets"))
import ready; ready.use()
import worker, history, talk, keep as as_is
KIT = os.path.join(os.path.dirname(HERE), "assets")
LOCK = threading.Lock()


# ---------- workspace files ----------
def S(ws, *p):
    d = os.path.join(os.path.abspath(ws), "studio")
    os.makedirs(os.path.join(d, "uploads"), exist_ok=True)
    return os.path.join(d, *p)


def rj(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def wj(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, path)


STAGES = ["reading", "asking", "story", "approving", "directions", "choosing", "building", "ready", "revising"]
GATES = ("start", "reply", "answers", "plan-note", "story", "look-note", "choice")       # messages the agent is expected to be waiting for
RUN = ("original", "original.json", "read.json", "reply.json", "plan-note.json", "questions.json", "answers.json", "story.json", "approved.json", "options.json", "options-so-far.json", "look-note.json", "choice.json", "draft.json", "draft-so-far.pdf", "compare.json", "compare.png", "review.json", "deck.json", "chat.json", "outcomes.json", "skipped.json", "talk.json", "links-left.json", "history",
       "status.json", "site", "render")           # everything that belongs to one run
WORK = ("pptx", "looks", "build", "deck.md", "story.md", "review.md", "pictures.md", "read.json", "questions.json", "story.json", "options.json", "marks.json", "todo.json", "say.json",
        "deck.html", "contact-sheet.png", "before-after.png")      # what the agent made for the last run; refs/ stays, it holds facts
EDIT = threading.Lock()
_CACHE = {}


def set_status(ws, text, stage=None):
    st = rj(S(ws, "status.json"), {}) or {}
    now = time.time()
    if stage and stage != st.get("stage"):
        st["stage"], st["stage_at"] = stage, now
    st.setdefault("began", now)
    st["text"], st["at"] = text, now
    if not st.get("log") or st["log"][-1]["text"] != text:
        st["log"] = (st.get("log", []) + [{"text": text, "at": now}])[-12:]
    wj(S(ws, "status.json"), st)


def post(ws, msg):
    msg = dict(msg, at=time.strftime("%Y-%m-%d %H:%M:%S"), ts=time.time())
    with LOCK, open(S(ws, "inbox.jsonl"), "a") as f:
        f.write(json.dumps(msg) + "\n")
    return msg


KINDS = {"deck": "Deck", "model": "Financial model", "logo": "Logo", "photo": "Photo", "other": "Other"}


def guess_kind(name):
    n = name.lower(); ext = n.rsplit(".", 1)[-1]
    if ext in ("pdf", "pptx", "ppt", "key"):
        return "deck"
    if ext in ("xlsx", "xls", "csv", "numbers", "gsheet"):
        return "model"
    if ext in ("png", "jpg", "jpeg", "webp", "svg", "heic", "gif"):
        return "logo" if "logo" in n else "photo"
    return "other"


# ---------- slides ----------
def render_pages(pdf, out_dir, width=1600):
    import fitz
    os.makedirs(out_dir, exist_ok=True)
    out, st = [], os.stat(pdf); key = "%s %d %d" % (os.path.abspath(pdf), st.st_mtime_ns, st.st_size); mark = out_dir.rstrip("/") + ".from"
    try: same = open(mark).read() == key                  # pictures of another file, or of an older copy, are never reused
    except OSError: same = False
    for i, page in enumerate(fitz.open(pdf), 1):
        f = os.path.join(out_dir, "slide-%02d.jpg" % i)
        if not same or not os.path.exists(f):
            z = width / page.rect.width
            page.get_pixmap(matrix=fitz.Matrix(z, z)).save(f, jpg_quality=88)
        out.append(f)
    for extra in set(os.listdir(out_dir)) - {os.path.basename(f) for f in out}:
        os.remove(os.path.join(out_dir, extra))          # the deck got shorter
    if not same:
        with open(mark, "w") as f: f.write(key)
    return out


# ---------- the founder's own deck, and the pen marks on it ----------
def open_original(ws, name, msg):
    """Turn the deck they dropped into a PDF the page can show, then hand it to the agent. A file that won't open stays
    on the page, which asks for another, so the agent never starts on it."""
    src, out = S(ws, "uploads", name), S(ws, "original", "deck.pdf")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    try:
        if name.lower().endswith(".pdf"):
            shutil.copy(src, out)
        else:
            sys.path.insert(0, KIT)
            from pptx_kit import render
            tmp = S(ws, "original", "tmp"); render(src, tmp)
            shutil.move(next(os.path.join(tmp, f) for f in os.listdir(tmp) if f.endswith(".pdf")), out)
            shutil.rmtree(tmp, ignore_errors=True)
        import fitz
        doc = fitz.open(out); pg = doc[0]
        wj(S(ws, "original.json"), {"name": name, "pdf": out, "ratio": pg.rect.width / pg.rect.height})
        if (rj(S(ws, "status.json"), {}) or {}).get("text") == "Opening your deck": set_status(ws, "Opened all %d slides" % len(doc), "reading")
        post(ws, msg)
    except BaseException as e:             # the kit exits when LibreOffice is missing
        wj(S(ws, "original.json"), {"name": name, "error": str(e)[:300] or e.__class__.__name__})


def find_lines(page, words):
    """The rectangles of the first place these words appear, one per line."""
    import fitz
    squash = lambda t: re.sub(r"\s+", "", t).lower()
    want, got, out = squash(words), "", []
    for q in page.search_for(words):
        if any((q & o).get_area() > q.get_area() * .5 for o in out if q.intersects(o)): continue     # drawn twice
        if out and abs(out[-1].y0 - q.y0) < q.height * .6 and abs(out[-1].y1 - q.y1) < q.height * .6: out[-1] |= q
        else: out.append(q)
        got += squash(page.get_textbox(q + (-1, 1, 1, -1)))
        if len(got) >= len(want) * .9:
            return out
    if out:
        return out
    # letter-spaced or oddly broken text: match on the characters alone
    ws, flat, spans = page.get_text("words"), "", []
    for w in ws:
        spans.append((len(flat), len(flat) + len(squash(w[4])), fitz.Rect(w[:4]))); flat += squash(w[4])
    i = flat.find(want)
    if i < 0 or not want:
        return []
    for a, b, rect in spans:
        if b > i and a < i + len(want):
            if out and abs(out[-1].y0 - rect.y0) < rect.height * .6: out[-1] |= rect
            else: out.append(fitz.Rect(rect))
    return out


PEN = tuple(v / 255 for v in (224, 48, 30))          # one red pen with a white edge, on every slide


def place_marks(pdf, read):
    """Give every note its mark in 0-1 page coordinates and a spot for its number that covers no words."""
    import fitz
    from PIL import Image, ImageFilter, ImageStat
    doc, lost = fitz.open(pdf), []
    for x in [x for s in read.get("slides", []) for x in s.get("notes", [])] + (read.get("missing") or []):
        if (x.get("ask") or {}).get("q") and not x["ask"].get("id"): x["ask"]["id"] = "q" + hashlib.md5(x["ask"]["q"].encode()).hexdigest()[:8]
    flat = not any(p.get_text().strip() for p in doc)
    if flat and any(x.get("find") and not x.get("box") for s in read.get("slides", []) for x in s.get("notes", [])):
        return ["this deck is flat images with no text in it, so `find` can't work: give every note a `box` measured off the slide"]
    for s in read.get("slides", []):
        if not 1 <= s.get("n", 0) <= len(doc):
            lost.append("slide %s is not in the deck" % s.get("n")); continue
        pg = doc[s["n"] - 1]; W, H = pg.rect.width, pg.rect.height; R = W * .0165
        words = [fitz.Rect(w[:4]) for w in pg.get_text("words")]; taken = list(words)
        px = pg.get_pixmap(matrix=fitz.Matrix(800 / W, 800 / W)); z = 800 / W
        busy = Image.frombytes("RGB", (px.width, px.height), px.samples).convert("L").filter(ImageFilter.FIND_EDGES)     # words inside pictures
        for k, note in enumerate(s.get("notes", [])):
            if note.get("box"):
                x, y, w, h = note["box"]; lines = [fitz.Rect(x * W, y * H, (x + w) * W, (y + h) * H)]
            elif note.get("find"):
                lines = find_lines(pg, note["find"])
                if not lines:
                    lost.append('slide %d: "%s" is not text on the slide; copy it exactly, or give a box' % (s["n"], note["find"])); continue
            else:
                continue                     # a note about the whole slide needs no mark
            b = fitz.Rect(lines[0])
            for l in lines[1:]: b |= l
            pad = W * .008; edge = b + (-pad, -pad, pad, pad)
            # a loop through a paragraph makes its neighbours unreadable, so phrases in running text get a line under them
            crowd = sum(1 for t in words if edge.intersects(t) and not any((t & l).width > t.width * .5 and (t & l).height > t.height * .3 for l in lines))
            kind = note.get("mark") or ("bracket" if len(lines) > 2 else "underline" if len(lines) > 1 else "circle")
            if kind == "circle" and crowd and not (b.height > H * .05 and b.width < W * .25): kind = "underline"      # a big number can take a loop
            spots = [(edge.x0 - R * 1.2, b.y0 + b.height / 2), (edge.x1 + R * 1.2, b.y0 + b.height / 2), (edge.x0, edge.y0 - R),
                     (edge.x1, edge.y0 - R), (edge.x0, edge.y1 + R), (edge.x1, edge.y1 + R), (edge.x0 - R, edge.y0), (edge.x1 + R, edge.y1),
                     (b.x0 + b.width / 2, edge.y0 - R), (b.x0 + b.width / 2, edge.y1 + R)]
            if kind == "bracket": spots = [spots[1], spots[3], spots[5]] + spots
            def cost(c):
                d = fitz.Rect(c[0] - R, c[1] - R, c[0] + R, c[1] + R)
                off = 0 if pg.rect.contains(d) else 1e6
                ink = 0 if off else ImageStat.Stat(busy.crop([int(v * z) for v in d])).mean[0] / 255 * d.width * d.height
                return off + ink * 2 + sum(abs((d & t).width * (d & t).height) for t in taken if d.intersects(t))
            c = min(spots, key=cost); taken.append(fitz.Rect(c[0] - R, c[1] - R, c[0] + R, c[1] + R))
            note["at"] = {"kind": kind, "lines": [[l.x0 / W, l.y0 / H, l.width / W, l.height / H] for l in lines],
                          "box": [b.x0 / W, b.y0 / H, b.width / W, b.height / H], "num": [c[0] / W, c[1] / H]}
        s["notes"] = sorted(s.get("notes", []), key=lambda x: (round(x["at"]["box"][1] + x["at"]["box"][3] / 2, 2), x["at"]["box"][0]) if x.get("at") else (9, 0) if x.get("ask") else (-1, 0))     # what's wrong with the whole slide comes first
        for k, x in enumerate([x for x in s["notes"] if x.get("at")], 1): x["at"]["no"] = k
    return lost


def read_now(ws, read):
    """Their deck with the notes being written this second, so the pen moves while the agent works."""
    if (read or {}).get("done"): return read
    new = [s for s in (rj(S(ws, "live.json"), {}) or {}).get("marks") or [] if s["n"] not in {x["n"] for x in (read or {}).get("slides", [])}]
    og = their_deck(ws)
    if not new or not og or not og.get("pdf") or (rj(S(ws, "status.json"), {}) or {}).get("stage") != "reading": return read
    key = json.dumps([new, og["pdf"]], sort_keys=True)
    if _CACHE.get("now", (0, 0))[0] != key:
        try: place_marks(og["pdf"], {"slides": new})        # changes them in place; a phrase that isn't on the slide just gets no mark yet
        except Exception: return read
        new[-1]["now"] = True
        _CACHE["now"] = (key, new)
    return dict(read or {}, slides=(read or {}).get("slides", []) + _CACHE["now"][1])


# ---------- links ----------
LINK = re.compile(r"(?:https?://|mailto:)\S+$", re.I)


def unwrap(u):
    """The address itself, without the redirect Google puts around links in an exported deck."""
    from urllib.parse import urlsplit, parse_qs
    u = (u or "").strip()
    try: p = urlsplit(u)
    except ValueError: return u
    q = parse_qs(p.query).get("q") if (p.hostname or "").endswith("google.com") and p.path == "/url" else None
    return q[0] if q else u


def same_link(u):
    """One form for addresses that go to the same place."""
    from urllib.parse import urlsplit
    u = unwrap(u)
    if u.lower().startswith("mailto:"): return u.split("?")[0].lower()
    p = urlsplit(u); return (p.hostname or "") + (":%d" % p.port if p.port else "") + p.path.rstrip("/") + ("?" + p.query if p.query else "") + ("#" + p.fragment if p.fragment else "")


def links(pdf):
    """Every working link in a PDF, page by page, with its place from 0 to 1."""
    import fitz
    def read():
        out = []
        with fitz.open(pdf) as d:
            for pg in d:
                W, H, got = pg.rect.width, pg.rect.height, []
                for l in pg.get_links():
                    r = fitz.Rect(l["from"]) & pg.rect; u = l.get("uri") or ""
                    if l["kind"] == fitz.LINK_URI and LINK.match(u) and not r.is_empty: got.append({"url": u, "box": [round(v, 4) for v in (r.x0 / W, r.y0 / H, r.width / W, r.height / H)]})
                out.append(got)
        return out
    try: return cached(("links", pdf), pdf, read)
    except Exception: return []


def pptx_links(path):
    """(slide, address) for every link in a PowerPoint, on words, shapes and pictures."""
    from pptx import Presentation
    try: return [(i, r.target_ref) for i, s in enumerate(Presentation(path).slides, 1) for r in s.part.rels.values() if r.is_external and r.reltype.endswith("/hyperlink") and LINK.match(r.target_ref or "")]
    except Exception: return []


def old_links(ws):
    """What their own deck links to: [(slide, address)], each address once."""
    og, seen = their_deck(ws) or {}, {}
    if not og.get("pdf") or not os.path.exists(og["pdf"]): return []
    src = S(ws, "uploads", og.get("name") or "")
    for n, u in [(i, l["url"]) for i, p in enumerate(links(og["pdf"]), 1) for l in p] + (pptx_links(src) if src.lower().endswith(".pptx") and os.path.exists(src) else []):
        seen.setdefault(same_link(u), (n, unwrap(u)))
    return sorted(seen.values())


def typed_links(pdf):
    """Addresses that are only words on the slide: [(slide, words)]. Emails, and anything with http or www."""
    import fitz
    out = []
    with fitz.open(pdf) as d:
        for i, pg in enumerate(d, 1):
            live = [fitz.Rect(l["from"]) for l in pg.get_links() if l["kind"] == fitz.LINK_URI]
            for w in pg.get_text("words"):
                t = w[4].strip("()<>,;:.\"'")
                if re.fullmatch(r"[\w.+-]+@[\w-]+(\.[\w-]+)+|(https?://|www\.)\S+\.\S+", t, re.I) and not any(r.intersects(fitz.Rect(w[:4])) for r in live): out.append((i, t))
    return out


def links_lost(ws, pdf, pptx):
    """Links from their own deck that this one doesn't have."""
    have = {same_link(l["url"]) for p in links(pdf) for l in p}; also = {same_link(u) for _, u in pptx_links(pptx)} if pptx else have
    left = {same_link(x["url"]) for x in rj(S(ws, "links-left.json"), []) or []}; bad = []
    for n, u in old_links(ws):
        k = same_link(u); gone = [w for w, s in (("PDF", have), ("PPTX", also)) if k not in s]
        if gone and k not in left: bad.append("their slide %d links to %s, and the new %s doesn't" % (n, u, " and ".join(gone)))
    return bad


# ---------- the pen on its own work ----------
def prints(pdf):
    """A fingerprint of every page, to tell which slides changed since they were marked."""
    import fitz, hashlib
    with fitz.open(pdf) as d: return [hashlib.md5(p.get_pixmap(matrix=fitz.Matrix(.5, .5)).samples).hexdigest() for p in d]


def own_marks(ws):
    """The agent's notes on its own draft. A note counts as fixed once its slide has changed."""
    r, dr = rj(S(ws, "review.json")), rj(S(ws, "draft.json"))
    if not r or not dr or not os.path.exists(dr["pdf"]): return None
    now = cached(("prints", dr["pdf"]), dr["pdf"], lambda: prints(dr["pdf"]))
    return {"last": r["last"], "slides": [{"n": s["n"], "notes": [dict(x, fixed=s["print"] != (now[s["n"] - 1] if s["n"] <= len(now) else None)) for x in s["notes"]], "done": s.get("done", [])} for s in r["slides"]]}


def squint_sheet(pdf, out):
    """Every slide small and out of focus. What still stands out is what a skimming investor sees first."""
    import fitz
    from PIL import Image, ImageFilter
    pics = []
    for pg in fitz.open(pdf):
        p = pg.get_pixmap(matrix=fitz.Matrix(520 / pg.rect.width, 520 / pg.rect.width))
        pics.append(Image.frombytes("RGB", (p.width, p.height), p.samples).filter(ImageFilter.GaussianBlur(3.2)))
    h = max(p.height for p in pics) + 12; sheet = Image.new("RGB", (532 * 4, h * -(-len(pics) // 4)), "white")
    for i, p in enumerate(pics): sheet.paste(p, (i % 4 * 532, i // 4 * h))
    sheet.save(out); return out


def mark_sheet(pdf, read, out):
    """Every slide with its marks on one picture, so the agent can check them without a browser."""
    import fitz
    from PIL import Image
    doc, pics = fitz.open(pdf), []
    for s in read.get("slides", []):
        pg = doc[s["n"] - 1]; W, H = pg.rect.width, pg.rect.height; r = W * .0165
        for x in s.get("notes", []):
            at = x.get("at")
            if not at: continue
            for l in at["lines"] if at["kind"] in ("underline", "strike") else [at["box"]]:
                q = fitz.Rect(l[0] * W, l[1] * H, (l[0] + l[2]) * W, (l[1] + l[3]) * H); y = q.y1 + 2 if at["kind"] == "underline" else q.y0 + q.height / 2
                for c2, w2 in ((1, 1, 1), W * .006), (PEN, W * .003):
                  if at["kind"] == "circle": pg.draw_oval(q + (-W * .01, -W * .01, W * .01, W * .01), color=c2, width=w2)
                  elif at["kind"] == "bracket": pg.draw_line((q.x1 + W * .01, q.y0), (q.x1 + W * .01, q.y1), color=c2, width=w2)
                  else: pg.draw_line((q.x0, y), (q.x1, y), color=c2, width=w2)
            c = fitz.Point(at["num"][0] * W, at["num"][1] * H)
            pg.draw_circle(c, r, color=(1, 1, 1), fill=PEN); pg.insert_text((c.x - r * .35, c.y + r * .45), str(at["no"]), fontsize=r * 1.3, color=(1, 1, 1))
        p = pg.get_pixmap(matrix=fitz.Matrix(760 / W, 760 / W)); pics.append(Image.frombytes("RGB", (p.width, p.height), p.samples))
    if not pics: return "none yet"
    h = max(p.height for p in pics) + 12; sheet = Image.new("RGB", (772 * 3, h * -(-len(pics) // 3)), "white")
    for i, p in enumerate(pics): sheet.paste(p, (i % 3 * 772, i // 3 * h))
    sheet.save(out); return out


NEED = ("Problem", "Solution", "Why now", "Market", "Traction", "Business model", "Go to market", "Competition", "Team", "Ask")   # studio.html has the same list
PARTS = ("Cover", "Product", "How it works", "Vision", "Contact", "Appendix") + NEED
LABEL = re.compile(r"(the |our )?(%s|overview|introduction|roadmap|customers|business|thank you|summary|financials|demo|round|raise)$" % "|".join(PARTS), re.I)


def keeps(ws):
    """What the read praised, by id: the founder was told it's good, so the new deck has to have it."""
    return {k["id"]: dict(k, slide=s["n"]) for s in (rj(S(ws, "read.json"), {}) or {}).get("slides", []) for k in s.get("keep") or [] if k.get("id")}


def plain(t): return re.sub(r"[^a-z0-9%$.]+", " ", str(t).lower().replace("\u2019", "").replace("'", "")).strip()


def words_lost(ws, pptx):
    """Praised things whose words are nowhere in the finished deck. The founder may have cut or reworded one on purpose; then it's theirs to lose."""
    k = keeps(ws); ap = rj(S(ws, "approved.json"), {}) or {}; gone = {**((rj(S(ws, "story.json"), {}) or {}).get("dropped") or {})}
    if not k or not pptx: return []
    home = {i: n for n, s in enumerate(ap.get("slides", []), 1) for i in s.get("keeps") or []}
    text = [" " + plain(" ".join([f["text"] for f in r["fields"]])) + " " for r in slide_fields(pptx)]; have = lambda t: any(" " + plain(t) + " " in x for x in text)
    touched = {m.get("slide") for m in messages(ws) if m.get("type") in ("change", "edit") and m.get("ts", 0) >= (rj(S(ws, "started.json"), {}) or {}).get("run", 0)}
    if None in touched: return []                          # they asked for something across the whole deck
    bad = []
    for i, x in k.items():
        if i in gone or i not in home or home[i] in touched: continue
        miss = [t for t in x.get("text") or [] if not have(t)]
        if miss: bad.append('slide %s: you told them "%s" is good, and the new deck lost %s. Put it back, at least as big as it was' % (home[i], x["what"], ", ".join('"%s"' % t for t in miss)))
    return bad


def check_story(story, ws):
    """A plan the founder can read at a glance, that accounts for every slide they brought."""
    n = lambda t: len((t or "").split()); bad, used, have, read = [], set(), set(), rj(S(ws, "read.json"), {}) or {}
    nums = {s["n"] for s in read.get("slides", [])}
    for i, s in enumerate(story["slides"], 1):
        w = "slide %d" % i
        if not (s.get("title") or "").strip(): bad.append(w + ": needs a title")
        if i == 1 and weak_line(s.get("title")): bad.append('%s: the cover line "%s" %s. See messaging.md, "What\'s the line?"' % (w, s.get("title"), weak_line(s.get("title"))))
        ps = s.get("part") or []; ps = [ps] if isinstance(ps, str) else ps
        if not ps or len(ps) > 2 or set(ps) - set(PARTS): bad.append(w + ': part says which slide this is, one (or a list of two) of ' + ", ".join(PARTS))
        have |= set(ps)
        if not set(ps) & {"Cover", "Contact"} and (LABEL.match((s.get("title") or "").strip()) or n(s.get("title")) < 3):
            bad.append('%s: "%s" is a label. The title says the point, as a short sentence, so the titles alone tell the story' % (w, s.get("title")))
        if n(s.get("title")) > 14: bad.append(w + ": title is over 14 words")
        if n(s.get("visual")) > 10: bad.append(w + ": visual is over 10 words")
        if n(s.get("open")) > 8: bad.append(w + ": open is over 8 words")
        if nums and set(s.get("from") or []) - nums: bad.append(w + ": from names a slide that isn't in their deck")
        used |= set(s.get("from") or [])
    main = [s for s in story["slides"] if "Appendix" not in ([s["part"]] if isinstance(s.get("part"), str) else s.get("part") or [])]
    if not rj(S(ws, "story.json")):                         # after that, how long it is is up to the founder
        if len(main) > 15: bad.append("%d slides. Aim for 12 counting the cover and the contact slide, never over 15. Merge the ones that make the same point and mark the rest \"part\": \"Appendix\"" % len(main))
        elif len(main) > 12 and n(story.get("longer")) < 6: bad.append('%d slides. Aim for 12 counting the cover and the contact slide. Move what can wait to the appendix, or say in "longer", one sentence to the founder, what the extra slides prove that no other slide does' % len(main))
    if n(story.get("longer")) > 35: bad.append("longer is over 35 words")
    if n(story.get("line")) > 80: bad.append("line is over 80 words")
    if not rj(S(ws, "story.json")):                         # decided before any title; after that the founder may have reworded it
        pit = story.get("pitch") or {}; miss = [k for k in ("type", "why", "stuck", "gets", "only", "proof", "doubt", "said") if n(pit.get(k)) < 3]
        if miss: bad.append('work out the pitch before the titles: "pitch" still needs %s (messaging.md)' % ", ".join(miss))
        elif n(pit["said"]) > 35: bad.append("pitch.said is over 35 words. A partner has to repeat it")
    if not rj(S(ws, "story.json")):
        k = keeps(ws); placed = {i for s in story["slides"] for i in s.get("keeps") or []}; gone = story.get("dropped") or {}
        if placed - set(k): bad.append("keeps names something the read didn't: " + ", ".join(sorted(placed - set(k))))
        for i in [i for i in k if i not in placed and not gone.get(i)]:
            bad.append('your read praised "%s" on their slide %s and the plan has no place for it. Add "%s" to the keeps of the slide that carries it, or say why it goes in "dropped": {"%s": "ten words at most, to the founder"}' % (k[i]["what"], k[i]["slide"], i, i))
    lost = sorted(s["n"] for s in read.get("slides", []) if s.get("call") != "Cut" and s["n"] not in used)
    if not rj(S(ws, "story.json")) and not any(s.get("contact") for s in story["slides"]):
        bad.append('the deck needs a contact slide after the ask, before any appendix: mark it "contact": true (styles.md, "The contact slide")')
    if have & {"Product", "How it works"}: have.add("Solution")
    gone = [p for p in NEED if p not in have and not (story.get("skipped") or {}).get(p)]
    if gone and not rj(S(ws, "story.json")):
        bad.append('no slide for %s. Investors look for every one. Add it, give a slide that truly covers it a second part, or say why not in "skipped": {"%s": "ten words at most, to the founder"}' % (", ".join(gone), gone[0]))
    if lost and not rj(S(ws, "story.json")):                # after that, the founder may have removed cards on purpose
        bad.append("slide %s of theirs goes nowhere, and you didn't call it Cut in the read" % ", ".join(map(str, lost)))
    return bad


def their_deck(ws):
    """Their deck's record. A workspace that was moved or copied uses its own PDF, not the one at the old path."""
    og = rj(S(ws, "original.json")); pdf = (og or {}).get("pdf")
    if pdf:
        here = S(ws, "original", os.path.basename(pdf))
        if os.path.exists(here): og["pdf"] = here
    return og


CALLS = ("Keep", "Trim", "Rework", "Redo", "Merge", "Split", "Move", "Cut")


PICKS = re.compile(r"\b(pick|choose|focus on|narrow (?:it )?(?:down )?to|commit to) (?:just |only )?(?:one|a single|a) (?:\w+ )?(customer|market|buyer|use case|segment|vertical|industry|niche|wedge|beachhead)|haven.t (?:chosen|picked) (?:a|one|your) |\byour (?:wedge|beachhead)\b", re.I)


def check_read(read, pages, so_far):
    """What would make the read hard to use. The page is only as good as this file."""
    n = lambda t: len((t or "").split()); bad = []
    for s in read.get("slides", []):
        w = "slide %s" % s.get("n")
        if s.get("call") not in CALLS: bad.append("%s: call must be one of %s" % (w, ", ".join(CALLS)))
        if len(s.get("notes", [])) > 8: bad.append("%s: more than eight notes. If that much is wrong, call it Redo and say what the new slide should do" % w)
        if s.get("call") == "Redo" and not any(not x.get("box") and not x.get("find") and not x.get("ask") for x in s.get("notes", [])):
            bad.append("%s: a Redo needs one note about the whole slide, with no box, find or ask, saying what the new one should do" % w)
        if s.get("skim") not in ("yes", "no"): bad.append('%s: skim must be "yes" or "no": after three seconds, can a stranger say what it is about?' % w)
        if s.get("skim") == "no" and not any(x.get("about") == "design" for x in s.get("notes", [])):
            bad.append('%s: it doesn\'t skim, so one note has to say why and what to change, with "about": "design"' % w)
        if not s.get("title") or not s.get("take"): bad.append("%s: needs its own title (your reaction) and a take (why)" % w)
        if n(s.get("title")) > 10: bad.append("%s: title is over 10 words" % w)
        said = re.sub(r'["\u201c][^"\u201d]*["\u201d]', "", " ".join([s.get("title") or "", s.get("take") or ""] + [(x.get("title") or "") + " " + (x.get("text") or "") for x in s.get("notes", [])]))
        if re.search(r"\b(I|I['\u2019](m|d|ll|ve)|my|me)\b", said): bad.append("%s: says I, me or my. It's 'we' and 'let's', or name the investor (reading.md, The voice)" % w)
        if n(s.get("take")) > 60: bad.append("%s: take is over 60 words" % w)
        ks = s.get("keep") or []
        if s.get("call") in ("Keep", "Move", "Split") and not ks: bad.append('%s: you like this one, so say what to carry over: "keep": [{"id": "%sa", "what": "The four comparisons", "text": ["exact words on the slide"]}]' % (w, s.get("n")))
        if any(not x.get("id") or not x.get("what") or n(x["what"]) > 8 for x in ks): bad.append("%s: each keep needs an id and a what of eight words or fewer" % w)
        for x in s.get("notes", []):
            if not x.get("title") or n(x["title"]) > 9: bad.append("%s: every note needs a title of nine words or fewer" % w)
            if n(x.get("text")) > 35: bad.append('%s: "%s" is over 35 words' % (w, x.get("title")))
    every = [read.get("verdict"), read.get("summary")] + [v for k in ("fixes", "missing", "slides") for x in read.get(k) or [] for v in [x.get("title"), x.get("detail"), x.get("take"), (x.get("ask") or {}).get("q")] + [t for z in x.get("notes") or [] for t in (z.get("title"), z.get("text"))]]
    for t in every:
        if t and PICKS.search(t): bad.append('"%s" chooses a market for them. That is their call: say what all their customers share, and treat each use as an example (playbook.md, "It\'s their story, not our strategy")' % t[:80])
    if so_far: return bad
    if not read.get("verdict") or n(read["verdict"]) > 9: bad.append("verdict: one blunt line, nine words or fewer")
    if n(read.get("summary")) > 50: bad.append("summary is over 50 words")
    if not 1 <= len(read.get("fixes", [])) <= 3: bad.append("fixes: one to three, ranked")
    if read.get("best") not in {s.get("n") for s in read.get("slides", [])}: bad.append("best: the number of their strongest slide")
    if len(read.get("missing", [])) > 3: bad.append("missing: three at most")
    d = read.get("design") or {}
    if not d.get("title") or n(d["title"]) > 9 or not d.get("detail") or n(d["detail"]) > 35:
        bad.append("design: how the whole deck looks to a stranger, a title of nine words or fewer and a detail of 35 or fewer")
    ids = [k.get("id") for s in read.get("slides", []) for k in s.get("keep") or []]
    if len(ids) != len(set(ids)): bad.append("two keeps share an id")
    left = set(range(1, pages + 1)) - {s.get("n") for s in read.get("slides", [])}
    if left: bad.append("no call yet for slide " + ", ".join(map(str, sorted(left))))
    asks = [a for a in [x.get("ask") for s in read.get("slides", []) for x in s.get("notes", [])] + [m.get("ask") for m in read.get("missing", [])] if a]
    if any(not a.get("id") or not a.get("q") for a in asks) or len({a.get("id") for a in asks}) != len(asks):
        bad.append("every ask needs its own id and a q")
    if len(asks) > 6: bad.append("%d asks; keep the six that change the deck most" % len(asks))
    return bad


def text_shapes(shapes):
    for sh in shapes:
        if sh.shape_type == 6:  # group
            yield from text_shapes(sh.shapes)
        elif getattr(sh, "has_text_frame", False) and sh.text_frame.text.strip():
            yield sh


LEFT = re.compile(r"^\s*to add\b|\bto add:|, to confirm\b|\bto confirm with\b|\bto be confirmed\b|\bconfirm with the founders?\b|\bstill (open:|to come)|\b(tbd|tbc|lorem ipsum)\b|\[[A-Za-z][^\]]*\]", re.I | re.M)


CREDIT = re.compile(r"^\s*(photos?|photography|pictures?|images?)( credits?)?( by\b|\s*:|\s*\u00a9| courtesy)|\bCC[ -]BY\b|\bvia (unsplash|pexels|wikimedia)\b", re.I | re.M)


def small_som(ws, pptx):
    """A SOM under $50M, which is nearly always the sales plan and not the market. Fine when market.md says why it's small."""
    from pptx import Presentation
    f = os.path.join(ws, "market.md")
    if os.path.exists(f) and re.search(r"^\W*small because\W*\s*\S", open(f).read(), re.I | re.M): return []
    money = re.compile(r"\$\s?([\d,.]*\d)\s*(k|m|b|t|thousand|million|billion|trillion)?\b", re.I); times = {"k": 1e3, "m": 1e6, "b": 1e9, "t": 1e12}
    def most(t):
        v = [float(a.replace(",", "")) * times.get(u[:1].lower(), 1) for a, u in money.findall(t)]
        v = [x for x in v if x >= 1e5]                         # a price isn't a market
        return max(v) if v else None
    for n, s in enumerate(Presentation(pptx).slides, 1):
        sh = [x for x in s.shapes if x.has_text_frame and x.text_frame.text.strip()]
        for x in [x for x in sh if re.search(r"\bSOM\b", x.text_frame.text)]:
            v = most(x.text_frame.text[x.text_frame.text.index("SOM"):])
            if v is None:
                far = lambda o: abs(o.left + o.width / 2 - x.left - x.width / 2) + abs(o.top + o.height / 2 - x.top - x.height / 2)
                near = sorted([o for o in sh if o is not x and most(o.text_frame.text)], key=far)
                v = most(near[0].text_frame.text) if near else None
            if v is not None and v < 5e7: return ["slide %d: the SOM is $%s million" % (n, ("%.1f" % (v / 1e6)).rstrip("0").rstrip("."))]
    return []


def credits_on(pptx):
    """Photo credits on the slides themselves. Nobody reads them and they pull the eye."""
    from pptx import Presentation
    return ["slide %d: %s" % (i, " ".join(sh.text_frame.text.split())[:90]) for i, s in enumerate(Presentation(pptx).slides, 1) for sh in text_shapes(s.shapes) if CREDIT.search(sh.text_frame.text)]


def plates(pptx):
    """Logos sitting on a little white box because nobody cut them out."""
    from pptx import Presentation
    p = Presentation(pptx); area = p.slide_width * p.slide_height; out = []
    def flat(shapes):
        for sh in shapes:
            if sh.shape_type == 6: yield from flat(sh.shapes)
            else: yield sh
    for i, s in enumerate(p.slides, 1):
        all9 = list(flat(s.shapes)); white = []
        for sh in all9:
            try: c = sh.fill.fore_color.rgb if sh.shape_type == 1 and sh.fill.type == 1 else None
            except (AttributeError, TypeError): c = None
            if c and min(c) > 235 and sh.width * sh.height < area * .05 and not (sh.has_text_frame and sh.text_frame.text.strip()): white.append(sh)
        for pic in all9:
            if pic.shape_type != 13: continue
            for w in white:
                if w.left <= pic.left and w.top <= pic.top and pic.left + pic.width <= w.left + w.width and pic.top + pic.height <= w.top + w.height and pic.width * pic.height > w.width * w.height * .15:
                    out.append("slide %d: %s" % (i, pic.name)); break
    return out


def leftovers(pptx):
    """Reminders to the founder that got onto a slide or into its notes. They'd go out with the file, so they belong in --todo."""
    from pptx import Presentation
    out = []
    for i, s in enumerate(Presentation(pptx).slides, 1):
        says = [sh.text_frame.text for sh in text_shapes(s.shapes)] + ([s.notes_slide.notes_text_frame.text] if s.has_notes_slide else [])
        out += ["slide %d: %s" % (i, " ".join(t.split())[:90]) for t in says if LEFT.search(t)]
    return out


def slide_fields(pptx):
    from pptx import Presentation
    rows = []
    prs = Presentation(pptx); SW, SH = prs.slide_width, prs.slide_height
    top_ids = None
    for s in prs.slides:
        top_ids = {sh.shape_id for sh in s.shapes}
        title = s.shapes.title
        fields = []
        for sh in text_shapes(s.shapes):
            t = sh.text_frame.text.strip()
            if sh.name.startswith("Page number") or re.fullmatch(r"\d{1,2}", t):
                continue
            box = None
            if sh.shape_id in top_ids and sh.width:
                box = [sh.left / SW, sh.top / SH, sh.width / SW, sh.height / SH]
            fields.append({"id": sh.shape_id, "text": sh.text_frame.text, "box": box,
                           "title": title is not None and sh.shape_id == title.shape_id})
        notes = s.notes_slide.notes_text_frame.text if s.has_notes_slide else ""
        things = []                                      # pictures, charts and shapes they can point at. A full-slide picture is the slide itself
        for sh in s.shapes:
            if not sh.width or not sh.height or getattr(sh, "has_text_frame", False) and sh.text_frame.text.strip(): continue
            w, h = sh.width / SW, sh.height / SH; kind = "chart" if getattr(sh, "has_chart", False) else "table" if getattr(sh, "has_table", False) else {13: "picture", 6: "drawing", 1: "shape", 5: "shape"}.get(sh.shape_type)
            if not kind or w * h > .8 or w < .03 or h < .03 or kind == "shape" and w * h < .02: continue
            alt = (sh._element.xpath(".//p:cNvPr")[0].get("descr") or "").strip()
            things.append({"id": sh.shape_id, "kind": "logo" if "logo" in (sh.name + " " + alt[:40]).lower() and w * h < .06 else kind, "name": alt[:120], "box": [sh.left / SW, sh.top / SH, w, h]})
        rows.append({"title": re.sub(r"\s+", " ", title.text_frame.text).strip() if title is not None else "",
                     "fields": fields, "things": things, "notes": notes})
    return rows


def set_text(tf, text):
    """Replace a text frame's text, keeping each paragraph's first-run formatting."""
    import copy
    lines = text.split("\n")
    paras = list(tf.paragraphs)
    while len(paras) < len(lines):
        new = copy.deepcopy(paras[-1]._p); paras[-1]._p.addnext(new)
        paras = list(tf.paragraphs)
    for p, line in zip(paras, lines):
        runs = p.runs
        if not runs:
            p.text = line; continue
        runs[0].text = line
        for r in runs[1:]:
            r._r.getparent().remove(r._r)
    for p in paras[len(lines):]:
        p._p.getparent().remove(p._p)


def titles_of(pptx):
    try: return [r["title"] for r in slide_fields(pptx)]
    except Exception: return []


def keep_first(ws):
    """The deck as it stands becomes version 1 of its history, if nothing has been kept yet."""
    d = rj(S(ws, "deck.json"))
    if d and os.path.exists(d["pdf"]) and not history.entries(ws):
        history.save(ws, titles_of(d.get("pptx")) if d.get("pptx") else [], "First version")


def kit_render(pptx, out):
    sys.path.insert(0, KIT)
    from pptx_kit import render
    render(pptx, out)


def problems(pdf, only=None):
    """What the design checks say about a rendered deck, as {(slide, kind): line}."""
    sys.path.insert(0, KIT)
    import pptx_kit as K
    out = {}
    for x in K.pdf_check(pdf) + K.empty_space(pdf, .2) + K.narrow_text(pdf) + K.readability(pdf)[0]:
        n, kind, why = (str(x).split("\t") + ["", ""])[:3]
        if n.isdigit() and (not only or int(n) in only): out.setdefault((int(n), kind), why)
    return out


def shown_on(pptx):
    """For each slide, how much of it is something to look at: pictures and charts, leaving out the logo and full-slide backgrounds."""
    from pptx import Presentation
    p = Presentation(pptx); area = p.slide_width * p.slide_height; out = []
    for s in p.slides:
        big = [sh.width * sh.height / area for sh in s.shapes if sh.width and (sh.shape_type == 13 or getattr(sh, "has_chart", False) and sh.has_chart) and "logo" not in sh.name.lower()]
        out.append(sum(min(x, 1) for x in big if x > .01))
    return out


def moved_on(ws, pdf):
    """Which slides of a new PDF differ from the deck on the page, as {slide: the same slide today}."""
    h = history.entries(ws)
    if not h: return {}
    now, was = history._pages(pdf), h[-1]["pages"]; ids = [p[1] for p in was]
    return {i + 1: (i + 1 if i < len(was) else None) for i, p in enumerate(now) if p[1] not in ids}


def compare(ws, pdf, pptx):
    """Every changed slide next to the one it replaces, with its neighbours, plus what got worse. Publishing a change needs this first."""
    from PIL import Image, ImageDraw
    import fitz, hashlib
    d = rj(S(ws, "deck.json")); new, old = fitz.open(pdf), fitz.open(d["pdf"]) if not os.path.samefile(pdf, d["pdf"]) else fitz.open(os.path.join(S(ws, "history"), str(history.entries(ws)[-1]["v"]), "deck.pdf"))
    diff = moved_on(ws, pdf); pic = lambda doc, n, w: (lambda m: Image.frombytes("RGB", (m.width, m.height), m.samples))(doc[n - 1].get_pixmap(matrix=fitz.Matrix(w / doc[n - 1].rect.width, w / doc[n - 1].rect.width)))
    rows = []
    for n, o in diff.items():
        cells = [("Slide %d before" % n, pic(old, o, 900) if o and o <= len(old) else None), ("Slide %d now" % n, pic(new, n, 900))] + [("Slide %d" % k, pic(new, k, 440)) for k in (n - 1, n + 1) if 0 < k <= len(new)]
        H = cells[1][1].height; im = Image.new("RGB", (900 * 2 + 440 + 60, H + 40), "white"); dr = ImageDraw.Draw(im); y = 34
        for i, (t, c) in enumerate(cells):
            x = 10 + i * 920 if i < 2 else 1850; yy = 34 if i < 2 else y; dr.text((x, yy - 18), t, fill="black")
            if c: im.paste(c, (x, yy))
            if i > 1: y += c.height + 24
        rows.append(im)
    out = S(ws, "compare.png")
    if rows:
        sheet = Image.new("RGB", (rows[0].width, sum(r.height for r in rows)), "white"); y = 0
        for r in rows: sheet.paste(r, (0, y)); y += r.height
        sheet.save(out)
    wj(S(ws, "compare.json"), {"pdf": hashlib.md5(open(pdf, "rb").read()).hexdigest()})
    return out, worse(ws, pdf, pptx, diff, old.name)


def worse(ws, pdf, pptx, diff, was_pdf):
    """Problems a change brought in. A quick fix has to clear the same bar as the first build."""
    if not diff: return []
    new, old = problems(pdf, set(diff)), problems(was_pdf); bad = ["slide %d: %s (%s)" % (n, why, k.lower()) for (n, k), why in new.items() if (diff[n], k) not in old]
    d = rj(S(ws, "deck.json"))
    prior = os.path.join(S(ws, "history"), str(history.entries(ws)[-1]["v"]), "deck.pptx")
    if pptx and os.path.exists(prior):
        a, b = shown_on(prior), shown_on(pptx); words = {m["slide"]: m["text"] for m in inbox_state(ws)[1]}
        for n, o in diff.items():
            if o and o <= len(a) and a[o - 1] > .06 and b[n - 1] < .03 and not re.search(r"(no|without|remove|lose|drop|delete|cut|fewer|less)\b.*\b(picture|photo|image|chart|graph)", words.get(n, ""), re.I):
                bad.append("slide %d: it had a picture or chart and now it's only words and boxes. Show something real" % n)
    return bad


def relink(sh, old, new):
    """They typed a new email or website over the old one: the link behind the words goes to the new one too."""
    addr = lambda t: re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+|(?:https?://)?(?:[\w-]+\.)+[a-z]{2,}(?:/\S*)?", t, re.I)
    a, b = addr(old), addr(new)
    if len(a) != 1 or len(b) != 1 or a == b: return
    bare = lambda u: re.sub(r"^(mailto:|https?://)(www\.)?", "", u or "", flags=re.I).rstrip("/").lower()
    url = "mailto:" + b[0] if "@" in b[0] else b[0] if "://" in b[0] else "https://" + b[0]
    for h in [r.hyperlink for p in sh.text_frame.paragraphs for r in p.runs] + ([sh.click_action.hyperlink] if hasattr(sh, "click_action") else []):
        if h.address and bare(h.address) == bare(a[0]): h.address = url


def apply_edit(ws, n, fields, notes):
    from pptx import Presentation
    keep_first(ws)
    d = rj(S(ws, "deck.json"))
    prs = Presentation(d["pptx"]); s = prs.slides[n - 1]
    before = {}
    for sh in text_shapes(s.shapes):
        if str(sh.shape_id) in fields and sh.text_frame.text != fields[str(sh.shape_id)]:
            before[sh.shape_id] = sh.text_frame.text
            set_text(sh.text_frame, fields[str(sh.shape_id)])
            relink(sh, before[sh.shape_id], fields[str(sh.shape_id)])
    if notes is not None:
        s.notes_slide.notes_text_frame.text = notes
    prs.save(d["pptx"])
    tmp = S(ws, "render-tmp")
    kit_render(d["pptx"], tmp)
    pdf = os.path.join(tmp, os.path.splitext(os.path.basename(d["pptx"]))[0] + ".pdf")
    longer = {k: len(b) / max(1, len(fields[str(k)])) for k, b in before.items() if len(fields[str(k)]) > 1.1 * len(b)}
    if longer:                                           # more words than there were: if they no longer fit, the type steps down once
        hit = lambda p: {k for k in problems(p, {n}) if k[1] not in ("DENSE", "WORDS", "SIZES")}
        if hit(pdf) - hit(d["pdf"]):
            for sh in text_shapes(s.shapes):
                if sh.shape_id in longer:
                    k = max(.6, longer[sh.shape_id] ** .5)
                    for r in [r for q in sh.text_frame.paragraphs for r in q.runs if r.font.size]: r.font.size = int(r.font.size * k)
            prs.save(d["pptx"]); kit_render(d["pptx"], tmp)
    shutil.copy(pdf, d["pdf"]); shutil.rmtree(tmp, ignore_errors=True)
    cut = lambda t: re.sub(r"\s+", " ", t).strip()[:60]
    said = "; ".join('You changed “%s” to “%s”' % (cut(b), cut(fields[str(k)])) for k, b in before.items()) or "You changed the speaker notes"
    history.save(ws, titles_of(d["pptx"]), said, "you", {str(n): said}, edit=n)
    post(ws, {"type": "edit", "slide": n, "before": before,
              "after": {k: fields[str(k)] for k in before}, "notes": notes})


# ---------- state for the page ----------
def file_url(ws, path):
    return "/f/" + quote(os.path.relpath(os.path.realpath(path), os.path.realpath(ws)))


def thumb(ws, name):
    f = S(ws, "uploads", name); ext = name.rsplit(".", 1)[-1].lower()
    if ext in ("png", "jpg", "jpeg", "webp", "gif", "svg"):
        return file_url(ws, f)
    if ext == "pdf":
        out = S(ws, "render", "uploads", name + ".jpg")
        if not os.path.exists(out):
            try:
                import fitz
                os.makedirs(os.path.dirname(out), exist_ok=True)
                pg = fitz.open(f)[0]; z = 480 / pg.rect.width
                pg.get_pixmap(matrix=fitz.Matrix(z, z)).save(out, jpg_quality=85)
            except Exception:
                return None
        return file_url(ws, out)
    return None


def messages(ws):
    try:
        with open(S(ws, "inbox.jsonl")) as f: return [json.loads(x) for x in f if x.strip()]
    except (OSError, ValueError): return []


def last_time(ws, keep, since):
    """What the new run has to beat: the last deck, and everything the founder asked for while it was made."""
    asked = []
    for m in messages(ws):
        if m.get("ts", 0) < since: continue
        if m.get("type") == "change": asked.append({"slide": m.get("slide"), "text": m.get("text")})
        elif m.get("type") in ("plan-note", "look-note") and m.get("note"): asked.append({"about": "plan" if m["type"] == "plan-note" else "style", "text": m["note"]})
        elif m.get("type") == "reply": asked += [{"about": "read", "text": x["text"]} for x in m.get("pushback", []) if x.get("text")]
    pics = os.path.join(keep, "render", "deck")
    if not asked and not os.path.isdir(pics): return None
    return {"slides": pics if os.path.isdir(pics) else None, "asked": asked}


def alike(a, b):
    """1.0 when two slide pictures have the same composition, lower as they differ."""
    from PIL import Image
    v = []
    for im in (a, b):
        p = list(im.convert("L").resize((48, 27), Image.BILINEAR).getdata()); m = sum(p) / len(p); v.append([x - m for x in p])
    d = math.sqrt(sum(x * x for x in v[0]) * sum(x * x for x in v[1]))
    return sum(x * y for x, y in zip(*v)) / d if d > 1e-6 else 1.0


def flat(pdf):
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "assets"))
    from pptx_kit import flat_deck
    return ["%s: %s" % ("the deck" if n == "0" else "slide " + n, why) for n, _, why in (x.split("\t") for x in flat_deck(pdf))]


def stamps(pptx):
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "assets"))
    from pptx_kit import small_pictures
    return ["slide %s: %s" % (n, why) for n, _, why in (x.split("\t") for x in small_pictures(pptx))]


def same_again(ws, pdf, asked):
    """Slides they asked to change that came back the same, and slides of a new run that repeat the last one."""
    import fitz
    from PIL import Image, ImageChops, ImageStat
    doc, old = fitz.open(pdf), S(ws, "render", "deck"); bad = []
    pg = lambda i: (lambda p: Image.frombytes("RGB", (p.width, p.height), p.samples))(doc[i].get_pixmap(matrix=fitz.Matrix(640 / doc[i].rect.width, 640 / doc[i].rect.width)))
    if os.path.exists(S(ws, "deck.json")):
        for m in asked:
            n = int(m.get("slide") or 0); f = os.path.join(old, "slide-%02d.jpg" % n)
            if not 0 < n <= len(doc) or not os.path.exists(f): continue
            new = pg(n - 1); was = Image.open(f).convert("RGB").resize(new.size)
            if m.get("redo"):
                if alike(new, was) > .85: bad.append("slide %d: they asked for a different design and this is nearly the same one. Start from another idea: a different thing to show, in a different place" % n)
            elif not ImageStat.Stat(ImageChops.difference(new, was).convert("L").point(lambda x: 255 if x > 40 else 0)).sum[0]:
                bad.append('slide %d: they asked "%s" and nothing on it changed' % (n, m.get("text", "")[:80]))
    else:
        pics = ((rj(S(ws, "started.json"), {}) or {}).get("before") or {}).get("slides")
        was = [(f, Image.open(os.path.join(pics, f))) for f in sorted(os.listdir(pics))] if pics and os.path.isdir(pics) else []
        for i in range(len(doc)):
            if i + 1 in as_is.slides(ws): continue              # it's meant to look like theirs, so it looks like last time's too
            new = pg(i); hit = next((f for f, im in was if alike(new, im) > .93), None)
            if hit: bad.append("slide %d is nearly the same picture as %s from the last run. Start that one from a new idea" % (i + 1, os.path.join(pics, hit)))
    return bad


def chat(ws):
    """Both sides of the conversation about each slide of the finished deck, oldest first."""
    since = (rj(S(ws, "started.json"), {}) or {}).get("run", 0)
    done, out = talk.results(ws), []
    for m in messages(ws):
        if m.get("type") != "change": continue
        ans = not m.get("q") or talk.kind(m, done) == "change"           # a question typed where an answer goes: theirs gets a reply, mine stays open
        out.append({"slide": m.get("slide"), "you": True, "text": m.get("text", ""), "about": m.get("about") if ans else None, "q": m.get("q", False) and ans, "ts": m.get("ts", 0)})
    out += [dict(x) for x in rj(S(ws, "chat.json"), []) or []]
    return sorted([x for x in out if x["ts"] >= since], key=lambda x: x["ts"])


def asks(d, fields):
    """My open questions for the founder by slide, each with a pen mark on the words it's about. A question is a sentence, or
    {"q", "find" or "box"}; one that isn't about anything on the slide marks the title."""
    out = {}
    for n, l in (d.get("todo") or {}).items():
        for t in [l] if isinstance(l, (str, dict)) else l:
            t = {"q": t} if isinstance(t, str) else t
            if not str(n).isdigit() or not t.get("q"): continue
            note = {"title": t["q"], **({"box": t["box"]} if t.get("box") else {"find": t["find"]} if t.get("find") else {})}; title = (fields[int(n) - 1] if int(n) <= len(fields) else {}).get("title")
            for k in (note, {"title": t["q"], "find": title}):
                if not (k.get("find") or k.get("box")): continue
                try: place_marks(d["pdf"], {"slides": [{"n": int(n), "notes": [k]}]})
                except Exception: continue
                if k.get("at"): note = k; break
            out.setdefault(int(n), []).append({"q": t["q"], **({"at": note["at"]} if note.get("at") else {})})
    return out


def outcomes(ws): return rj(S(ws, "outcomes.json"), []) or []


def decided(ws, rows):
    """What I did with each answer: changed the slide, or left it. Every answer ends up with one."""
    open_ = [(m["slide"], m.get("about")) for m in inbox_state(ws)[1] if m.get("about")]; bad = []; now = []
    for r in rows if isinstance(rows, list) else [rows]:
        w = "slide %s, \"%s\"" % (r.get("slide"), str(r.get("q"))[:50])
        if (r.get("slide"), r.get("q")) not in open_: bad.append(w + ": no answer is waiting for that question. Copy `slide` and `about` exactly as the inbox gave them")
        if r.get("did") not in ("changed", "left"): bad.append(w + ': did must be "changed" or "left"')
        if not r.get("why") or len(str(r["why"]).split()) > 25: bad.append(w + ": why is one plain sentence to the founder, 25 words at most")
        now.append({"slide": r.get("slide"), "q": r.get("q"), "did": r.get("did"), "why": r.get("why"), "ts": time.time()})
    if bad: return bad
    keys = {(x["slide"], x["q"]) for x in now}
    with LOCK: wj(S(ws, "outcomes.json"), [x for x in outcomes(ws) if (x["slide"], x["q"]) not in keys] + now)
    return []


def say(ws, said):
    with LOCK: wj(S(ws, "chat.json"), (rj(S(ws, "chat.json"), []) or []) + [{"slide": None if n == "deck" else int(n), "text": t, "ts": time.time()} for n, t in said.items()])


def quick(ws, m):
    """Read one message and, if it's only talk, answer it now. The full agent never has to start for it."""
    try: kind, reply = talk.ask(ws, about_slide(ws, m))
    except Exception: kind, reply = "change", ""
    with LOCK:
        done = talk.results(ws)
        if time.time() - m["ts"] > talk.LIMIT: kind = "change"           # too late, the full agent has it by now
        if kind == "talk": wj(S(ws, "chat.json"), (rj(S(ws, "chat.json"), []) or []) + [{"slide": m["slide"], "text": reply, "ts": time.time(), "quick": True}])
        done[str(m["ts"])] = {"kind": kind, "reply": reply}; wj(S(ws, "talk.json"), done)


def about_slide(ws, m):
    """What the quick reply may know: the deck's words, this slide in full, where its facts came from, and what was said so far."""
    n, d = int(m["slide"] or 0), rj(S(ws, "deck.json"), {}) or {}; f = slide_fields(d["pptx"]) if d.get("pptx") else []
    me = f[n - 1] if 0 < n <= len(f) else {"title": "", "fields": [], "notes": ""}
    plan = ((rj(S(ws, "approved.json"), {}) or {}).get("slides") or (rj(S(ws, "story.json"), {}) or {}).get("slides") or [])
    copy = ""
    if os.path.exists(os.path.join(ws, "deck.md")):
        with open(os.path.join(ws, "deck.md"), errors="replace") as h: copy = h.read()
        part = [copy] if not n else re.split(r"(?im)^(?=\W*slide\s+\d+\b)", copy); copy = copy[:9000] if not n else next((x for x in part if re.match(r"(?i)\W*slide\s+%d\b" % n, x)), "")[:3000]
    then = [x for x in chat(ws) if (x["slide"] or 0) == n and x["ts"] < m["ts"]][-8:]
    st = rj(S(ws, "status.json"), {}) or {}; busy = [p for p in inbox_state(ws)[1] if not p.get("sorting")]
    rows = ["THE DECK\n" + "\n".join("%d. %s" % (i, x["title"]) for i, x in enumerate(f, 1)),
            "SLIDE %d, EVERYTHING ON IT\n" % n + "\n".join(x["text"] for x in me["fields"]) if n else "They're looking at all the slides together, so this is about the whole deck.", "ITS SPEAKER NOTES\n" + (me["notes"] or "none") if n else "",
            "MY OWN NOTES ON IT, WITH SOURCES\n" + copy if copy else "", "THE PLAN FOR IT\n" + json.dumps(plan[n - 1]) if 0 < n <= len(plan) else "",
            "WHAT I CHANGED\n" + "\n".join(e["why"] for e in history.entries(ws)[-8:]) if not n else "WHAT I CHANGED ON IT\n" + "\n".join(e["slides"][str(e["ids"][n - 1])]["why"] or e["why"] for e in history.entries(ws)[-8:] if n <= len(e["ids"]) and str(e["ids"][n - 1]) in e["slides"]),
            "HAPPENING NOW\n" + (st.get("text", "") + ". Changes I'm still making: " + "; ".join("%s: %s" % ("slide %s" % p["slide"] if p["slide"] else "the whole deck", p["text"]) for p in busy) if busy else "No changes are being made."),
            "SAID SO FAR\n" + "\n".join(("Founder: " if x.get("you") else "You: ") + x["text"] for x in then) if then else "",
            "THEY POINTED AT: " + m["about"] + (" (%s)" % m["spot"]["name"] if (m.get("spot") or {}).get("name") else "") if m.get("about") and not m.get("q") else "", "YOU HAD ASKED THEM: " + m["about"] if m.get("q") else ""]
    return "\n\n".join(x for x in rows if x)[:24000] + "\n\nTHE FOUNDER JUST WROTE\n" + m["text"][:2000]


def inbox_state(ws):
    """(seconds the oldest unanswered step has been waiting, or None; change requests not in a deck yet)."""
    d = rj(S(ws, "deck.json"), {}) or {}; done, still, said = d.get("at", 0), d.get("still") or [], talk.results(ws)
    try:
        with open(S(ws, "inbox.cursor")) as f:
            cur = int(f.read() or 0)
    except (OSError, ValueError):
        cur = 0
    waiting, pending, pos = None, [], 0
    told, run = {}, (rj(S(ws, "started.json"), {}) or {}).get("run", 0)
    left = {(x["slide"], x["q"]): x["ts"] for x in outcomes(ws) if x["did"] == "left"}
    for x in [x for x in rj(S(ws, "chat.json"), []) or [] if not x.get("quick")]: told[x["slide"]] = max(told.get(x["slide"], 0), x["ts"])
    try:
        with open(S(ws, "inbox.jsonl"), "rb") as f:
            for line in f:
                pos += len(line)
                m = json.loads(line)
                unread = pos > cur
                if unread and m.get("type") in GATES and waiting is None:
                    waiting = int(time.time() - m.get("ts", time.time()))
                if m.get("type") == "change" and m.get("ts", 0) >= run and (unread or m.get("ts", 0) > done or m.get("ts") in still) and talk.kind(m, said) != "talk" and told.get(m.get("slide"), 0) < m.get("ts", 0) and left.get((m.get("slide"), m.get("about")), 0) < m.get("ts", 0):
                    pending.append({"slide": m.get("slide"), "text": m.get("text"), "about": m.get("about") if m.get("q") else None, "redo": m.get("redo"), "seen": not unread, "ts": m.get("ts", 0), **({"sorting": True} if talk.kind(m, said) == "sorting" else {})})
    except (OSError, ValueError):
        pass
    return waiting, pending


def cached(key, path, fn):
    """Re-read a file only when it changes; the page polls every couple of seconds."""
    m = os.path.getmtime(path)
    if _CACHE.get(key, (None,))[0] != m:
        _CACHE[key] = (m, fn())
    return _CACHE[key][1]


def ratio_of(pdf):
    import fitz
    def look():
        with fitz.open(pdf) as x: return round(x[0].rect.width / x[0].rect.height, 4)
    return cached("ratio", pdf, look)


def guide(pdf):
    """A style's real colors and typefaces, read out of its own slides, for when the agent didn't write them down."""
    import fitz
    area, fonts = {}, {}; doc = fitz.open(pdf)
    for pg in list(doc)[:3]:
        whole = pg.rect.width * pg.rect.height
        for d in pg.get_drawings():
            if d.get("fill"): c = "#%02x%02x%02x" % tuple(round(v * 255) for v in d["fill"][:3]); area[c] = area.get(c, 0) + min(1, abs(d["rect"].width * d["rect"].height) / whole)
        for b in pg.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                for s in l["spans"]:
                    c = "#%06x" % s["color"]; area[c] = area.get(c, 0) + abs((s["bbox"][2] - s["bbox"][0]) * (s["bbox"][3] - s["bbox"][1])) / whole
                    n = re.sub(r"^[A-Z]{6}\+", "", s["font"]); n = re.sub(r"[-,]?(Bold|Italic|Oblique|Regular|Medium|Semi[Bb]old|Light|Black|Roman|MT|PS)+.*$", "", n)
                    n = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", n).strip(" -"); fonts[n] = fonts.get(n, 0) + len(s["text"])
    far = lambda a, b: sum(abs(int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) for i in (1, 3, 5)) > 40
    pick = []
    for c in sorted(area, key=area.get, reverse=True):
        if all(far(c, p) for p in pick): pick.append(c)
    return {"colors": [{"hex": c} for c in pick[:5]], "fonts": [{"name": n} for n in sorted(fonts, key=fonts.get, reverse=True)[:2] if n]}


LAYOUTS = ("editorial", "desk", "poster", "cinematic", "product", "sheet")
DULL = re.compile(r"^(an?|the|our|your) ([\w-]+ ){0,3}(ai|model|platform|solution|tool|software|app|company|system)\b|\b(than most|powered by|ai-powered|next.gen|revolution|the future of|reimagin|seamless|unlock|empower|supercharg)", re.I)


def weak_line(t):
    """Why a cover line won't be remembered, or nothing."""
    n = len((t or "").split())
    if not n: return "has no words"
    if n > 10: return "is %d words, so it's an explanation. Keep the one idea and let the small line under it carry the rest" % n
    if DULL.search(t.strip()): return "describes a category, so it's forgotten by slide 2"


def covers(path):
    """How much of the slide a background picture fills, 0 to 1. See-through parts don't count."""
    from PIL import Image
    im = Image.open(path)
    if "A" not in im.getbands() and "transparency" not in im.info: return 1.0
    a = im.convert("RGBA").getchannel("A").resize((160, 90)); return sum(a.histogram()[26:]) / 14400


def photo(path):
    """Is this background made of photos, rather than color and shapes? Photos have many more colors."""
    from PIL import Image
    im = Image.open(path).convert("RGBA").resize((320, 180)); flat = Image.new("RGBA", im.size, "#ffffff"); flat.alpha_composite(im)
    return len({tuple(c // 24 for c in q) for q in flat.convert("RGB").getdata()}) > 120


def check_options(spec, base, ws, so_far=False):
    """Slide styles first; covers and endings can follow in a later call."""
    bad = []; st = spec.get("styles") or []; cov, end = spec.get("covers"), spec.get("endings")
    here = lambda p: bool(p) and os.path.exists(os.path.join(base, p))
    hexes = re.compile(r"#[0-9a-fA-F]{6}$")
    def lum(h):
        v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    if len(st) < 6 and not so_far: bad.append("styles has %d. They choose from six: A is the look they have now, cleaned up, and B to F are new. SKILL.md step 4 has the format" % len(st))
    if st and not st[0].get("current"): bad.append('style A is the look they have now, cleaned up. Put it first and mark it "current": true')
    if not so_far and not (here(spec.get("logo")) or here(spec.get("logo_light"))): bad.append('"logo" and "logo_light" are picture files of their logo, for light and for dark grounds. At least one has to exist')
    if len({s.get("layout") for s in st}) < min(4, len(st)) and not so_far: bad.append("use at least four different layouts across the six")
    for s in st:
        w = '"%s"' % s.get("name"); c = {x.get("role"): x.get("hex", "") for x in s.get("colors") or []}
        if not s.get("why"): bad.append("%s: say in one line why it fits them" % w)
        if s.get("layout") not in LAYOUTS: bad.append("%s: layout is one of %s" % (w, ", ".join(LAYOUTS)))
        if any(not hexes.match(x.get("hex", "")) for x in s.get("colors") or []) or not all(hexes.match(c.get(r, "")) for r in ("ground", "ink", "accent", "panel")):
            bad.append('%s: colors needs one each with "role" ground, ink, accent and panel, as {"hex": "#rrggbb", "name", "role"}' % w)
        else:
            a, b = sorted((lum(c["ground"]), lum(c["ink"])))
            if (b + .05) / (a + .05) < 7: bad.append("%s: the words (ink) don't stand out enough from the ground" % w)
        if not 1 <= len(s.get("fonts") or []) <= 2 or any(not f.get("name") for f in s.get("fonts") or []): bad.append('%s: fonts needs one or two, titles first, as {"name"}' % w)
        for k in ("backgrounds", "pictures", "charts"):
            if not (s.get(k) or {}).get("about"): bad.append("%s: %s.about says in one line how it looks" % (w, k))
        miss = [p for p in (s.get("backgrounds") or {}).get("images") or [] if p and not here(p)] + [p for p in [(s.get("pictures") or {}).get("image")] if not here(p)]
        if miss and not so_far: bad.append("%s: no picture at %s" % (w, ", ".join(str(m) for m in miss)))
        bg = (s.get("backgrounds") or {}).get("images") or []
        for p in {p for p in bg if here(p)}:
            n = sum(bg[k % len(bg)] == p for k in range(5))
            if n > 2 and covers(os.path.join(base, p)) > .25: bad.append("%s: %s is behind %d of the five sample slides. Two at most: list five entries in backgrounds.images, one per slide, with null for a calm one" % (w, p, n))
        shot = [k for k in range(5) if bg and here(bg[k % len(bg)]) and photo(os.path.join(base, bg[k % len(bg)]))]
        if any(k in (1, 2, 3) for k in shot): bad.append("%s: photos behind the chart, market or team sample. Keep the ground calm there, so it can be read" % w)
        if (s.get("charts") or {}).get("form") not in ("line", "bars", "area"): bad.append("%s: charts.form is line, bars or area" % w)
    for what, xs, n in (("covers", cov, 6), ("endings", end, 3)):
        if xs is None: continue
        if len(xs) < n: bad.append("%s has %d and needs %d" % (what, len(xs), n))
        for x in xs:
            if not here(x.get("image")): bad.append('%s "%s": no picture at %s' % (what, x.get("name"), x.get("image")))
            if not x.get("name") or not x.get("why"): bad.append("%s: each needs a name and one line of why" % what)
    if cov is not None:
        ls = spec.get("lines") or []
        if len(ls) < 5: bad.append('lines is your best five or six cover lines, best first (messaging.md, part 4)')
        for t in dict.fromkeys(ls + [x.get("line") for x in cov]):
            if weak_line(t): bad.append('the cover line "%s" %s' % (t, weak_line(t)))
        if len({x.get("line") for x in cov}) < 3: bad.append("the covers share one line. Put at least three different lines across them, so the founder can feel the difference")
    return list(dict.fromkeys(bad))


def logo_ratio(p):
    from PIL import Image
    try: return cached(("shape", p), p, lambda: (lambda b: round(b[0] / b[1], 3))(Image.open(p).size)) if p else 3
    except Exception: return 3


def under_header(p, style, lr):
    """Does this background put anything busy under the headline or the logo? Then the page starts it below them."""
    from PIL import Image, ImageStat
    if not p or not os.path.exists(p): return False
    ground = next((c["hex"] for c in style.get("colors") or [] if c.get("role") == "ground"), "#ffffff"); k = style["backgrounds"].get("strength", 1)
    def look():
        im = Image.open(p).convert("RGBA").resize((320, 180)); im.putalpha(im.getchannel("A").point(lambda a: int(a * k)))
        g = Image.new("RGBA", im.size, ground); g.alpha_composite(im); g = g.convert("L"); w = min(21, (88 * lr) ** .5)
        return any(ImageStat.Stat(g.crop(tuple(int(v) for v in b))).stddev[0] > 12 for b in ((320 * (.94 - w / 100), 7, 306, 34), (14, 7, 320 * (.91 - w / 100), 34)))
    try: return cached(("header", p, ground, k, lr), p, look)
    except Exception: return False


def making(ws, since):
    """What is on the workbench right now: pictures gathered and slides drawn since this stage began, newest version of each."""
    from PIL import Image
    pics, looks, found = {}, {}, set(); out = S(ws, "render", "making")
    for d, dirs, files in os.walk(ws):
        dirs[:] = sorted(x for x in dirs if x not in ("studio", "node_modules", "previous") and not x.startswith("."))
        for f in sorted(files):
            p = os.path.join(d, f); stem, ext = os.path.splitext(f)
            if ext.lower() not in (".png", ".jpg", ".jpeg", ".webp") or re.search(r"sheet|squint|marks|before|contact|logo|icon", stem, re.I): continue
            try: t, size = os.path.getmtime(p), os.path.getsize(p)
            except OSError: continue
            if t < since or size < 15000 or time.time() - t < 1: continue           # still being written
            m = re.search(r"(?:slide|page)[-_ ]?0*(\d+)$", stem, re.I)
            small = os.path.join(out, re.sub(r"[^\w.-]", "_", os.path.relpath(p, ws)) + ".jpg")
            def shrink():
                im = Image.open(p); w, h = im.size
                if w < 320 or h < 180 or not .4 < w / h < 3.2: return None
                if im.mode in ("RGBA", "LA", "P"):
                    im = im.convert("RGBA")
                    if im.getchannel("A").histogram()[0] > w * h * .05: return None        # a cut-out, not a picture
                os.makedirs(out, exist_ok=True); im = im.convert("RGB"); im.thumbnail((900, 900)); im.save(small, quality=84); return [w, h]
            try: wh = cached(("making", p), p, shrink)
            except Exception: wh = None
            if not wh: continue
            if not m: found.add(size)                # the same picture in two folders counts once
            x = {"url": file_url(ws, small) + "?v=%d" % t, "at": t}
            if m: x["n"] = int(m.group(1))           # so it lands in its own place, whatever order they finish in
            if m: looks.setdefault(os.path.relpath(d, ws), {})[int(m.group(1))] = x
            elif not os.path.relpath(d, ws).startswith("looks"):
                k = re.sub(r"[-_.\d]+$", "", stem) or stem
                if k not in pics or pics[k]["at"] < t: pics[k] = x
    return {"found": len(found), "pics": sorted(pics.values(), key=lambda x: x["at"])[-9:],
            "looks": [[v[n] for n in sorted(v)] for k, v in sorted(looks.items()) if k not in ("looks/covers", "looks/endings")],
            **{w: [v[n] for v in [looks.get("looks/" + w, {})] for n in sorted(v)] for w in ("covers", "endings")}}


HUES = ((18, "red"), (45, "orange"), (68, "yellow"), (165, "green"), (195, "teal"), (255, "blue"), (290, "purple"), (335, "pink"), (361, "red"))


def color_name(c):
    """What someone would call this color."""
    import colorsys
    h, l, s = colorsys.rgb_to_hls(*[v / 255 for v in c]); h *= 360
    if l > .9 or s < .12 and l > .75: return "white"
    if l < .09 or s < .12 and l < .25: return "black"
    if s < .12: return "gray"
    if 8 < h < 45 and l < .42: return "brown"
    if 20 < h < 70 and l > .75: return "cream"
    return next(n for top, n in HUES if h < top)


def ideas(d, titles):
    """Up to three things worth changing across this deck, from what's really in it."""
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "assets"))
    from pptx_kit import look_over, small_pictures
    rows = look_over(d["pdf"]); n, out = len(rows), []
    same = lambda a, b: a is not None and b is not None and max(abs(x - y) for x, y in zip(a, b)) < 26
    top, k = max(((g, sum(same(g, r[0]) for r in rows)) for g, _ in rows), key=lambda x: x[1], default=(None, 0))
    if n > 4 and k > n / 2: out.append("Use more color" if color_name(top) == "white" else "Use less " + color_name(top))
    if n > 12: out.append("Cut it to 12 slides")
    if n > 5 and sum(r[1] for r in rows[1:-1]) < max(1, round((n - 2) / 4)): out.append("Make it bolder")
    if d.get("pptx") and small_pictures(d["pptx"]): out.append("Make the pictures bigger")
    if sum(len(t) > 62 for t in titles) > n / 4: out.append("Shorten the titles")
    return (out + [x for x in ("Make it easier to skim", "Make the story tighter", "Use fewer words") if x not in out])[:3]


def drawn(ws, pending):
    """Mark the requests whose slide already looks different in the file, so the page stops saying it's being changed."""
    todo = [p for p in pending if not p.get("about") and not p.get("sorting")]; d = rj(S(ws, "deck.json")) or {}; all_ = history.entries(ws)
    if not todo or not all_ or not os.path.exists(d.get("pdf") or ""): return
    try: now = cached("pages", d["pdf"], lambda: history._pages(d["pdf"]))
    except Exception: return                               # half written; the next look will do
    typed = {(m.get("slide"), m.get("ts", 0)) for m in messages(ws) if m.get("type") in ("edit", "restore")}
    for p in todo:
        was = next((e for e in reversed(all_) if e["at"] <= p["ts"]), all_[0]); n = p["slide"]
        if len(was["pages"]) == len(now) and n and n <= len(now) and was["pages"][n - 1][1] != now[n - 1][1] and not any(s == n and t > p["ts"] for s, t in typed): p["drawn"] = True


def state(ws):
    J = lambda n: rj(S(ws, n))
    site = J("site/site.json")
    if site:
        site["images"] = [dict(i, url=file_url(ws, S(ws, "site", i["file"]))) for i in site.get("images", [])]
    name = (J("meta.json") or {}).get("company") or (site or {}).get("name") or ""
    waiting, pending = inbox_state(ws); drawn(ws, pending)
    st = {"company": name, "status": J("status.json") or {}, "started": J("started.json"), "site": site,
          "uploads": [dict(u, thumb=thumb(ws, u["name"])) for u in J("uploads.json") or []],
          "original": None, "read": read_now(ws, J("read.json")), "review": own_marks(ws), "keeps": keeps(ws), "reply": J("reply.json"), "planNote": J("plan-note.json"), "lookNote": J("look-note.json"),
          "questions": J("questions.json"), "answers": J("answers.json"), "story": J("story.json"),
          "approved": J("approved.json"), "options": None, "choice": J("choice.json"), "draft": None, "deck": None,
          "waiting": waiting, "pending": pending, "chat": chat(ws), "outcomes": outcomes(ws), "skipped": rj(S(ws, "skipped.json"), []) or [], "worker": worker.view(ws), "page": int(os.path.getmtime(os.path.join(HERE, "studio.html")))}
    og = their_deck(ws)
    if og and og.get("pdf"):
        v = int(os.path.getmtime(og["pdf"]) * 1000)
        st["original"] = {"name": og["name"], "ratio": og.get("ratio", 16 / 9),
                          "slides": [file_url(ws, f) + "?v=%d" % v for f in render_pages(og["pdf"], S(ws, "render", "original"))], "links": links(og["pdf"])}
    elif og:
        st["original"] = og
    url = lambda p: file_url(ws, p) + "?v=%d" % os.path.getmtime(p) if p and os.path.exists(p) else ""
    def shown(o):
        lr = logo_ratio(o.get("logo") or o.get("logo_light"))
        return {"logo_ratio": lr, "styles": [dict(x, backgrounds=dict(x["backgrounds"], clear=[under_header(p, x, lr) for p in x["backgrounds"].get("images") or []], images=[url(p) for p in x["backgrounds"].get("images") or []]), pictures=dict(x["pictures"], image=url(x["pictures"].get("image")))) for x in o.get("styles", [])],
                "covers": [dict(x, url=url(x["image"])) for x in o.get("covers") or []], "endings": [dict(x, url=url(x["image"])) for x in o.get("endings") or []],
                "lines": o.get("lines") or [], "logo": url(o.get("logo")), "logo_light": url(o.get("logo_light"))}
    o, few = J("options.json"), J("options-so-far.json")
    if o: st["options"] = shown(o)
    elif few: st["sofar"] = shown(few)
    stage = st["status"].get("stage")
    if stage in ("directions", "building") and not J("draft.json"):
        st["making"] = making(ws, st["status"].get("stage_at", 0))
    dr = J("draft.json")
    if dr and os.path.exists(dr["pdf"]):
        v = int(os.path.getmtime(dr["pdf"]) * 1000)
        st["draft"] = [file_url(ws, f) + "?v=%d" % v if not dr.get("have") or i in dr["have"] else None for i, f in enumerate(render_pages(dr["pdf"], S(ws, "render", "draft")), 1)]
        st["checking"] = dr.get("checking") or []
    d = J("deck.json")
    if d:
        if not history.entries(ws):
            with EDIT: keep_first(ws)
        st["history"] = history.view(ws, url); d = J("deck.json") or d
        imgs = render_pages(d["pdf"], S(ws, "render", "deck"))
        try:
            fields = cached("fields", d["pptx"], lambda: slide_fields(d["pptx"])) if d.get("pptx") else []
        except Exception:
            fields = []
        v = int(os.path.getmtime(d["pdf"]) * 1000)
        blank = {"title": "", "fields": [], "notes": ""}; at = links(d["pdf"])
        todo = cached(("asks", json.dumps(d.get("todo") or {}, sort_keys=True)), d["pdf"], lambda: asks(d, fields))
        st["deck"] = {"version": d.get("version", 1), "note": d.get("note", ""), "by": d.get("by", "me"), "busy": d.get("busy", False),
                      "pdf": file_url(ws, d["pdf"]), "pptx": file_url(ws, d["pptx"]) if d.get("pptx") else None,
                      "ideas": cached("ideas", d["pdf"], lambda: ideas(d, [x["title"] for x in fields])), "ratio": ratio_of(d["pdf"]),
                      "slides": [dict(fields[i] if i < len(fields) else blank, todo=todo.get(i + 1, []), links=at[i] if i < len(at) else [], img=file_url(ws, f) + "?v=%d" % v)
                                 for i, f in enumerate(imgs)]}
    return st


# ---------- website read (runs on Start, no agent needed) ----------
from html.parser import HTMLParser
from urllib.request import Request, urlopen
from urllib.parse import urljoin
from collections import Counter
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}


class _Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.meta, self.links, self.imgs, self.heads, self.text, self.css = {}, [], [], [], [], []
        self._tag, self._skip, self.title, self._head = None, 0, "", None

    def handle_starttag(self, tag, at):
        a = dict(at); self._tag = tag
        if tag in ("h1", "h2", "h3"): self._head = tag; self.heads.append((tag, ""))
        if tag in ("script", "style", "noscript", "svg"): self._skip += 1
        if tag == "meta":
            k = (a.get("property") or a.get("name") or "").lower()
            if k and a.get("content"): self.meta[k] = a["content"]
        if tag == "link":
            rel = (a.get("rel") or "").lower()
            if "stylesheet" in rel and a.get("href"): self.css.append(a["href"])
            if "icon" in rel and a.get("href"): self.links.append((rel, a["href"], a.get("sizes", "")))
        if tag == "img" and (a.get("src") or a.get("data-src")):
            self.imgs.append((a.get("src") or a.get("data-src"), (a.get("alt") or "") + " " + (a.get("class") or "") + " " + (a.get("src") or "")))

    def handle_endtag(self, tag):
        if tag == self._head: self._head = None
        if tag in ("script", "style", "noscript", "svg"): self._skip = max(0, self._skip - 1)

    def handle_data(self, d):
        d = " ".join(d.split())
        if not d or self._skip: return
        if self._tag == "title" and not self.title: self.title = d
        if self._head: self.heads[-1] = (self._head, (self.heads[-1][1] + " " + d).strip())
        self.text.append(d)


def _get(url, limit=4_000_000):
    from urllib.error import HTTPError
    for _ in range(6):                      # follow redirects by hand: Python 3.9 urllib skips 308
        try:
            with urlopen(Request(url, headers=UA), timeout=15) as r:
                return r.geturl(), r.headers.get("Content-Type", ""), r.read(limit)
        except HTTPError as e:
            if e.code in (301, 302, 303, 307, 308) and e.headers.get("Location"):
                url = urljoin(url, e.headers["Location"]); continue
            raise
    raise OSError("too many redirects")


def _colors(css):
    out = Counter()
    css = re.sub(r"--wp--preset--[^;}]+", "", css)          # WordPress ships a stock palette on every site
    for h in re.findall(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", css):
        h = h.upper() if len(h) == 6 else "".join(c * 2 for c in h).upper()
        r, g, b = int(h[:2], 16), int(h[2:4], 16), int(h[4:], 16)
        if max(r, g, b) - min(r, g, b) < 18: continue          # skip greys, black, white
        out[h] += 1
    return [c for c, _ in out.most_common(5)]


def _fonts(css):
    skip = {"inherit", "initial", "sans-serif", "serif", "monospace", "system-ui", "-apple-system", "blinkmacsystemfont", "arial",
            "helvetica", "helvetica neue", "segoe ui", "roboto", "ui-sans-serif", "ui-monospace", "apple color emoji", "segoe ui emoji", "var"}
    c = Counter()
    css = re.sub(r"@font-face\s*\{[^}]*\}", "", css)      # declared is not used
    for fam in re.findall(r"font-family\s*:\s*([^;}]+)", css):
        f = fam.split(",")[0].strip().strip("'\"")
        if f and f.lower() not in skip and not f.startswith("var("): c[f] += 1
    return [f for f, _ in c.most_common(3)]


def _name(pg, host):
    """The company name: og:site_name, else the title part that matches the domain, else the domain."""
    if pg.meta.get("og:site_name"): return pg.meta["og:site_name"].strip()[:40]
    root = re.sub(r"^www\.", "", host).split(".")[0]
    for part in re.split(r"\s[|\u2013\u2014:\u00b7-]\s|[|:]", pg.title):
        if part.strip() and root.lower() in re.sub(r"\W", "", part).lower() and len(part) < 40: return part.strip()
    return root.capitalize()


def _headline(pg, info):
    heads = [t for tag, t in pg.heads if tag == "h1"] + [t for tag, t in pg.heads if tag == "h2"]
    for t in heads:
        if 4 <= len(t.split()) <= 16: return t
    return re.split(r"(?<=[.!?])\s", info["description"])[0][:110] or info["title"]


def _head_font(css):
    for m in re.finditer(r"(?:^|[},\s])h[12][^{}]*\{([^}]*)\}", css):
        f = _fonts(m.group(1) + ";")
        if f: return f[0]


def _measure(path):
    """Size, and for a logo whether its ink is light (so it needs a dark field)."""
    try:
        from PIL import Image
        im = Image.open(path); w, h = im.size
        px = im.convert("RGBA").resize((64, 64)); seen = [p for p in px.getdata() if p[3] > 128]
        lum = sum(.2126 * p[0] + .7152 * p[1] + .0722 * p[2] for p in seen) / max(1, len(seen))
        return {"w": w, "h": h, "lum": int(lum), "clear": len(seen) < 64 * 64 * .97}
    except Exception:
        return {}


def _sketch(info):
    """What the page needs to draw a first cover: their photo, logo and one usable brand color."""
    sk, ims = info["sketch"], info["images"]
    photos = [i for i in ims if i["kind"] == "photo" and i.get("w", 0) >= 700 and 1.2 <= i["w"] / i["h"] <= 2.4 and not i.get("clear")]
    best = max(photos, key=lambda i: min(i["w"], 2400), default=None)
    logo = next((i for i in ims if i["kind"] == "logo"), None)
    def contrast(h):
        ch = [int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)]
        l = sum(w * (c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4) for w, c in zip((.2126, .7152, .0722), ch))
        return 1.05 / (l + .05)
    sk["photo"], sk["logo"] = best and best["file"], logo and logo["file"]
    sk["logo_light"] = bool(logo and logo.get("clear") and logo.get("lum", 0) > 200)
    sk["color"] = next((c for c in info["colors"] if contrast(c) >= 4.5), None)


def site_status(ws, text):
    """The site read runs beside the agent, so it only speaks while nothing later has started."""
    if not their_deck(ws) and (rj(S(ws, "status.json"), {}) or {}).get("stage", "reading") == "reading":
        set_status(ws, text, "reading")


def read_site(ws, url):
    """Never let an odd website leave the founder staring at a spinner."""
    try:
        _read_site(ws, url)
    except Exception as e:
        f = S(ws, "site", "site.json")
        if not rj(f):
            wj(f, {"url": url, "host": url, "error": str(e)})
        site_status(ws, "Couldn't read all of %s. Your chat will open it instead" % url)


def _read_site(ws, url):
    d = S(ws, "site"); os.makedirs(d, exist_ok=True)
    if not re.match(r"https?://", url): url = "https://" + url
    host = urlparse(url).netloc
    site_status(ws, "Opening " + host)
    try:
        final, ctype, raw = _get(url)
    except Exception as e:
        wj(os.path.join(d, "site.json"), {"url": url, "host": host, "error": str(e)})
        return site_status(ws, "Couldn't open %s. Your chat will try another way" % host)
    html = raw.decode("utf-8", "replace")
    pg = _Page(); pg.feed(html)
    css = " ".join(re.findall(r"<style[^>]*>(.*?)</style>", html, re.S)) + " " + " ".join(re.findall(r'style="([^"]+)"', html))
    for href in pg.css[:4]:
        try: css += " " + _get(urljoin(final, href), 1_500_000)[2].decode("utf-8", "replace")
        except Exception: pass
    info = {"url": final, "host": host, "title": pg.meta.get("og:title") or pg.title,
            "description": pg.meta.get("og:description") or pg.meta.get("description", ""),
            "name": _name(pg, host), "headings": [t for _, t in pg.heads if t][:12], "colors": _colors(css), "fonts": _fonts(css),
            "theme_color": pg.meta.get("theme-color", ""), "images": []}
    info["sketch"] = {"headline": _headline(pg, info), "font": _head_font(css) or (info["fonts"] or [None])[0]}
    open(os.path.join(d, "text.txt"), "w").write("\n".join(pg.text)[:60000])
    open(os.path.join(d, "home.html"), "w").write(html)
    site_status(ws, "Read %s: %s" % (host, (info["title"] or "home page")[:70]))
    want = []
    if pg.meta.get("og:image"): want.append(("cover", pg.meta["og:image"]))
    root = re.sub(r"^www\.", "", host).split(".")[0].lower()         # a customer's logo wall must not become their logo
    def ours(src, hint):        # alt text or file name, never the domain: template sites serve the theme's own logo
        return "logo" in hint.lower() and "/themes/" not in src and root in (hint.replace(src, "") + urlparse(src).path.rsplit("/", 1)[-1]).lower()
    logos = [src for src, hint in pg.imgs if ours(src, hint)]
    if logos: want.append(("logo", logos[0]))
    icons = sorted(pg.links, key=lambda x: ("apple" not in x[0], -int((re.findall(r"\d+", x[2] or "") or [0])[0])))
    if icons: want.append(("icon", icons[0][1]))
    for src, hint in pg.imgs:
        if len(want) >= 14: break
        if not re.search(r"\.(svg|gif)(\?|$)|pixel|track|spacer", src, re.I) and src not in [w[1] for w in want]:
            want.append(("photo", src))
    for i, (kind, src) in enumerate(want):
        try:
            u = urljoin(final, src)
            if u.startswith("data:"): continue
            _, ct, b = _get(u, 8_000_000)
            ext = ".svg" if "svg" in ct or u.lower().split("?")[0].endswith(".svg") else ".png" if "png" in ct else ".webp" if "webp" in ct else ".jpg"
            if len(b) < 1500 and kind == "photo": continue
            name = "%02d-%s%s" % (i, kind, ext)
            open(os.path.join(d, name), "wb").write(b)
            info["images"].append(dict({"kind": kind, "file": name, "src": u}, **_measure(os.path.join(d, name))))
        except Exception:
            pass
    _sketch(info)
    wj(os.path.join(d, "site.json"), info)
    bits = []
    if info["colors"]: bits.append("your colors")
    if info["fonts"]: bits.append("your %s font" % info["fonts"][0])
    if info["images"]: bits.append("%d images" % len(info["images"]))
    found = " and ".join([", ".join(bits[:-1]), bits[-1]]) if len(bits) > 1 else "".join(bits) or "the text"
    site_status(ws, "Found %s on %s" % (found, host))


# ---------- server ----------
class H(BaseHTTPRequestHandler):
    ws = last = None

    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        b = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", "no-store"); self.end_headers()
        self.wfile.write(b)

    def local(self):
        """Refuse other websites: they must not read a founder's deck or post instructions to the agent."""
        ok = {"%s:%d" % (h, self.server.server_port) for h in ("localhost", "127.0.0.1")}
        org = self.headers.get("Origin")
        if self.headers.get("Host") in ok and (not org or urlparse(org).netloc in ok):
            return True
        self.send(403, {"error": "this page only answers itself"})

    def do_GET(self):
        if not self.local():
            return
        u = urlparse(self.path)
        if u.path == "/":
            return self.send(200, open(os.path.join(HERE, "studio.html"), "rb").read(), "text/html; charset=utf-8")
        if u.path.startswith("/waiting/"):       # the animations that play while something is being made
            n = os.path.basename(u.path); pic = n.endswith(".webp"); p = os.path.join(HERE, "waiting", "img" if pic else "", n)
            if not (pic or n.endswith(".js")) or not os.path.isfile(p):
                return self.send(404, {"error": "not found"})
            return self.send(200, open(p, "rb").read(), "image/webp" if pic else "text/javascript; charset=utf-8")
        if u.path == "/api/state":
            open(S(self.ws, "page.seen"), "w").close()          # a tab is open, so nothing opens a second one
            try:
                H.last = state(self.ws)
            except (OSError, RuntimeError, ValueError):   # a file is being rewritten this second: show what was there
                if not H.last: raise
                return self.send(200, dict(H.last, worker=worker.view(self.ws)))
            return self.send(200, H.last)
        if u.path.startswith("/f/"):
            from urllib.parse import unquote
            p = os.path.abspath(os.path.join(self.ws, unquote(u.path[3:])))
            if not p.startswith(os.path.abspath(self.ws) + os.sep) or not os.path.isfile(p):
                return self.send(404, {"error": "not found"})
            ext = p.rsplit(".", 1)[-1].lower()
            ct = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp", "gif": "image/gif",
                  "svg": "image/svg+xml", "pdf": "application/pdf"}.get(ext, "application/octet-stream")
            self.send_response(200); self.send_header("Content-Type", ct)
            if ext in ("pptx", "pdf"):
                self.send_header("Content-Disposition", 'attachment; filename="%s"' % os.path.basename(p))
            data = open(p, "rb").read()
            if u.query.startswith("v="): self.send_header("Cache-Control", "private, max-age=31536000")     # versioned: redrawing the page must not blink
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Content-Security-Policy", "sandbox"); self.end_headers(); self.wfile.write(data)
            return
        self.send(404, {"error": "not found"})

    def do_POST(self):
        if not self.local():
            return
        n = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(n) or b"{}")
        p = urlparse(self.path).path
        ws = self.ws
        if p == "/api/upload":
            name = re.sub(r"[^\w.\- ]+", "_", os.path.basename(data["name"]))[:120]
            with open(S(ws, "uploads", name), "wb") as f:
                f.write(base64.b64decode(data["data"]))
            ups = [u for u in rj(S(ws, "uploads.json"), []) if u["name"] != name]
            ups.append({"name": name, "kind": guess_kind(name), "size": os.path.getsize(S(ws, "uploads", name))})
            wj(S(ws, "uploads.json"), ups)
            if os.path.exists(S(ws, "started.json")) and not data.get("starting"):      # added mid-run: the agent has to hear about it
                post(ws, dict(ups[-1], type="file", path=S(ws, "uploads", name)))
            return self.send(200, {"ok": True})
        if p == "/api/upload-kind":
            ups = rj(S(ws, "uploads.json"), [])
            for u in ups:
                if u["name"] == data["name"]:
                    u["kind"] = data["kind"]
            wj(S(ws, "uploads.json"), ups)
            return self.send(200, {"ok": True})
        if p == "/api/remove":
            ups = [u for u in rj(S(ws, "uploads.json"), []) if u["name"] != data["name"]]
            wj(S(ws, "uploads.json"), ups)
            try:
                os.remove(S(ws, "uploads", os.path.basename(data["name"])))
            except OSError:
                pass
            return self.send(200, {"ok": True})
        if p == "/api/start":
            old = [n for n in RUN if os.path.exists(S(ws, n))]
            before = None
            if old:                          # a new Start is a new run: set the last one aside, with the files it was built from, so nothing gets reused by accident
                since = (rj(S(ws, "started.json"), {}) or {}).get("run", 0); worker.stop(ws)
                keep = S(ws, "previous", time.strftime("%Y%m%d-%H%M%S")); os.makedirs(keep, exist_ok=True)
                for n in old: shutil.move(S(ws, n), os.path.join(keep, n))
                made = [n for n in os.listdir(ws) if n in WORK or "_Investor_Deck" in n]
                if made: os.makedirs(os.path.join(keep, "work"), exist_ok=True)
                for n in made: shutil.move(os.path.join(ws, n), os.path.join(keep, "work", n))
                before = last_time(ws, keep, since)
                if os.path.exists(S(ws, "meta.json")): shutil.move(S(ws, "meta.json"), os.path.join(keep, "meta.json"))   # the next deck may be another company
            ups = rj(S(ws, "uploads.json"), [])
            if data.get("files") is not None:             # only what they added this time; an earlier run's files step aside
                for u in [u for u in ups if u["name"] not in data["files"]]:
                    f = S(ws, "uploads", u["name"]); os.makedirs(S(ws, "previous", "uploads"), exist_ok=True)
                    if os.path.exists(f): shutil.move(f, S(ws, "previous", "uploads", u["name"]))
                ups = [u for u in ups if u["name"] in data["files"]]; wj(S(ws, "uploads.json"), ups)
            ups = [dict(u, path=S(ws, "uploads", u["name"])) for u in ups]
            deck = next((u["name"] for u in reversed(ups) if u["kind"] == "deck"), None)
            worker.stop(ws)                  # a background run still on the last deck has nothing left to do
            msg = {"type": "start", "run": time.time(), "deck": deck, "deck_pdf": S(ws, "original", "deck.pdf") if deck else None,
                   "website": data.get("website", "").strip(), "files": ups, **({"before": before} if before else {})}
            wj(S(ws, "started.json"), msg)
            if not deck: post(ws, msg)
            set_status(ws, "Opening your deck" if deck else "Reading what you sent", "reading")
            if deck:
                threading.Thread(target=open_original, args=(ws, deck, msg), daemon=True).start()
            if msg["website"]:
                threading.Thread(target=read_site, args=(ws, msg["website"]), daemon=True).start()
            return self.send(200, {"ok": True})
        if p == "/api/worker":                            # try again, carry on, or use the other one
            if data.get("agent"): worker.choose(ws, data["agent"])
            if data.get("model"): worker.use(ws, data["model"])
            if data.get("go"): worker.start(ws)
            return self.send(200, {"ok": True})
        if p == "/api/website":                           # added while their deck is being read
            st = rj(S(ws, "started.json"), {}) or {}; st["website"] = data.get("website", "").strip(); wj(S(ws, "started.json"), st)
            post(ws, {"type": "website", "website": st["website"]})
            threading.Thread(target=read_site, args=(ws, st["website"]), daemon=True).start()
            return self.send(200, {"ok": True})
        if p == "/api/reply":
            rd = rj(S(ws, "read.json"), {}) or {}; given = data.get("answers", {})
            asks = [x["ask"] for s in rd.get("slides", []) for x in s.get("notes", []) if x.get("ask")] + [m["ask"] for m in rd.get("missing", []) if m.get("ask")]
            msg = {"answers": [{"id": q["id"], "q": q["q"], "answer": given.get(q["id"], ""),
                                **({"unchanged": True} if q.get("prefill") and given.get(q["id"], "").strip() == q["prefill"].strip() else {})} for q in asks],
                   "pushback": [x for x in data.get("pushback", []) if x.get("text", "").strip()]}
            wj(S(ws, "reply.json"), msg); post(ws, dict(msg, type="reply"))
            set_status(ws, "Got it. Putting the plan together", "story")
            return self.send(200, {"ok": True})
        if p == "/api/plan-note":
            wj(S(ws, "plan-note.json"), {"note": data.get("note", "")})
            post(ws, {"type": "plan-note", "slides": data.get("slides", []), "note": data.get("note", "")})
            set_status(ws, "Got your note", "story")
            return self.send(200, {"ok": True})
        if p == "/api/answers":
            qs = rj(S(ws, "questions.json"), []) or []
            ans = [{"id": q["id"], "q": q["q"], "answer": data.get("answers", {}).get(q["id"], "")} for q in qs]
            wj(S(ws, "answers.json"), ans); post(ws, {"type": "answers", "answers": ans})
            set_status(ws, "Got your answers. Writing the story", "story")
            return self.send(200, {"ok": True})
        if p == "/api/story":
            wj(S(ws, "approved.json"), data); post(ws, {"type": "story", "slides": data.get("slides", []), "note": data.get("note", "")})
            set_status(ws, "Plan approved. Designing your styles", "directions")
            return self.send(200, {"ok": True})
        if p == "/api/look-note":
            msg = {k: data.get(k) for k in ("note", "about", "look", "now") if data.get(k)}
            wj(S(ws, "look-note.json"), msg); post(ws, dict(msg, type="look-note"))
            set_status(ws, "Got your note", "directions")
            return self.send(200, {"ok": True})
        if p == "/api/choice":
            for f in ("review.json", "draft.json"):
                if os.path.exists(S(ws, f)): os.remove(S(ws, f))
            wj(S(ws, "choice.json"), data); post(ws, dict(data, type="choice"))
            set_status(ws, "Building the full deck", "building")
            return self.send(200, {"ok": True})
        if p == "/api/change":
            t = data.get("text", "")
            sort = os.path.exists(S(ws, "deck.json")) and talk.worth(t, data.get("q"))
            m = post(ws, {"type": "change", "slide": data.get("slide"), "text": t, **({"sort": True} if sort else {}), **({"about": data["about"]} if data.get("about") else {}), **({"spot": data["spot"]} if isinstance(data.get("spot"), dict) else {}), **({"q": True} if data.get("q") else {}),
                      **({"redo": True} if re.search(r"\b(different (design|layout|version|idea|look)|redo|start over|another (design|version|idea)|new (design|layout|idea))\b", t, re.I) else {})})
            if sort: threading.Thread(target=quick, args=(ws, m), daemon=True).start()
            return self.send(200, {"ok": True})
        if p == "/api/skip":                              # "not sure yet": the question stays on the list, out of the way
            n, q = data.get("slide"), str(data.get("q", ""))
            with LOCK:
                rest = [x for x in rj(S(ws, "skipped.json"), []) or [] if (x["slide"], x["q"]) != (n, q)]
                wj(S(ws, "skipped.json"), rest + ([{"slide": n, "q": q, "ts": time.time()}] if data.get("on") else []))
            return self.send(200, {"ok": True})
        if p == "/api/restore":                           # one slide, or the whole deck, as it was in an earlier version
            with EDIT:
                try:
                    if inbox_state(ws)[1]: raise ValueError("a change is still being made. Try again when it's done")
                    n = data.get("slide"); post(ws, history.bring_back(ws, int(data["version"]), int(n) if n else None, kit_render, titles_of))
                    return self.send(200, {"ok": True})
                except Exception as e:
                    return self.send(500, {"error": str(e)})
        if p == "/api/edit":
            with EDIT:                           # one edit at a time, so none overwrites another
                try:
                    apply_edit(ws, int(data["slide"]), data.get("fields", {}), data.get("notes"))
                    return self.send(200, {"ok": True})
                except Exception as e:
                    return self.send(500, {"error": str(e)})
        self.send(404, {"error": "unknown"})


def free_port(start=8765):
    for port in range(start, start + 50):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise SystemExit("no free port")


def running(ws):
    info = rj(S(ws, "server.json"))
    if not info:
        return None
    if info.get("ws", os.path.abspath(ws)) != os.path.abspath(ws): return None      # this folder is a copy; that page belongs to the original
    try:
        os.kill(info["pid"], 0)
    except PermissionError:                  # it runs, but this shell is sandboxed (Codex) and may not signal it
        pass
    except OSError:
        return None
    return info


def cmd_setup():
    bad = ready.packages()
    if bad: print("Not ready: " + bad); return 1
    print("Python packages: ready")
    for x in ready.link(): print(x)
    here = worker.installed()
    print("Works with: " + (", ".join(worker.NAMES[x] for x in here) if here else "neither Claude Code nor Codex was found. Install one and sign in."))
    bad = ready.office()
    if bad: print("Not ready: " + bad); return 1
    print("LibreOffice: ready")
    if not here: return 1
    print("All set. Start a new chat and say: make a pitch deck for <company>"); return 0


def cmd_open(ws, company=None, no_open=False):
    if company:
        wj(S(ws, "meta.json"), {"company": company})
    if worker.from_env() and not (rj(S(ws, "worker.json"), {}) or {}).get("agent"):
        worker.choose(ws, worker.from_env())           # background work uses the one that opened the page
    info = running(ws)
    if not info:
        port = free_port()
        log = open(S(ws, "server.log"), "a")
        pr = subprocess.Popen([sys.executable, os.path.abspath(__file__), "_serve", ws, str(port)],
                              stdout=log, stderr=log, start_new_session=True)
        for _ in range(100):
            info = rj(S(ws, "server.json"), {}) or {}
            if info.get("pid") == pr.pid or pr.poll() is not None: break
            time.sleep(0.1)
        if info.get("pid") != pr.pid: sys.exit("the page didn't start; see " + S(ws, "server.log"))
    url = "http://localhost:%d/" % info["port"]
    print(url)
    if not worker.is_worker(): print("The page does the work from here. Tell them it's open and end your turn." if worker.chosen(ws) else "Nothing on this computer can work in the background, so stay here and do each step yourself: ST inbox --wait 540.", file=sys.stderr)
    seen = S(ws, "page.seen")
    if not no_open and not worker.is_worker() and not (os.path.exists(seen) and time.time() - os.path.getmtime(seen) < 75):
        subprocess.run(["open", url]) if sys.platform == "darwin" else webbrowser.open(url)


def cmd_inbox(ws, wait):
    if worker.is_worker(): wait = 0
    end = time.time() + wait
    while not worker.is_worker() and worker.alive(ws):        # the page is already being handled; two at once would collide
        worker.heard(ws)
        if time.time() >= end:
            print("a background run is working on this deck; run inbox again"); return 3
        time.sleep(1)
    try:
        return _inbox(ws, end - time.time())
    finally:
        worker.stopped_listening(ws)


def _inbox(ws, wait):
    path, cur = S(ws, "inbox.jsonl"), S(ws, "inbox.cursor")
    pos = int(open(cur).read() or 0) if os.path.exists(cur) else 0
    end = time.time() + wait
    while True:
        if os.path.exists(path) and os.path.getsize(path) > pos:
            with open(path) as f:
                f.seek(pos); out = f.read(); to = f.tell()
            rows, done = [json.loads(x) for x in out.splitlines() if x.strip()], talk.results(ws); kinds = [talk.kind(m, done) if m["type"] == "change" else "" for m in rows]
            if "sorting" in kinds and wait >= 0 and time.time() < end + talk.LIMIT: time.sleep(1); continue      # in a few seconds we know if it only needed a reply
            if set(kinds) != {"talk"}:
                open(cur, "w").write(str(to))
                for m, k in zip(rows, kinds): print(json.dumps(dict({a: b for a, b in m.items() if a != "sort"}, **({"answered": done[str(m["ts"])]["reply"]} if k == "talk" else {}))))
                return 0
        if time.time() >= end:
            print("nothing new; carry on, or end your turn if the founder is next" if worker.is_worker() else "nothing new yet; run inbox again"); return 3
        worker.heard(ws, listening=True)
        time.sleep(1)


def main(argv=None):
    a = argv or sys.argv[1:]
    if a and a[0] == "_serve":
        H.ws = os.path.abspath(a[1])
        for port in range(int(a[2]), int(a[2]) + 50):          # claim the port here, so two decks opened at once never share one
            try: srv = ThreadingHTTPServer(("127.0.0.1", port), H); break
            except OSError: continue
        else: raise SystemExit("no free port")
        wj(S(H.ws, "server.json"), {"pid": os.getpid(), "port": port, "ws": os.path.abspath(H.ws)})
        threading.Thread(target=worker.loop, args=(H.ws, GATES), daemon=True).start()
        srv.serve_forever()
        return
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("setup")
    x = sp.add_parser("open"); x.add_argument("ws"); x.add_argument("--company"); x.add_argument("--no-open", action="store_true")
    x = sp.add_parser("inbox"); x.add_argument("ws"); x.add_argument("--wait", type=int, default=0)
    x = sp.add_parser("status"); x.add_argument("ws"); x.add_argument("text"); x.add_argument("--stage", choices=STAGES)
    x = sp.add_parser("read"); x.add_argument("ws"); x.add_argument("spec"); x.add_argument("--so-far", action="store_true")
    x = sp.add_parser("squint"); x.add_argument("ws")
    x = sp.add_parser("site"); x.add_argument("ws"); x.add_argument("url")
    x = sp.add_parser("ask"); x.add_argument("ws"); x.add_argument("spec")
    x = sp.add_parser("story"); x.add_argument("ws"); x.add_argument("spec")
    x = sp.add_parser("draft"); x.add_argument("ws"); x.add_argument("pdf"); x.add_argument("--slides"); x.add_argument("--checking")
    x = sp.add_parser("marks"); x.add_argument("ws"); x.add_argument("spec")
    x = sp.add_parser("options"); x.add_argument("ws"); x.add_argument("spec"); x.add_argument("--so-far", action="store_true")
    x = sp.add_parser("deck"); x.add_argument("ws"); x.add_argument("pdf"); x.add_argument("--pptx"); x.add_argument("--note", default=""); x.add_argument("--todo"); x.add_argument("--say"); x.add_argument("--same-is-right", "--as-asked", dest="same_is_right", action="store_true")
    x = sp.add_parser("links"); x.add_argument("ws"); x.add_argument("--leave", metavar="ADDRESS"); x.add_argument("--why", default="")
    x = sp.add_parser("decided"); x.add_argument("ws"); x.add_argument("file")
    x = sp.add_parser("keep"); x.add_argument("ws"); x.add_argument("pdf", nargs="?"); x.add_argument("--slides")
    x = sp.add_parser("compare"); x.add_argument("ws"); x.add_argument("pdf"); x.add_argument("--pptx")
    x = sp.add_parser("say"); x.add_argument("ws"); x.add_argument("slide", type=lambda v: v if v == "deck" else int(v)); x.add_argument("text")
    x = sp.add_parser("stop"); x.add_argument("ws")
    a = ap.parse_args(a)
    if a.cmd == "setup": sys.exit(cmd_setup())
    if a.cmd == "open":
        bad = ready.packages() or ready.office()
        if bad: sys.exit("The page isn't open yet: " + bad)
    ws = os.path.abspath(a.ws)
    S(ws)
    if a.cmd not in ("stop", "open"): worker.heard(ws)          # opening the page isn't doing the work
    if a.cmd == "open":
        cmd_open(ws, a.company, a.no_open)
    elif a.cmd == "inbox":
        sys.exit(cmd_inbox(ws, a.wait))
    elif a.cmd == "status":
        set_status(ws, a.text, a.stage)
    elif a.cmd == "read":
        spec, og = rj(a.spec), their_deck(ws) or {}
        if not spec: sys.exit("%s is not valid JSON" % a.spec)
        if not og.get("pdf"): sys.exit("no deck to mark up yet" + (": " + og["error"] if og.get("error") else ""))
        import fitz
        pages, was = len(fitz.open(og["pdf"])), rj(S(ws, "read.json"), {}) or {}
        have = {} if was.get("done") else {s["n"]: s for s in was.get("slides", [])}; bad = []
        if a.so_far:                                        # each slide goes up by itself: one that needs fixing never holds back the others
            for s in spec.get("slides", []):
                one = {"slides": [s]}; b = place_marks(og["pdf"], one) + check_read(one, pages, True)
                if b: bad += [x for x in b if x not in bad]
                else: have[s["n"]] = s
            if not have: sys.exit("not shown yet. Fix these and run it again:\n- " + "\n- ".join(bad))
            spec = dict({k: v for k, v in was.items() if not was.get("done")}, **spec)
            spec["slides"] = [have[n] for n in sorted(have)]
        else:
            spec["slides"] = sorted(spec.get("slides", []) + [s for n, s in have.items() if n not in {x.get("n") for x in spec.get("slides", [])}], key=lambda s: s.get("n", 0))
            bad = place_marks(og["pdf"], spec) + check_read(spec, pages, False)
            if bad: sys.exit("not shown yet. Fix these and run it again:\n- " + "\n- ".join(bad))
        spec["done"] = not a.so_far
        wj(S(ws, "read.json"), spec); print("shown. Look at the marks: " + mark_sheet(og["pdf"], spec, S(ws, "marks.png")))
        if a.so_far: set_status(ws, "Read %d of %d slides" % (len(have), pages), "reading")
        else: set_status(ws, "Your deck is marked up", "asking")
        if bad: sys.exit("These slides are held back until you fix them and run it again (the others are up):\n- " + "\n- ".join(bad))
    elif a.cmd == "squint":
        og = their_deck(ws) or {}
        if not og.get("pdf"): sys.exit("their deck isn't open yet")
        print(squint_sheet(og["pdf"], S(ws, "squint.png")))
    elif a.cmd == "site":
        st = rj(S(ws, "started.json"), {}) or {}; st["website"] = a.url; wj(S(ws, "started.json"), st)
        read_site(ws, a.url); print(S(ws, "site"))
    elif a.cmd == "ask":
        qs = rj(a.spec)
        if not isinstance(qs, list) or not all(q.get("id") and q.get("q") for q in qs):
            sys.exit("questions must be a JSON list, each with id and q")
        if os.path.exists(S(ws, "answers.json")):
            os.remove(S(ws, "answers.json"))
        wj(S(ws, "questions.json"), qs)
        set_status(ws, "%d quick question%s for you" % (len(qs), "" if len(qs) == 1 else "s"), "asking")
    elif a.cmd == "story":
        spec = rj(a.spec)
        if not (spec or {}).get("slides"):
            sys.exit("story needs a slides list")
        bad = check_story(spec, ws)
        if bad: sys.exit("not shown yet. Fix these and run it again:\n- " + "\n- ".join(bad))
        if os.path.exists(S(ws, "approved.json")):
            os.remove(S(ws, "approved.json"))
        if os.path.exists(S(ws, "plan-note.json")):
            os.remove(S(ws, "plan-note.json"))
        wj(S(ws, "story.json"), spec)
        set_status(ws, "Your plan is ready to check", "approving")
    elif a.cmd == "draft":
        was = {(s["n"], x["title"]) for s in (own_marks(ws) or {"slides": []})["slides"] for x in s["notes"] if not x["fixed"]}
        import fitz
        n, of = len(fitz.open(a.pdf)), len(((rj(S(ws, "approved.json")) or rj(S(ws, "story.json")) or {}).get("slides")) or [])
        have = [int(x) for x in re.findall(r"\d+", a.slides or "")]
        if not have and n < of: sys.exit("not shown yet. This PDF has %d of the plan's %d slides. Say which ones, in the order they are in the file: --slides 1,2,5" % (n, of))
        if have and (len(have) != n or have != sorted(set(have)) or have[0] < 1 or have[-1] > max(of, n)): sys.exit("not shown yet. --slides needs one plan number for each of the %d pages, in rising order, up to %d" % (n, of))
        dr = {"pdf": S(ws, "draft-so-far.pdf")}; look = {int(x) for x in re.findall(r"\d+", a.checking or "")}; new = have or list(range(1, n + 1))
        if look - set(new): sys.exit("not shown yet. --checking can only name slides that are in this file: %s isn't" % ", ".join(map(str, sorted(look - set(new)))))
        was_dr = rj(S(ws, "draft.json")) or {}; before = {}
        if os.path.exists(was_dr.get("pdf", "")):           # a slide the founder has seen stays up until its new version replaces it
            with fitz.open(was_dr["pdf"]) as p: kept = [i for i in was_dr.get("have") or range(1, len(p) + 1) if i not in new and i <= len(p) and i <= max(of, n)]
            before = {i: i - 1 for i in kept}; look |= set(was_dr.get("checking") or []) & set(kept)
        if have or before:          # always our own copy, since the agent writes over its file; blank pages where slides are still to come, so page 5 is always slide 5
            src, old, full = fitz.open(a.pdf), fitz.open(was_dr["pdf"]) if before else None, fitz.open(); r = src[0].rect; have = sorted(set(new) | set(before))
            for i in range(1, have[-1] + 1):
                if i in new: full.insert_pdf(src, from_page=new.index(i), to_page=new.index(i))
                elif i in before: full.insert_pdf(old, from_page=before[i], to_page=before[i])
                else: full.new_page(width=r.width, height=r.height)
            n = len(have); dr = {"pdf": S(ws, "draft-so-far.pdf"), "have": have}; full.save(dr["pdf"] + ".tmp"); os.replace(dr["pdf"] + ".tmp", dr["pdf"])
        else: shutil.copyfile(a.pdf, dr["pdf"] + ".tmp"); os.replace(dr["pdf"] + ".tmp", dr["pdf"])
        if look: dr["checking"] = sorted(look)
        wj(S(ws, "draft.json"), dr)
        fixed = sorted({n for n, t in was} - {s["n"] for s in (own_marks(ws) or {"slides": []})["slides"] if any(not x["fixed"] for x in s["notes"])})
        if fixed: set_status(ws, "Fixed slide%s %s" % ("" if len(fixed) == 1 else "s", ", ".join(map(str, fixed))), "building")
        else: set_status(ws, "%d%s slides done%s" % (n - len(look), " of %d" % of if of >= n else "", ", checking the rest" if look else ""), "building")
    elif a.cmd == "marks":
        dr, spec = rj(S(ws, "draft.json")), rj(a.spec)
        if not dr: sys.exit("publish the slides with ST draft first; the marks go on what the founder sees")
        lost = place_marks(dr["pdf"], spec)
        if lost: sys.exit("not shown yet. Fix these and run it again:\n- " + "\n- ".join(lost))
        ids = prints(dr["pdf"]); r = rj(S(ws, "review.json"), {"slides": []}); was = {s["n"]: s for s in r["slides"]}
        for s in spec.get("slides", []):
            p, o = ids[s["n"] - 1], was.get(s["n"])
            done = (o.get("done", []) + ([x["title"] for x in o["notes"]] if o["print"] != p else [])) if o else []
            was[s["n"]] = {"n": s["n"], "print": p, "notes": s.get("notes", []), "done": done[-6:]}
            if s.get("notes"): r["last"] = s["n"]
        wj(S(ws, "review.json"), {"last": r.get("last", 1), "slides": [was[n] for n in sorted(was)]})
        k = sum(len(s.get("notes", [])) for s in spec.get("slides", []))
        set_status(ws, "Found %d thing%s to fix on our own slides" % (k, "" if k == 1 else "s") if k else "These slides hold up", "building")
    elif a.cmd == "options":
        spec = rj(a.spec); base = os.path.dirname(os.path.abspath(a.spec))
        if a.so_far and rj(S(ws, "options.json")): sys.exit("All six are already on the page. Run it again without --so-far")
        if a.so_far:
            for w in ("covers", "endings"): spec.pop(w, None)
        bad = check_options(spec, base, ws, a.so_far)
        if bad: sys.exit("Not shown yet. Fix these and run it again:\n- " + "\n- ".join(bad))
        keep = S(ws, "render", "looks"); os.makedirs(keep, exist_ok=True)
        def hold(p, name):                                  # the page keeps its own copy; the agent may tidy up or redraw its files
            if not p or not os.path.exists(os.path.join(base, p)): return None
            return shutil.copy(os.path.join(base, p), os.path.join(keep, name + os.path.splitext(p)[1].lower()))
        for i, x in enumerate(spec["styles"]):
            x["backgrounds"]["images"] = [p and hold(p, "bg-%d-%d" % (i, j)) for j, p in enumerate(x["backgrounds"].get("images") or [])]
            x["pictures"]["image"] = hold(x["pictures"]["image"], "pic-%d" % i)
        for w in ("covers", "endings"):
            for i, x in enumerate(spec.get(w) or []): x["image"] = hold(x["image"], "%s-%d" % (w, i))
        for w in ("logo", "logo_light"): spec[w] = hold(spec.get(w), w)
        done = bool(spec.get("covers") and spec.get("endings"))
        if done and os.path.exists(S(ws, "look-note.json")): os.remove(S(ws, "look-note.json"))
        if a.so_far:
            wj(S(ws, "options-so-far.json"), spec); set_status(ws, "Drew %s" % spec["styles"][-1]["name"] if spec["styles"] else "Choosing colors, type and backgrounds", "directions"); return
        wj(S(ws, "options.json"), spec)
        if os.path.exists(S(ws, "options-so-far.json")): os.remove(S(ws, "options-so-far.json"))
        set_status(ws, "Your styles are ready" if done else "Slide styles are ready. Drawing the covers" if not spec.get("covers") else "Covers are ready. Drawing the endings", "choosing" if done else "directions")
    elif a.cmd == "deck":
        keep_first(ws); old = rj(S(ws, "deck.json"), {}) or {}
        bad = leftovers(a.pptx) if a.pptx else []
        if bad: sys.exit("not shown yet. These are notes to the founder, and they'd go out with the file. Take them off the slides and put them in --todo:\n- " + "\n- ".join(bad))
        bad = credits_on(a.pptx) if a.pptx else []
        if bad: sys.exit("not shown yet. No photo credits on slides. Move each one to that slide's speaker notes:\n- " + "\n- ".join(bad))
        bad = small_som(ws, a.pptx) if a.pptx and not old else []
        if bad: sys.exit("not shown yet. An investor will read this as a small company:\n- " + "\n- ".join(bad) + "\nWork it out again with references/market.md: everyone who could buy in five to seven years, not the first few customers. If it really is small, write 'Small because: ...' in market.md")
        bad = plates(a.pptx) if a.pptx else []
        if bad: sys.exit("not shown yet. These logos sit on a white box. Cut them out with the kit's logo(src, out, ground) and take the box away:\n- " + "\n- ".join(bad))
        bad = words_lost(ws, a.pptx) if a.pptx else []
        if bad: sys.exit("not shown yet:\n- " + "\n- ".join(bad))
        bad = links_lost(ws, a.pdf, a.pptx); before = []
        if old and bad and history.entries(ws):            # a small fix isn't held up by links an earlier version already lost
            v = os.path.join(S(ws, "history"), str(history.entries(ws)[-1]["v"])); x = os.path.join(v, "deck.pptx")
            before = links_lost(ws, os.path.join(v, "deck.pdf"), x if os.path.exists(x) else None)
        owed = [x for x in bad if x in before]; bad = [x for x in bad if x not in before]
        if bad: sys.exit("not shown yet. Put these links back on the slide that does that job now:\n- " + "\n- ".join(bad) +
                         "\nOnly if one really has no place in the new deck, run `ST links <ws> --leave <address> --why \"...\"`, which tells the founder")
        bad = [] if old or a.same_is_right else flat(a.pdf)
        if a.pptx and not a.same_is_right:
            new9 = moved_on(ws, a.pdf) if old else None; bad += [x for x in stamps(a.pptx) if new9 is None or int(x.split(":")[0][6:]) in new9]
        if bad: sys.exit("not shown yet. It isn't visual enough:\n- " + "\n- ".join(bad) + "\nSee design-bar.md, \"See the scene first\" and \"Big moments\"")
        asked = [m for m in inbox_state(ws)[1] if m["seen"] and not m.get("sorting")]; said = (rj(a.say, {}) or {}) if a.say else {}
        loose = [m for m in asked if m.get("about") and not any(x["slide"] == m["slide"] and x["q"] == m["about"] for x in outcomes(ws))]
        if loose: sys.exit("not shown yet. They answered questions and haven't heard what you did with the answers. Run `ST decided` for:\n- " + "\n- ".join('slide %s: "%s"' % (m["slide"], m["about"]) for m in loose))
        asked = [m for m in asked if not m.get("about")] + [m for m in asked if m.get("about")]
        new9 = moved_on(ws, a.pdf) if old and said else {}       # one slide at a time is fine: what they asked elsewhere stays on the list
        key = lambda m: "deck" if m["slide"] is None else str(m["slide"])            # no slide: it's about the whole deck
        later = [m for m in asked if not m.get("about") and new9 and not said.get(key(m)) and m["slide"] not in new9]; asked = [m for m in asked if m not in later]
        quiet = sorted({key(m) for m in asked if not m.get("about") and not said.get(key(m))})
        if quiet: sys.exit("not shown yet. They asked for changes in the chat: %s. Answer each in --say, a JSON file like {\"4\": \"The chart leads now, and the three bullets are gone.\", \"deck\": \"Half the slides are light now.\"}" % ", ".join("the whole deck (\"deck\")" if k == "deck" else "slide " + k for k in quiet))
        bad = [] if a.same_is_right else same_again(ws, a.pdf, asked)
        if old and not a.same_is_right and moved_on(ws, a.pdf):
            import hashlib
            if (rj(S(ws, "compare.json"), {}) or {}).get("pdf") != hashlib.md5(open(a.pdf, "rb").read()).hexdigest():
                sys.exit("not shown yet. Run compare on this PDF first, and look at the picture it makes")
            was = os.path.join(S(ws, "history"), str(history.entries(ws)[-1]["v"]), "deck.pdf"); bad += worse(ws, a.pdf, a.pptx, moved_on(ws, a.pdf), was)
        if bad: sys.exit("not shown yet:\n- " + "\n- ".join(bad) + "\nOnly if one of these is truly what they asked for, run it again with --same-is-right")
        kept = [] if old else as_is.review(ws, a.pdf)         # last, so it only runs on a deck that passes everything else
        bad = [r for r in kept if r["bad"] and not as_is.stuck(r)]
        if bad: sys.exit("not shown yet. You told them these slides are good, and the original is still the better one:\n- " + "\n- ".join(as_is.lines(bad)) + "\n" + as_is.FIX)
        todo = rj(a.todo, {}) if a.todo else old.get("todo", {})
        wj(S(ws, "deck.json"), {"todo": todo, "pdf": os.path.abspath(a.pdf), "pptx": os.path.abspath(a.pptx) if a.pptx else None,
                                "note": a.note, "version": old.get("version", 0) or 1, "at": time.time(), "still": [m["ts"] for m in later]})
        ans = {str(m["slide"]): next(x["why"] for x in outcomes(ws) if x["slide"] == m["slide"] and x["q"] == m["about"]) for m in asked if m.get("about")}
        v = history.save(ws, titles_of(a.pptx) if a.pptx else [], a.note or ("First version" if not old else said.get("deck", "")), "me", {**ans, **said})["v"]
        set_status(ws, "Version %d is ready" % v, "ready")
        if said: say(ws, said)
        for r in kept:
            if as_is.stuck(r): say(ws, {str(r["slide"]): "Your original of this one may still be the stronger version. Compare the two, and tell us if you want it closer to yours."})
        if kept: print("\n".join(as_is.lines(kept)))
        if later:
            set_status(ws, "Now slide %s" % later[0]["slide"] if later[0]["slide"] else "Now the whole deck", "revising"); print("Shown. Still to do, now: " + "; ".join('%s, "%s"' % ("slide %s" % m["slide"] if m["slide"] else "the whole deck", m["text"][:80]) for m in later))
        if owed: print("Their old deck had links this one still lacks. Put them back when you next touch those slides:\n- " + "\n- ".join(owed))
        bare = typed_links(a.pdf)
        if bare: print("Shown. These addresses are typed but nobody can click them, so make them links next time you touch the deck: " + ", ".join("%s (slide %d)" % (t, n) for n, t in bare[:12]))
    elif a.cmd == "keep":
        if not a.pdf:
            rows = as_is.measure(ws); print("\n".join(rows) if rows else "no slide to keep as it is"); return
        import fitz
        have = [int(x) for x in re.findall(r"\d+", a.slides or "")]; n = len(fitz.open(a.pdf))
        if have and len(have) != n: sys.exit("--slides needs one plan number for each of the %d pages, in the order they are in the file" % n)
        if not have and n < len(((rj(S(ws, "approved.json")) or rj(S(ws, "story.json")) or {}).get("slides")) or []): sys.exit("say which plan slides are in this file, in order: --slides 4,7")
        rows = as_is.review(ws, a.pdf, have); print("\n".join(as_is.lines(rows)) if rows else "none of these is a slide to keep as it is")
        if any(r["bad"] for r in rows): sys.exit(as_is.FIX)
    elif a.cmd == "compare":
        if not rj(S(ws, "deck.json")): sys.exit("nothing to compare with yet")
        keep_first(ws); out, bad = compare(ws, a.pdf, a.pptx)
        print("Look at " + out + " at full size. For each slide: does it do what they asked? Is it clearly better than the one before, not just different? "
              "Does it still look like their style and belong between its neighbours? Is everything good about the old one still there? If any answer is no, redo it before you publish.")
        if bad: print("These got worse:\n- " + "\n- ".join(bad))
    elif a.cmd == "links":
        if a.leave:
            hit = next(((n, u) for n, u in old_links(ws) if same_link(u) == same_link(a.leave)), None)
            if not hit: sys.exit("their deck has no link to that address")
            if len(a.why.split()) < 3: sys.exit("say why in a plain sentence: the founder reads it")
            rows = rj(S(ws, "links-left.json"), []) or []
            if same_link(hit[1]) not in {same_link(x["url"]) for x in rows}:
                wj(S(ws, "links-left.json"), rows + [{"url": hit[1], "from": hit[0], "why": a.why}])
                say(ws, {"deck": "We left out a link from slide %d of your old deck, %s. %s" % (hit[0], hit[1], a.why)})
            print("noted, and the founder will see it with all the slides"); return
        og = their_deck(ws) or {}
        if not og.get("pdf"): sys.exit("no deck to read links from")
        for n, u in old_links(ws): print("slide %d links to %s" % (n, u))
        for n, t in typed_links(og["pdf"]): print("slide %d has %s typed as plain words, not a link" % (n, t))
        if not old_links(ws) and not typed_links(og["pdf"]): print("no links in their deck")
    elif a.cmd == "decided":
        rows = rj(a.file)
        bad = decided(ws, rows) if rows else ["no such file, or it isn't JSON"]
        if bad: sys.exit("not saved:\n- " + "\n- ".join(bad))
        if not inbox_state(ws)[1]: set_status(ws, "Your deck is ready", "ready")
        print("saved")
    elif a.cmd == "say":
        say(ws, {a.slide: a.text})
    elif a.cmd == "stop":
        worker.stop(ws)
        info = running(ws)
        if info:
            os.kill(info["pid"], signal.SIGTERM)
        print("stopped")


if __name__ == "__main__":
    main()
