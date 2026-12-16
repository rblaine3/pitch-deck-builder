# Pitch Deck Builder

Turn the pitch deck you have into one investors want to read. It runs in your own Claude Code or Codex, and you get back a PowerPoint you can edit.

![The first page: drop your deck](docs/studio.png)

## Install

Paste this into Claude Code or Codex:

> Install the pitch-deck-builder skill from https://github.com/rblaine3/pitch-deck-builder and run its setup.

Then start a new chat and say:

> Make a pitch deck for my company

A page opens in your browser. Drop in your deck (PDF or PowerPoint), and everything else happens there. No deck yet? Start from your website.

### You need

- A Mac. (Linux should work but hasn't been tested. Windows isn't supported.)
- [Claude Code](https://claude.com/claude-code) or [Codex](https://openai.com/codex/), signed in to your own plan.
- [LibreOffice](https://www.libreoffice.org/download/), which is free. It draws the slides so they can be checked. Setup tells you if it's missing.
- Python 3.9 or newer. Setup adds the packages it needs in a folder of their own.

<details>
<summary>Install it by hand</summary>

```sh
git clone https://github.com/rblaine3/pitch-deck-builder ~/pitch-deck-builder
python3 ~/pitch-deck-builder/present/studio.py setup
```

Setup links the folder into `~/.claude/skills` and `~/.codex/skills`, whichever you have, and says what's missing. It's safe to run again. To update, run `git -C ~/pitch-deck-builder pull`. To remove it, delete those links, the folder and `~/.cache/pitch-deck`.

</details>

## What happens

1. **Upload.** Add your deck, then pick who does the work: Claude (Sonnet, Opus or Fable) or Codex (Sol, Terra or Astra).
2. **Feedback.** It marks up every slide the way an investor would: what works, what to fix, what's missing. It asks about anything only you know.
3. **Plan.** It works out your pitch, then shows you the new deck as a list of slides. Change anything before it's designed.
4. **Design.** Pick how your slides look (your current look cleaned up, or new ones), then a cover and an ending.
5. **Final deck.** Click any words to change them, ask for changes on any slide, go back to an earlier version, and download it.

Slides that are already good keep their layout, and it won't make up numbers: what it doesn't know, it asks you.

You get an editable PowerPoint with speaker notes (it opens in Google Slides and Keynote too), a PDF, and a text version for investors who use AI to read decks.

![Feedback on a made-up company's deck](docs/feedback.png)

## Time and cost

A full deck took 35 to 50 minutes in our tests, and you can leave it running. There's nothing to pay us. It uses your own Claude or Codex plan, and a full deck uses a lot of it: our test decks on Claude Opus came to about $7 to $12 at API prices. On a smaller plan you may hit your limit partway. It picks up where it stopped when you come back.

## Privacy

The page runs on your computer and only your computer can open it. There's no account and no server of ours, and your deck never comes to us. Claude or Codex does read it, under your own account and their terms. It also opens your website and searches the web for things like competitors, market sizes and pictures.

Decks are saved in a `decks` folder where you started the chat.

## Check before you send it

It gets things wrong. Read every number, source and claim before an investor does, especially the market size, which is an estimate. Pictures it finds online have their own licenses; the sources are in the speaker notes.

## For people who want to change it

- `SKILL.md` is the process the agent follows.
- `references/` is the judgment: how to read a deck, work out the message, size a market, and design slides.
- `assets/` draws and checks the slides. `python3 assets/template.py` builds a sample deck to test your setup.
- `present/` is the page.
- Put your own notes and rules in a `private/` folder next to `SKILL.md`, starting with `local.md`. They override the defaults, and git ignores them.

If an app is somewhere unusual, set `PITCH_DECK_SOFFICE` or `PITCH_DECK_CHROME` to its path. Chrome or Edge is only used to draw icons.

## Credit

Made by [TNT](https://tnt.so). MIT licensed. Icons are from [Lucide](https://lucide.dev) (ISC).

PowerPoint is a trademark of Microsoft, Google Slides of Google and Keynote of Apple. This project isn't affiliated with them.
