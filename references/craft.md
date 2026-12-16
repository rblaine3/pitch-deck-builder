# Craft: checkable rules from published design guides

Researched Dec 14, 2026. This file adds measurable craft rules to `design-bar.md` (the design decisions) and `styles.md` (directions). Where they differ, `design-bar.md` wins; the open differences are listed at the end. Units: the kit's canvas is 1600x900 px on a 13.333in slide, so **1px = 0.6pt and 1pt = 1.667px**.

## 1. Grid and spacing

- **Margins:** 80px left and right (the title already runs 80 to 1520), 64px top, 56px bottom. The design-bar's 40px is the hard floor for anything, not the working margin. Anthropic's pptx skill flags any element within 0.5in (60px) of an edge.
- **Columns:** 12 columns of 98px with 24px gutters across 1440px. Standard splits, all summing to 1440:
  - 6 + 6: 708 | 24 | 708
  - 7 + 5: 830 | 24 | 586
  - 8 + 4: 952 | 24 | 464
  - Column starts: 80, 202, 324, 446, 568, 690, 812, 934, 1056, 1178, 1300, 1422 (each column is 98px wide).
  - Photo that bleeds off one side: its inner edge sits on a column line, and the text keeps a full column or gutter of air. Photo x 1056 to 1600 (columns 9 to 12 plus the margin) with text in columns 1 to 8; or photo x 0 to 788 with text from 934. On a content slide the photo goes on the right so the title keeps its fixed x of 80.
- **Rows:** title zone y 64 to about 200; content zone y 224 to 836 (6 rows of 82px with 24px gutters); page number baseline about 860. A layout snaps its blocks to these lines.
- **Left edges:** count the distinct x positions where text starts on a slide. More than 3 means things are nudged, not placed. Every left edge sits on a column line.
- **Spacing scale (8px base):** 8, 16, 24, 32, 48, 64, 96, 128. Neighboring steps differ by at least 25% (Refactoring UI). No one-off values like 37 or 52.
- **Proximity:** space inside a group is at most half the space between groups. For example, a label sits 8 to 16px from its number, and groups sit 48px or more apart. A heading sits closer to what follows it than to what precedes it.
- **Block gaps:** at least 0.3in (36px) between separate blocks. Anthropic's pptx QA flags anything under that, and treats inconsistent gaps as a defect.
- **Title to content:** at least 48px from the title's last baseline to the top of the content.
- **Empty space:** leave at least a third of the content zone empty on text slides. Start with too much space and remove it (Refactoring UI); the reverse never happens.
- **Text boxes:** in python-pptx set all four insets to 0 (`margin_left = 0`, and so on) so the text's left edge is the box's left edge and aligns with shapes and photos (Anthropic pptx: `margin: 0` on text that must align). Turn off autofit; change the words, not the size (Butterick).

Sources: https://github.com/anthropics/skills/blob/main/skills/pptx/SKILL.md · https://rjseymour66.github.io/webdev/refactoring-ui/ (Refactoring UI summary) · https://practicaltypography.com/presentations.html · ~/.claude/skills/unslop/SKILL.md (4px-grid and grouping rules)

## 2. Type

**Scale.** Use one ratio. For decks, use 1.333 (perfect fourth); 1.25 (major third) suits text-heavy send decks. The refero type reference ranks 1.2 as the UI default, 1.25 editorial, 1.333 expressive, and 1.618 for heroes only.

| Role | 1.333 scale | px | Notes |
|---|---|---|---|
| Source, caption | 10.5pt | 17.5 | the floor |
| Body | 13.5 to 15pt | 22.5 to 25 | the same size on every slide (Butterick, Manypixels) |
| Row heading | 18pt | 30 | |
| Title | 24 to 32pt | 40 to 53 | one size deck-wide; Anthropic pptx's 36 to 44pt is for presented decks |
| Hero number | 64 to 110pt | 107 to 183 | one per slide, only on number slides |

