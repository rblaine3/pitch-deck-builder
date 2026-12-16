"""Turns a background run's own event stream into what the page shows while it works: which slide is open, which page of
their site, what is being written. Only things that really happened, in plain words. Nothing here leaves the computer.
"""
import json, os, re, time
from urllib.parse import urlparse

SLIDE = re.compile(r"original/slide-0*(\d+)\.(?:jpg|png)")
QUOTE = r"""["']"""
STYLE = re.compile(r"""["'](?:editorial|desk|poster|cinematic|product|sheet)["']""")
KEYS = r'"(?:content|command|new_string)"\s*:\s*"'


def objects(text):
    """The finished items of a "slides" list that may still be half written."""
    m = re.search(QUOTE + r"slides" + QUOTE + r"\s*:\s*\[", text); out = []
    if not m: return out
    i, dec = m.end(), json.JSONDecoder()
    while True:
        while i < len(text) and text[i] in " \n\r\t,": i += 1
        try: x, i = dec.raw_decode(text, i)
        except ValueError: return out
        if not isinstance(x, dict): return out
        out.append(x)


CALLS = ("Keep", "Trim", "Rework", "Redo", "Merge", "Split", "Move", "Cut")


def part(t):
    """One slide of the read that is still being written: its first lines, and the notes on it that are already whole."""
    n = re.match(r'\{\s*"n"\s*:\s*(\d+)\s*,', t)
    if not n: return None
    dec = json.JSONDecoder(); x = {"n": int(n.group(1)), "notes": []}; head, _, tail = t.partition('"notes"')
    for k in ("call", "title", "take", "skim"):
        v = re.search(r'"%s"\s*:\s*("(?:[^"\\]|\\.)*")' % k, head)
        if v:
            try: x[k] = json.loads(v.group(1))
            except ValueError: pass
    j = tail.find("[") + 1
    while j:
        while j < len(tail) and tail[j] in " \n\r\t,": j += 1
        try: o, j = dec.raw_decode(tail, j)
        except ValueError: break
        if not isinstance(o, dict): break
        x["notes"].append(o)
    return x


def slide_notes(text):
    """Every slide of the read in this text, finished or half written. It's found by its shape, so it doesn't matter
    which file it's going into or whether it's wrapped in a script."""
    out, end, dec = {}, 0, json.JSONDecoder()
    at = [m.start() for m in re.finditer(r'\{\s*"n"\s*:\s*\d+\s*,', text)]
    for k, i in enumerate(at):
        if i < end: continue
        try: x, end = dec.raw_decode(text, i)
        except ValueError: x = part(text[i:at[k + 1] if k + 1 < len(at) else None])
        if x and x.get("call") in CALLS: x.setdefault("notes", []); out[x["n"]] = x
    return out


def unfinished(buf):
    """The text inside a tool call that is still arriving."""
    m = re.search(KEYS, buf)
    if not m: return ""
    t = buf[m.end():]
    for cut in range(0, 7):
        try: return json.loads('"' + (t[:-cut] if cut else t) + '"', strict=False)
        except ValueError: continue
    end = re.search(r'(?<!\\)(?:\\\\)*"', t)
    try: return json.loads('"' + t[:end.end() - 1] + '"', strict=False) if end else ""
    except ValueError: return ""


def got_path(buf): return re.search(r'"file_path"\s*:\s*"[^"]*"', buf)


