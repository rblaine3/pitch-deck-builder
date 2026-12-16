"""Makes the skill run on a computer it has never been on. The Python packages go in a folder of their own
(~/.cache/pitch-deck/python-3.x), so nothing already on the computer changes."""
import importlib, os, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
SKILL = HERE.parent
FOLDER = pathlib.Path(os.environ.get("PITCH_DECK_CACHE") or pathlib.Path.home() / ".cache/pitch-deck") / ("python-%d.%d" % sys.version_info[:2])
NEEDS = ("pptx", "fitz", "PIL", "lxml")


def _missing():
    out = []
    for m in NEEDS:
        try: importlib.import_module(m)
        except ImportError: out.append(m)
    return out


def use():
    """Let this program, and any it starts, find the packages set up earlier."""
    if FOLDER.is_dir():
        f = str(FOLDER)
        if f not in sys.path: sys.path.append(f)
        was = os.environ.get("PYTHONPATH", "")
        if f not in was.split(os.pathsep): os.environ["PYTHONPATH"] = os.pathsep.join([x for x in (was, f) if x])
        importlib.invalidate_caches()


def packages():
    """Install whatever Python packages are missing, once. Returns an error in plain words, or None."""
    use()
    if not _missing(): return None
    print("Setting up, once. This takes a minute...", file=sys.stderr, flush=True)
    r = subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--upgrade", "--target", str(FOLDER),
                        "-r", str(SKILL / "requirements.txt")], capture_output=True, text=True)
    use(); left = _missing()
    if left: return "couldn't install the Python packages (%s):\n%s" % (", ".join(left), (r.stderr or r.stdout).strip()[-600:])


def office():
    """LibreOffice turns the PowerPoint into pictures, so every slide can be checked. Returns what to do when it isn't here, or None."""
    import pptx_kit
    try: pptx_kit.soffice(); return None
    except RuntimeError:
        how = "brew install --cask libreoffice" if sys.platform == "darwin" else "sudo apt install libreoffice-impress"
        return ("LibreOffice isn't on this computer, and the new deck can't be drawn without it. It's free. Ask the person if you may install it, "
                "then run: %s\n(or they can download it: https://www.libreoffice.org/download/)" % how)


def link():
    """Put the skill where Claude Code and Codex look for skills. Never replaces something already there."""
    out = []
    for name, home in (("Claude Code", os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude"), ("Codex", os.environ.get("CODEX_HOME") or "~/.codex")):
        home = pathlib.Path(home).expanduser()
        if not home.is_dir(): continue
        at = home / "skills" / "pitch-deck-builder"
        if at.exists() and at.resolve() == SKILL: out.append("%s: ready" % name); continue
        if at.exists() or at.is_symlink(): out.append("%s: there's already a different pitch-deck-builder at %s, so it was left alone" % (name, at)); continue
        at.parent.mkdir(parents=True, exist_ok=True); at.symlink_to(SKILL, target_is_directory=True); out.append("%s: ready" % name)
    return out