- **Every size comes from the scale.** A size that isn't on it, like 16.5pt, is a defect. The refero audit caps a whole system at 8 sizes; per slide, the design-bar's three apply.
- **Title vs body:** the title is at least 1.6x the body size. Below about 1.3x, the hierarchy has to come from weight or color instead (Butterick's smallest visible step is for documents, not slides).
- **Line spacing.** Butterick's target is 120 to 145% of the point size. PowerPoint's "single" (`line_spacing = 1.0`) is already about 120% of the size, so:
  - Body: `line_spacing` 1.0 to 1.15.
  - Titles and hero numbers: 0.85 to 0.95. Large type needs less leading (Refactoring UI, Figma).
  - Never 1.5 or more.
- **Paragraph spacing:** use space between paragraphs (4 to 10pt, Butterick) or indents, never both. On slides, use `space_after` of 0.5 to 0.75 of the body size between rows of text.
- **Line length:** 45 to 75 characters (Refactoring UI; refero's maximum is 85). At 15pt body, 708px (6 columns) holds about 56 characters and 952px (8 columns) about 73. Paragraphs of two or more lines never span more than 8 columns.
- **Tracking.** In python-pptx it is set through the run's `spc` attribute, in hundredths of a point.
  - Body and labels: 0.
  - Display type from 32pt: -1% to -2% (about -0.3 to -0.6pt at 30pt).
  - All caps, when the brand demands them: +5 to 12% (Butterick), still capped at 1.5pt by the design-bar.
  - Small text never gets negative tracking (unslop).
- **Weights:** two, regular (400) plus one heavier (500 or 600) for titles and row heads. No 800 or 900. Thin weights (300 and under) only at 40pt and up. Manypixels warns thin type breaks on projectors and phones; refero says 300 is illegible below 16px.
- **Emphasis:** bold or italic, never both, and never underline (Butterick). Hierarchy comes from size and color before weight (unslop).
- **Pairing:** one family is ideal and two need a reason (refero, frontend-design). If you use two, make them structurally different (serif with sans, or grotesk with mono), give them similar x-heights, and keep each to fixed roles across the deck. Never two serifs or two grotesks.
- **Alignment:** set everything flush left except a single short statement or a lone number (Butterick, Datawrapper, Anthropic pptx). Never center lines over about 10 words.
- **Title punctuation:** titles and labels carry no final period (Anthropic pptx, unslop). Use sentence case, not Title Case, which anti-ai-slop lists as a deck tell.
- **Numerals.**
  - Use lining figures for stats.
  - Use tabular figures wherever numbers stack in a column or table, and right-align those columns (Refactoring UI). This is for tables of like figures; a short stat list of mixed units ($480K, 91 orders, 21 countries) under left-set headings stays left-aligned, or the left edge goes ragged.
  - Put a non-breaking space between a number and its unit ("10 MB").
  - Use an en dash for ranges ("2024–2026") and a true minus sign for negatives (Butterick).
  - Drop trailing zeros: 27%, not 27.0% (Datawrapper).
  - Abbreviate large numbers as $12.8M or 12.8k, not "in millions" (Datawrapper).
- **Typographic hygiene:** use curly quotes, one space after a period, a real ellipsis character, and no doubled spaces (Butterick). These separate set type from typed text.

Sources: https://practicaltypography.com/summary-of-key-rules.html · https://practicaltypography.com/line-spacing.html · https://practicaltypography.com/headings.html · https://practicaltypography.com/presentations.html · https://raw.githubusercontent.com/referodesign/refero_skill/f78b4eccf112d7a179b92afeafdd7e8684560ac2/references/typography.md · https://rjseymour66.github.io/webdev/refactoring-ui/ · https://www.manypixels.co/blog/presentations/pitch-deck-design · frontend-design SKILL.md (local plugin)

## 3. Color

- **Roles, not a palette list.** Name 4 to 6 values by job:
  - ground (their light, their dark and their strongest color; `styles.md`, "Through the deck");
  - ink (primary text);
  - secondary ink;
  - hairline;
  - one accent;
  - optionally a second data color.

  This follows frontend-design's "4–6 named hex values."
- **Build it from the brand.**
  1. The brand's most distinctive real color is the accent on calm slides and may flood the whole ground on the big ones.
  2. Neutrals come from one ramp of 8 to 10 steps, tinted 2 to 4% toward the brand hue, so the greys belong to the brand without reading as colored (Refactoring UI, unslop).
  3. A washed-out tint is the weak version of a brand color. Use the real color at full strength, or a true light or dark.
- **Shades of a brand color:** above 50% lightness, raise saturation so tints don't wash out. To lighten, rotate hue toward 60°, 180° or 300°; to darken, toward 0°, 120° or 240° (Refactoring UI).
- **How much accent.** By area:
  - These shares are for calm slides. On a full-color slide the brand color is the ground and black or white is the accent.
  - Neutral (ground plus ink): about 90% of the slide.
  - Accent: 10% or less.
  - The accent marks the one thing per slide: the hero number, the highlighted series, the kicker.
  - If the accent appears on more than 2 to 3 different elements on one slide, it has stopped meaning anything.

  Refactoring UI's 60/30/10 split assumes a separate primary brand color that slides rarely need.
- **Saturation order:** readers see the most saturated color first, then less saturated, then grey (Datawrapper). So exactly one element per slide gets the full-saturation accent.
- **Contrast:**
  - 4.5:1 for text under 18pt; 3:1 for 18pt and up and for chart marks (WCAG, cited by Refactoring UI and Manypixels).
  - Light grey on white fails both. Secondary ink should still be at least about 60% of primary's darkness (refero's floor).
  - In a dark room or on a projector, avoid pure black text on pure white (Butterick); a send deck read on laptops is fine.
- **Semantic colors** (green for good, red for bad) carry only that meaning, are toned into the palette, and never double as series colors (dataviz, unslop).
- **Never paste a stock palette.** Anthropic's own pptx skill ships "Midnight Executive" (navy), "Teal Trust", "Warm Terracotta", "Sage Calm" and "Berry & Cream". Those are exactly the palettes reviewers call AI-coded. Treat that list as a blocklist, not a menu.
- **Don't hit the next default either:**
  - Anti-ai-slop lists slate with sky or indigo accents, and warm near-black, as the AI fallback grounds.
  - Frontend-design lists a near-black ground with one acid-green or vermilion accent.

  A palette is right when it could not be swapped onto another company's deck.

Sources: https://rjseymour66.github.io/webdev/refactoring-ui/ · https://www.datawrapper.de/blog/emphasize-with-color-in-data-visualizations (via search summary) · https://github.com/anthropics/skills/blob/main/skills/pptx/SKILL.md · https://raw.githubusercontent.com/Vinayak-Shukla-03/anti-ai-slop/main/references/presentations.md · https://practicaltypography.com/presentations.html · frontend-design SKILL.md · ~/.claude/skills/unslop/SKILL.md

## 4. Imagery

**Scale and placement**
- **Scale contrast:** one image dominates. It takes at least 50% of the slide or bleeds. Any second image is at most a third of the hero's area. Two equal images side by side are allowed only as a before/after pair with identical framing.
- **Bleed means bleed.** A full-bleed image touches all four edges. A half-bleed touches three edges and meets the content at a column line. Never leave a 5 to 30px sliver between an image and the slide edge; that reads as a mistake, not a margin.
- **Insets align to the grid:** an inset photo's edges land on column and row lines, the same lines the text uses.
- **When to bleed and when to inset:**
  - Bleed when the picture is the argument or the mood: the cover, a reveal, a place.
  - Inset when the picture is evidence beside a claim: a product, a chart, a document.
  - A slide never mixes a bleed and a separate inset photo.
- **Make it big:** pick the single most dramatic image and blow it up rather than tiling several (Creative Bloq on editorial design).

**Cropping**
- **Crop out dead space:** remove everything that doesn't serve the story (CreativePro, "Crop out the Dead Stuff"). Use a tight crop for faces and reactions, and a wide one for scale and place.
- **Faces:**
  - Headshot sets share identical crop points: eyes at the same height (about 40% down the frame), heads the same size, the same tonal treatment.
  - Faces look into the slide, toward the text, never off the edge.
- **Resolution:** never upscale. Source pixels are at least the placed width in px times 2 (a full-bleed needs 3200px wide to survive zoom). A low-res image becomes a smaller inset, never a stretched bleed (Walsworth cropping rules).

**Product screenshots**
- **Crop to the proof.** Crop to the one region that proves the title, never the whole screen shrunk down. Test: the smallest UI text that matters must render at 10.5pt or more on the slide; if not, crop tighter (Manypixels, pravinkumar.co).
- **One screen, or a short sequence.** Use one large screenshot, or a three-step sequence that isolates the action, never a busy dashboard (Manypixels, citing YC's Kevin Hale).
- **Device frames:**
  - The default is none. Show the screen itself on the ground, edge-aligned to the grid.
  - Use a frame only when the device is part of the point (mobile-first, in-store hardware) and the screen inside stays legible.
  - Never use a fake browser chrome bar.
- **Annotate the screenshot.** One short label or leader saying why the region matters (Manypixels; the design-bar's callout rules apply).
- **Make it current and real.** The UI must match the current product (an investor who sees different UI in a demo loses trust) and use real data, never lorem or placeholder names.

**Stock photos:** no staged ones (handshakes, people at laptops, "technology"). Product, team, place or data first; a looked-up or generated picture is welcome when it shows this company's actual world (`styles.md`, "Pictures").

Sources: https://www.manypixels.co/blog/presentations/pitch-deck-design · https://www.creativebloq.com/inspiration/5-ways-to-use-images-more-effectively-in-editorial-design (search summary) · https://creativepro.com/beforeafter-design-tip-crop-out-the-dead-stuff/ (search summary) · https://www.walsworthyearbooks.com/top-10-essential-rules-for-good-photo-cropping/ (search summary) · https://screenhance.com/blog/pitch-deck-screenshot-guide (search summary)

## 5. Data graphics

**Highlight and color**
- **Grey first, then promote.** Draw every series in secondary grey, then give the accent to only the one series or bar the title is about (Datawrapper).
  - With 2 to 4 series that all matter, use shades of one hue, not different hues.
  - Past 4, fold the tail into "Other" or use small multiples (Datawrapper, dataviz).
- **Sequential vs diverging:** sequential data is one hue from light to dark. Diverging data is two opposite hues (warm and cool) with a neutral grey midpoint. Never a rainbow (dataviz).

**Marks**
- **Line weights at 1600px:**
  - Hero series 4 to 5px (2.4 to 3pt), context series 2px grey, round caps and joins.
  - End dots 10 to 14px, with a 2 to 3px ring in the ground color.
  - Gridlines 1px solid, one step off the ground. Never dashed; dashes mean a projection (dataviz).
- **Bars:**
  - The gap between bars is 30 to 60% of the bar width.
  - Bars grow from a zero baseline.
  - Adjacent fills are separated by a 2 to 3px gap in the ground color, not a stroke (dataviz).
- **No dual axes.** Two measures on different scales get two charts, or both are indexed to 100 (dataviz, The Economist's "Mistakes, we've drawn a few").
- **Avoid pie charts.** If one is unavoidable, use 3 or fewer slices (Manypixels). For close values, use ranked bars.

**Text on charts**
- **Labels:**
  - No more than two text sizes inside a chart, which are the slide's caption and body sizes (Datawrapper).
  - Never rotate axis labels; shorten them or switch to horizontal bars.
  - Put units on the labels themselves.
- **Values:** print the start value, the end value and the extreme. Never a number on every point (dataviz, Manypixels).
- **Annotations:**
  - Make each one a specific statement about one data point, placed right beside it ("March heat wave: 4x the forecast").
  - Explain any line or band you drew.
  - Text over the plot gets a halo in the ground color (Datawrapper).
- **Projections:** draw them dashed after a "today" marker, with the word "projected" on the chart. Never use the same style as actuals (Manypixels).
- **Number format:** compact (12.8k, $4.2M), no needless decimals, trailing zeros dropped. One consistent format across the deck (Datawrapper).

**Data-ink**
- Every pixel either shows data or makes the data readable. Remove the chart border, the plot background, 3D, shadows and gradient fills (Tufte, via course notes).
- If removing a gridline loses nothing, remove it.

Sources: https://www.datawrapper.de/blog/10-ways-to-use-fewer-colors-in-your-data-visualizations · https://www.datawrapper.de/blog/text-in-data-visualizations · dataviz skill (bundled; marks-and-anatomy.md, anti-patterns.md) · https://www.manypixels.co/blog/presentations/pitch-deck-design · https://faculty.cc.gatech.edu/~stasko/7450/16/Notes/tufte.pdf (Tufte course notes, search summary)

## 6. Rhythm across a deck

- **The glance test:** each slide's point lands in about 3 seconds (Duarte). The whole slide is absorbable in about 8 seconds; anything longer gets split or cut (anti-ai-slop).
- **Vary density on purpose:**
  - Tag each slide light (15 words or fewer, or one image or number), medium (up to about 35 words) or dense (up to about 50 words, or a chart with annotations).
  - Never more than two dense slides in a row; follow a dense slide with a light one.
  - The cover, one mid-deck reveal and the ask are light.
- **Vary composition, not chrome:**
  - Rotate between full-bleed, split (6+6 or 7+5) and a single centered statement or number (anti-ai-slop).
  - The contact sheet at thumbnail size shows no three identical silhouettes in a row.
  - Big moments (`design-bar.md`) aside, margins, title position and page-number position never vary (Manypixels, Anthropic pptx). That fixed frame is what makes the variety inside it look deliberate.
- **Vary the counts:** don't repeat 3 to 4 equal-length rows slide after slide. Mix single sentences, single numbers and single images, and use the count the content has, not three by habit (anti-ai-slop).
- **Light and dark grounds:**
  - Follow the brand: a company whose site is black gets a mostly dark deck. With no lead from the brand, light reads best in print and bright rooms (Manypixels).
  - Change ground when the story turns, not on a fixed alternation.
  - Alternating background tints just for variety is a tell (anti-ai-slop).
  - A dark slide keeps the same type sizes, grid and accent as the light ones; only ink and ground swap.
- **Open and close:** open on a concrete number, scene or plain statement of what the company does. Close on the ask, then the contact slide (`styles.md`, "The contact slide"). Never a "Thank you" or "Questions?" slide (anti-ai-slop, best-practices.md).
- **One message per slide.** If two things compete for dominance, split the slide (Anthropic pptx, Manypixels).

Sources: https://www.duarte.com/resources/guides-tools/the-glance-test/ · https://raw.githubusercontent.com/Vinayak-Shukla-03/anti-ai-slop/main/references/presentations.md · https://www.manypixels.co/blog/presentations/pitch-deck-design · https://github.com/anthropics/skills/blob/main/skills/pptx/SKILL.md

## 7. Expensive vs. templated

Expensive comes from consistency in the frame, restraint in the content, and finish in the details. Templated comes from decoration standing in for decisions.

**Looks expensive (check each):**
- **Same frame everywhere.** The title's x and y, the margins and the page-number position are identical on every content slide (within 1px).
- **A real system.** One family or one deliberate pair, 3 sizes per slide, 2 weights, one accent that covers 10% or less.
- **A clean left side.** Every left edge lands on a column line; 3 or fewer text start positions per slide.
- **Air.** At least a third of the content zone is empty on text slides, and big images really are big.
- **Real material.** Real photos with consistent crops, never upscaled, and screenshots cropped to the proof.
- **Finished type.** Curly quotes, en dashes for ranges, true minus signs, consistent number formats, no widowed word on a title's last line.
- **Built-in charts.** Every chart is drawn natively in the deck's ink, grey and accent, with its takeaway written on it.

**Reads templated (remove on sight):**
- **Decorative lines and bands:** accent lines under titles; decorative color bars, header or footer bands, sidebar stripes, or colored edge borders on cards (Anthropic pptx's own avoid list).
- **Icon grids:** rows of icons in colored circles, the 2x2 or 2x3 feature grid, and "every slide needs a visual element" filled with an icon. Anthropic pptx suggests all three; for these decks they are the tell, not the fix. Icons that lead parallel items or explain a unit are fine (design-bar.md, section 4).
- **Repeated chrome:** a wordmark, disclaimer or "Confidential" in the footer of every slide; pagers like "3 / 12", dot rows or progress bars (anti-ai-slop).
- **Fake emphasis:** a headline whose last word is a different color; a mono micro-label on everything; uniform radius and padding on every element (anti-ai-slop, frontend-design).
- **Generic structure:** the same symmetric grid refilled slide after slide. Test: could another company's content drop into this layout unchanged? Then it isn't designed yet (anti-ai-slop).
- **Fake depth:** a flat ground "fixed" with a stock texture, gradient or glow. Depth, shadow and light drawn on purpose as the style's one device are fine (`styles.md`).
- **Shrunk type:** text shrunk to fit. Cut words instead (Butterick, Datawrapper, slides-ai-plugin).

Sources: https://github.com/anthropics/skills/blob/main/skills/pptx/SKILL.md · https://raw.githubusercontent.com/Vinayak-Shukla-03/anti-ai-slop/main/SKILL.md · https://raw.githubusercontent.com/nghiahsgs/skills-slides/main/SKILL.md · https://raw.githubusercontent.com/proyecto26/slides-ai-plugin/main/skills/slide-design/SKILL.md · https://www.manypixels.co/blog/presentations/pitch-deck-design · frontend-design SKILL.md

## Notes from the showcase builds

- **Upscaling fallback:** when the founder only has small images, an inset may be upscaled up to about 1.4x; note it in story.md and ask the founders for originals. Never upscale a full bleed past 1.4x; change the layout instead.
- **Picking exact sizes:** start from the body (13.5 or 15pt) and step by 1.333: label = body / 1.333, heading = body x 1.333, title = heading x 1.333 (rounded to the half point). The table's ranges are the allowed band for that result.
- **Light weights:** a brand's Light or Thin cut only at 40pt and up (hero numbers); titles use Regular.
- **Source lines at 10.5pt:** keep them under 6 words (readability() requires 13pt for longer text), or set them at 13pt.
- **Split slides:** a half-bleed photo runs from the title zone's bottom to the slide edge on content slides; the title zone never moves to make room.

## Conflicts with design-bar.md (resolved)

1. Kicker on every slide: every content slide gets one, small and plain (the reviewer's call); design-bar says how to keep it from looking AI-made.
2. Legend: keep direct labels, no legend, but every series must carry its label.
3. Light/dark: design-bar now says mostly light for decks sent to be read; dark only for a reason.
4. Page number: kept, plain and small, lower right (the reviewer's call).
5. Serif headlines: brand's own or a distinctive pick, never a default Playfair or Fraunces (styles.md updated).