class Live:
    def __init__(self, path):
        self.path, self.steps, self.slide, self.plan, self.marks = path, [], None, [], {}
        self.looked, self.styles = set(), 0
        self.buf, self.tool, self.seen, self.dirty, self.saved = "", None, 0, False, 0

    def say(self, text, slide=None):
        if slide: self.slide = slide
        if not self.steps or self.steps[-1]["text"] != text:
            self.steps = [s for s in self.steps if s["text"] != text][-9:] + [{"text": text, "at": time.time(), "slide": slide}]
        self.dirty = True

    def save(self, force=False):
        if not self.dirty or not force and time.time() - self.saved < .4: return
        with open(self.path + ".tmp", "w") as f: json.dump({"steps": self.steps, "slide": self.slide, "plan": self.plan, "marks": [self.marks[n] for n in sorted(self.marks)],
                                                            "looked": sorted(self.looked), "styles": self.styles}, f)
        os.replace(self.path + ".tmp", self.path); self.dirty, self.saved = False, time.time()

    # ---------- what one finished action means ----------
    def opened(self, path):
        m = SLIDE.search(path); n = os.path.basename(path)
        if m: self.say("Looking at slide %s" % m.group(1), int(m.group(1)))
        elif n == "squint.png": self.say("Skimming it like a busy investor")
        elif n == "marks.png": self.say("Checking my red pen landed in the right places")
        elif "/studio/site/" in path: self.say("Looking through your website")
        elif "/studio/uploads/" in path: self.say("Opening %s" % n)
        elif n in ("reading.md", "playbook.md", "best-practices.md"): self.say("Going over what investors look for")
        elif n in ("styles.md", "design-bar.md", "craft.md"): self.say("Going over what makes a deck look good")
        elif n == "reply.json": self.say("Reading your replies")
        elif re.search(r"slide-0*(\d+)\.(png|jpg)$", n):
            g = os.path.basename(os.path.dirname(path)); self.say("Checking slide %s%s up close" % (re.search(r"slide-0*(\d+)", n).group(1), " of style " + g.upper() if len(g) == 1 else ""))
        elif re.search(r"\.(png|jpe?g|webp)$", n) and not n.startswith("sheet"): self.say("Choosing pictures")

    def ran(self, cmd):
        m = re.search(r"studio\.py['\"]?\s+(\w+)|\bST\s+(\w+)", cmd); what = m and (m.group(1) or m.group(2))
        s = SLIDE.findall(cmd)
        if what == "squint": self.say("Squinting at every slide to see what stands out")
        elif what == "read": self.say("Marking up your slides")
        elif what == "site": self.say("Opening your website")
        elif what == "marks": self.say("Marking up my own slides")
        elif s: self.say("Looking at slide %s" % s[-1], int(s[-1]))
        elif re.search(r"get_text|pdftotext", cmd): self.say("Reading every word")
        elif re.search(r"(build|look)\w*\.py|soffice", cmd): self.say("Building the slides")
        elif re.search(r"\bcurl\b|\bffmpeg\b", cmd): self.say("Pulling pictures from your website")

    def used(self, name, x):
        if name in ("Read", "Bash", "shell"):
            new = {int(n) for n in SLIDE.findall(str(x.get("file_path") or x.get("command") or ""))} - self.looked
            if new: self.looked |= new; self.dirty = True
        if name == "Read": self.opened(x.get("file_path", ""))
        elif name in ("Bash", "shell"): self.ran(x.get("command", ""))
        elif name == "WebFetch":
            u = urlparse(x.get("url", "")); p = u.path.strip("/")
            self.say("Reading %s%s" % (u.netloc.replace("www.", ""), "/" + p if 0 < len(p) < 28 else ""))
        elif name == "WebSearch" and x.get("query"): self.say("Looking up “%s”" % x["query"][:60])

    def writing(self, where, text):
        """Partway through writing something the founder is about to see."""
        if re.search(r"story\.json", where):
            got = [s for s in objects(text) if s.get("title")]
            if len(got) > len(self.plan) or got and not self.plan: self.plan = got; self.dirty = True
            self.say("Writing slide %d of the new plan" % (len(got) + 1) if got else "Working out the order of the new deck")
        elif re.search(r"deck\.md", where): self.say("Writing the words for each slide")
        elif re.search(r"(build|look)\w*\.py", where): self.say("Drawing the slides")

    # ---------- the stream ----------
    def feed(self, line):
        try: d = json.loads(line)
        except ValueError: return
        if not isinstance(d, dict) or d.get("parent_tool_use_id"): return
        t = d.get("type")
        if t == "stream_event":
            e = d.get("event") or {}; k = e.get("type")
            if k == "content_block_start":
                b = e.get("content_block") or {}; self.tool = b.get("name") if b.get("type") == "tool_use" else None; self.buf, self.seen = "", 0
            elif k == "content_block_delta" and self.tool in ("Write", "Edit", "Bash"):
                self.buf += (e.get("delta") or {}).get("partial_json") or ""
                if len(self.buf) - self.seen > 160: self.peek()
            elif k == "content_block_stop":
                if self.tool in ("Write", "Edit", "Bash"): self.peek()
                self.tool = None
        elif t == "assistant":
            for b in (d.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use": self.used(b.get("name"), b.get("input") or {})
        elif t in ("item.started", "item.completed"):                      # Codex
            i = d.get("item") or {}; k = i.get("type")
            if k == "command_execution" and t == "item.started": self.used("shell", {"command": str(i.get("command", ""))})
            elif k == "web_search" and i.get("query"): self.used("WebSearch", i)
            elif k == "file_change":
                for c in i.get("changes") or []: self.writing(c.get("path", ""), "")
        self.save()

    def peek(self):
        self.seen = len(self.buf); text = unfinished(self.buf)
        if not got_path(self.buf) and self.tool != "Bash": return
        got = slide_notes(text)
        if got:
            if any(self.marks.get(n) != x for n, x in got.items()): self.marks.update(got); self.dirty = True
            return self.say("Writing my notes on slide %d" % list(got)[-1], list(got)[-1])
        if "options" in text or "options" in self.buf[:300]:
            k = min(6, len(STYLE.findall(text)))
            if k: self.say("Designing style %s" % "ABCDEF"[k - 1])
            if k > self.styles: self.styles = k; self.dirty = True
        if self.tool == "Bash":
            m = re.search(r"(?:>|open\(|write_text|dump)[^\n]{0,80}?([\w./-]*(?:story|read[\w-]*)\.json|deck\.md|(?:build|look)\w*\.py)", text)
            where = m.group(1) if m else ""
        else:
            m = re.search(r'"file_path"\s*:\s*"([^"]*)"', self.buf); where = m.group(1) if m else ""
        if where: self.writing(where, text)


def follow(log, path, running):
    """Read the run's log as it grows, until the run ends."""
    live = Live(path); rest = ""
    with open(log, errors="replace") as f:
        while True:
            on = running(); chunk = f.read()
            if chunk:
                lines = (rest + chunk).split("\n"); rest = lines.pop()
                for l in lines: live.feed(l)
            live.save()
            if not on: break
            time.sleep(.3)
    live.save(True)


def said(out):
    """What the agent itself reported, without the founder's deck or anything the agent read in between."""
    keep = []
    for l in out.splitlines():
        try: d = json.loads(l)
        except ValueError: keep.append(l); continue
        if not isinstance(d, dict): continue
        if d.get("type") == "result": keep.append("%s %s %s" % (d.get("subtype"), d.get("result") if d.get("is_error") or d.get("subtype") != "success" else "", d.get("errors") or ""))
        elif d.get("type") in ("error", "turn.failed"): keep.append(json.dumps(d))
    return "\n".join(keep)
