"""Every version of the finished deck, kept on the founder's computer, for the whole deck and for each slide.

A version is saved whenever the agent publishes, the founder edits words, or something is brought back. Nothing is ever lost:
bringing an old one back adds a new version on top. Files are in <workspace>/studio/history/<version>/:
deck.pptx, deck.pdf, slide-NN.jpg for the slides that changed, and work/ with the scripts that built it."""
import copy, hashlib, json, os, re, shutil, time

KEEP = 40                      # versions kept; the first one always stays
_p = lambda ws, *a: os.path.join(ws, "studio", *a)


def rj(p, d=None):
    try:
        with open(p) as f: return json.load(f)
    except (OSError, ValueError): return d


def wj(p, x):
    with open(p + ".tmp", "w") as f: json.dump(x, f, indent=1)
    os.replace(p + ".tmp", p)


def entries(ws): return rj(_p(ws, "history", "index.json"), []) or []


def _pages(pdf):
    """A fingerprint of each page, and one without its bottom edge, so a new page number alone doesn't count as a change."""
    import fitz
    out = []
    with fitz.open(pdf) as d:
        for p in d:
            m = p.get_pixmap(matrix=fitz.Matrix(.5, .5)); b = m.samples
            out.append([hashlib.md5(b).hexdigest(), hashlib.md5(b[:int(m.height * .9) * m.stride]).hexdigest()])
    return out


def _who_is_who(was, pages, titles):
    """Give each slide the name it had before, so its history follows it when slides are added, cut or moved."""
    ids, left = [None] * len(pages), list(range(len(was["ids"]))) if was else []
    def take(test):
        for i in range(len(pages)):
            if ids[i] is None:
                j = next((j for j in sorted(left, key=lambda j: abs(j - i)) if test(i, j)), None)
                if j is not None: ids[i] = was["ids"][j]; left.remove(j)
    if was:
        take(lambda i, j: pages[i][1] == was["pages"][j][1])
        take(lambda i, j: bool(titles[i]) and titles[i] == was["titles"][j])
        take(lambda i, j: i == j)
    new = max(was["ids"] + [was.get("top", 0)]) if was else 0
    for i in range(len(ids)):
        if ids[i] is None: new += 1; ids[i] = new
    return ids, new


def save(ws, titles, why="", who="me", said=None, edit=None):
    """Keep the deck as it is now. `said` is {slide number: what changed}; `edit` is the slide whose words they just typed."""
    import fitz
    d, all_ = rj(_p(ws, "deck.json")), entries(ws); was = all_[-1] if all_ else None; said = said or {}
    pages = _pages(d["pdf"]); titles = (titles + [""] * len(pages))[:len(pages)]; ids, top = _who_is_who(was, pages, titles)
    old = dict(zip(was["ids"], was["pages"])) if was else {}; at = {x: i for i, x in enumerate(was["ids"])} if was else {}
    changed = [i for i, x in enumerate(ids) if x not in old or (old[x] != pages[i] if at[x] == i else old[x][1] != pages[i][1])]
    if was and not changed and ids == was["ids"] and not edit and who == "you": return was
    again = bool(was and edit and was.get("edit") == ids[edit - 1] and time.time() - was["at"] < 300 and len(all_) > 1)      # typing for a while is one version, not ten
    if again: all_.pop()
    v = was["v"] if again else max(was["v"] + 1 if was else 1, d.get("version", 1) if not was else 1)
    box = _p(ws, "history", str(v)); os.makedirs(box, exist_ok=True)
    shutil.copy(d["pdf"], os.path.join(box, "deck.pdf"))
    if d.get("pptx"): shutil.copy(d["pptx"], os.path.join(box, "deck.pptx"))
    if who == "me":                                        # the scripts behind it, so bringing a slide back survives the next rebuild
        for base, dirs, files in os.walk(os.path.join(ws, "pptx")):
            dirs[:] = [x for x in dirs if not x.startswith((".", "__"))]
            for f in files:
                p = os.path.join(base, f)
                if f.endswith((".py", ".json", ".md")) and os.path.getsize(p) < 400000:
                    t = os.path.join(box, "work", os.path.relpath(p, ws)); os.makedirs(os.path.dirname(t), exist_ok=True); shutil.copy(p, t)
    with fitz.open(d["pdf"]) as doc:
        for i in changed:
            z = 1280 / doc[i].rect.width; doc[i].get_pixmap(matrix=fitz.Matrix(z, z)).save(os.path.join(box, "slide-%02d.jpg" % (i + 1)), jpg_quality=86)
    e = {"v": v, "at": time.time(), "who": who, "why": why, "ids": ids, "top": top, "pages": pages, "titles": titles, "todo": d.get("todo") or {},
         "slides": {str(ids[i]): {"n": i + 1, "why": said.get(str(i + 1), "")} for i in changed}}
    if edit: e["edit"] = ids[edit - 1]
    if again: e["slides"] = {**was["slides"], **e["slides"]}
    all_.append(e)
    while len(all_) > KEEP:
        gone = all_.pop(1)                                 # its pictures move up to the next version that still shows them
        for x, s in gone["slides"].items():
            nxt = all_[1]
            if x in nxt["slides"] or int(x) not in nxt["ids"]: continue
            src, to = _p(ws, "history", str(gone["v"]), "slide-%02d.jpg" % s["n"]), {"n": nxt["ids"].index(int(x)) + 1, "why": s["why"]}
            if os.path.exists(src): shutil.move(src, _p(ws, "history", str(nxt["v"]), "slide-%02d.jpg" % to["n"])); nxt["slides"][x] = to
        shutil.rmtree(_p(ws, "history", str(gone["v"])), ignore_errors=True)
    os.makedirs(_p(ws, "history"), exist_ok=True); wj(_p(ws, "history", "index.json"), all_)
    d = rj(_p(ws, "deck.json")); d["version"], d["by"] = v, who; wj(_p(ws, "deck.json"), d)
    return e


def view(ws, url):
    """For the page: every version, oldest first, with a picture of each slide as it was."""
    pic, out = {}, []
    for e in entries(ws):
        for x, s in e["slides"].items(): pic[x] = url(_p(ws, "history", str(e["v"]), "slide-%02d.jpg" % s["n"]))
        out.append({"v": e["v"], "at": e["at"], "who": e["who"], "why": e["why"], "ids": e["ids"], "slides": {x: s["why"] for x, s in e["slides"].items()},
                    "pics": [pic.get(str(x), "") for x in e["ids"]]})
    return out


# ---------- bringing one slide back into today's PowerPoint ----------
def _put_slide(old, i, prs, n):
    """Replace slide n of prs with slide i of old: its shapes, pictures, charts and notes. Both count from 1."""
    import io
    from pptx.opc.package import Part, _Relationship
    from pptx.opc.packuri import PackURI
    src, dst, pkg = old.slides[i - 1].part, prs.slides[n - 1].part, prs.part.package
    kind = lambda r: r.reltype.rsplit("/", 1)[-1]
    notes = old.slides[i - 1].notes_slide.notes_text_frame.text if old.slides[i - 1].has_notes_slide else None
    layouts = {str(l.part.partname): l.part for m in prs.slide_masters for l in m.slide_layouts}
    for rid in [k for k, r in dst.rels.items() if kind(r) not in ("slideLayout", "notesSlide")]: dst.rels.pop(rid)
    def clone(part, link):
        """Copy a part and everything it points at. `link` ties it in first, so the next name picked is free."""
        if "image" in part.content_type and not part.rels: return link(pkg.get_or_add_image_part(io.BytesIO(part.blob)))
        name = re.sub(r"\d*(\.\w+)$", r"%d\1", str(part.partname))
        new = Part(pkg.next_partname(name), part.content_type, pkg, part.blob); rid = link(new)
        for k, r in part.rels.items():                     # same ids inside, because its contents refer to them
            put = lambda t, k=k, r=r: new.rels._rels.__setitem__(k, _Relationship(new.partname.baseURI, k, r.reltype, "External" if r.is_external else "Internal", t))
            put(r.target_ref) if r.is_external else clone(r.target_part, put)
        return rid
    ids = {}
    for k, r in src.rels.items():
        if kind(r) == "notesSlide": continue
        if r.is_external: ids[k] = dst.relate_to(r.target_ref, r.reltype, is_external=True)
        elif kind(r) == "slideLayout":
            to = layouts.get(str(r.target_part.partname))
            if to is not None:
                for q in [q for q, x in dst.rels.items() if kind(x) == "slideLayout"]: dst.rels.pop(q)
                ids[k] = dst.relate_to(to, r.reltype)
        elif kind(r) == "slide": ids[k] = dst.relate_to(dst, r.reltype)
        elif kind(r) == "image":
            ids[k] = dst.relate_to(pkg.get_or_add_image_part(io.BytesIO(r.target_part.blob)), r.reltype) if not r.target_part.content_type.endswith("svg+xml") else clone(r.target_part, lambda t, r=r: dst.relate_to(t, r.reltype))
        else: ids[k] = clone(r.target_part, lambda t, r=r: dst.relate_to(t, r.reltype))
    new = copy.deepcopy(src._element); R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    for e in new.iter():
        for a, val in list(e.attrib.items()):
            if a.startswith(R) and val in ids: e.set(a, ids[val])
    now = dst._element
    for c in list(now): now.remove(c)
    for c in list(new): now.append(c)
    for a, val in new.attrib.items(): now.set(a, val)
    if notes is not None: prs.slides[n - 1].notes_slide.notes_text_frame.text = notes


def bring_back(ws, v, slide, render, titles):
    """The whole deck as it was in version v, or only one slide of it (its number today). Returns what to tell the agent."""
    import fitz
    d, all_ = rj(_p(ws, "deck.json")), entries(ws); e = next((x for x in all_ if x["v"] == int(v)), None)
    if not e: raise ValueError("that version isn't kept any more")
    box = _p(ws, "history", str(e["v"]))
    if slide is None:
        shutil.copy(os.path.join(box, "deck.pdf"), d["pdf"])
        if d.get("pptx"): shutil.copy(os.path.join(box, "deck.pptx"), d["pptx"])
        d["todo"] = e["todo"]; wj(_p(ws, "deck.json"), d); os.utime(d["pdf"])
        save(ws, e["titles"], "You went back to version %d" % e["v"], "you", {str(i + 1): "You went back to version %d" % e["v"] for i in range(len(e["ids"]))})
    else:
        x = all_[-1]["ids"][slide - 1]
        if x not in e["ids"]: raise ValueError("this slide wasn't in that version")
        at = e["ids"].index(x) + 1
        if not d.get("pptx"): raise ValueError("this deck has no PowerPoint to change")
        from pptx import Presentation
        prs = Presentation(d["pptx"]); _put_slide(Presentation(os.path.join(box, "deck.pptx")), at, prs, slide)
        tmp = _p(ws, "back-tmp"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
        try:
            f = os.path.join(tmp, "deck.pptx"); prs.save(f); render(f, tmp); pdf = os.path.join(tmp, "deck.pdf")
            # nothing is replaced until the rebuilt slide is seen to match the old one, and the others are untouched
            small = lambda p, i: (lambda doc: doc[i - 1].get_pixmap(matrix=fitz.Matrix(96 / doc[i - 1].rect.width, 96 / doc[i - 1].rect.width)).samples)(fitz.open(p))
            off = lambda a, b: sum(abs(p - q) for p, q in zip(a, b)) / max(1, len(a))
            if off(small(pdf, slide), small(os.path.join(box, "deck.pdf"), at)) > 6: raise ValueError("it didn't come back looking right, so nothing was changed")
            shutil.copy(f, d["pptx"]); shutil.copy(pdf, d["pdf"])
        finally: shutil.rmtree(tmp, ignore_errors=True)
        save(ws, titles(d["pptx"]), "You brought back slide %d from version %d" % (slide, e["v"]), "you", {str(slide): "You brought back version %d" % e["v"]})
    made = next((x for x in reversed(all_) if x["v"] <= e["v"] and os.path.isdir(_p(ws, "history", str(x["v"]), "work"))), None)
    return {"type": "restore", "slide": slide, "version": e["v"], "pptx": os.path.join(box, "deck.pptx"), "source": _p(ws, "history", str(made["v"]), "work") if made else None}
