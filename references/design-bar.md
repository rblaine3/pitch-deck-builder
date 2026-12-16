# Design guide for founder decks

Every design decision from the review rounds behind this skill, in one place. The reusable layouts are in `assets/template.py`, the drawing helpers in `assets/pptx_kit.py`. The companies in the examples are made up; the rules are what matter.

The test for every slide: next to the founder's original it is clearly more beautiful, a stranger skimming it for three seconds gets the title's point, and you can say why every element is where it is. The taste: editorial and quiet, fewer boxes, more air, one strong thing per slide.

## 1. Brand

- **The founder's brand, never an invented one.** The deck must look like it came from the company: an employee would recognize it before reading a word. Their logo, their colors and their type on every slide, and pictures that show what the business does. A beautiful deck in someone else's colors is a failed deck. Fonts and colors come from their website's CSS, the logo is their real logo (check it isn't a theme placeholder), images are their own. `styles.md` supplies layout grammar only, or a full look only for a company with no brand yet.
- **Their logo on every slide, in the same place and size,** like a template: top right by default, level with the title, the version made for that ground. Measure its shape before you place anything: a wide logo and a square one should look equally big, so size by area (about 16% of the slide's width for a 3 to 1 logo, 6% tall at most for a square one), and it has to be readable on a laptop. It owns its corner: the title ends or wraps at least 3% of the width before it, and background art, photos and patterns start below it. The cover and the contact slide may use it bigger. `template_check()` confirms it.
- **What they do and stand for has to show.** Before designing, write two lines in `story.md`: what the product does, as a picture ("every truck is full both ways"), and what they stand for, in their own words ("nobody drives home empty"). Covers, backgrounds and charts are made from those two lines.
- **Their words.** Reuse their own phrases as section labels (kickers) when the phrase states the slide's point: a bike maker's "Ride it before you buy it" over the product slide, "From our workshop to your street" over the business model. Titles stay investor-facing action titles.
- **Never add the AI default palette.** The tells: deep navy with a teal or mint accent, cream or beige paper (the #F5F1E9 family), terracotta or coral accents, sage green, muted gold, everything at the same mid-tone. Never bring these in yourself. When they really are the founder's colors, keep them: the brand wins. Make them theirs by how they're used (one color flooding a whole slide, strong contrast, the logo's shapes, their real pictures), not by swapping in other colors. Give the accent one meaning and keep the logo's own colors.
- **One theme on every slide.** One palette, one type pairing, one frame and callout style. Tone a clashing image toward the palette instead of letting a slide drift.
- **No serif-plus-italic accent** (a classical serif with one italic word in an accent color reads as generic AI design). Emphasis comes from color, size or weight.
- **Check the numerals** in the chosen face (Gill Sans's 1 reads as I); set numbers in the body face if they misread.

## 2. Story on the page

- **Horizontal logic:** the titles alone, in order, tell the whole story. Every title is an action title stating the point, never a label like "Market". Read them in a column, out loud: each picks up from the one before and raises the question the next one answers. If two could swap without anyone noticing, rewrite them (SKILL.md, step 3).
- **Vertical logic:** everything on a slide proves its title, top to bottom. Read the title, ask "says who?", and the biggest thing on the slide should answer. The visual delivers exactly what the title claims; if the chart shows a steady 20x gap, the title can't say the others "slow to a crawl."
- **Every element has a reason.** Before placing anything, name the point it serves. Two points get two places, each labeled (a marketplace's business model: how the marketplace works on top; "The economics" as its own band). Never repeat a concept an earlier slide already showed (the raise slide shows time and money, not the products again).

## 3. Slide anatomy

- **Kicker** (section label) top left, on every content slide: the part of the story in one or two words (Problem, Product, Market, Team), or the founder's own phrase when it says the same thing as clearly. It's a signpost for someone skimming, so keep it small and plain: no dash, rule, icon, number or code typeface beside it, which is what makes labels look AI-made. The cover has none. Sentence case, normal spacing, in grey ink by default; use the brand accent only when the accent isn't reserved for a meaning (if red means risk in a risk-analytics deck, its kickers are grey). If the founder's own brand sets labels in caps, follow the brand (`D.kicker(..., caps=True)`), with tracking still capped at 1.5pt for PDF readability. The brand's conventions beat the guide's defaults; readability rules (tracking cap, size floor, contrast) beat both.
- **Title** below the kicker in the real title placeholder, at the top of the slide in the same spot every time, in every system. Investors read the claim first and then look for proof, so the title leads. A low title is allowed only on the cover and at most one or two full-bleed image moments where the picture should land before the words (titles at the bottom on most slides feel off). It never goes low on text slides like team, positioning or the ask. running the full content width (80 to 1520px). Every title is the same size and in the same spot on normal slides, so shorten the long ones. Big moments (section 4) break this on purpose. One line is best, two the limit, never a stub word on the last line; shorten the words before shrinking the type. The cover is the only stacked title.
- **One headline per slide.** The title is the only big sentence. A chart's own heading says what is measured, in body size and not bold ("Times faster, with our charger"), and it never repeats or competes with the title. If someone has to read the second line to understand the title, the title is wrong: "The bigger the battery, the bigger the gain: 9x at 100 kWh" never says what gained. "Our charger fills large batteries up to 9x faster" does.
- **One thing is brightest.** When every bar, number and label has the same color and weight, nothing leads. Give the bar that proves the title the accent and the biggest number, and quiet the others. The labels that explain the chart (what each bar is, the unit) are body size and close to what they explain, not faint and small at the bottom.
- **One type scale per slide:** title, row headings, body. Callout labels on photos are the one exception; a hero number only on a slide built around one number. Five sizes in a row reads as "hard to read."
- **Readable at half size on a laptop:** nothing under 10.5pt, body 13.5pt or more, strong contrast.
- **Page number:** a plain number lower right on content slides; none on the cover; never "3 / 10" or letter codes.
- **Text runs the full width by default.** Titles, and the text under them, go margin to margin. A title that wraps halfway across with empty space beside it is one of the clearest signs a machine made the slide. Use a narrower column only when something earns the other side (a picture, a chart, a second column), or when this one slide truly looks better that way, and say which in `story.md`. Full width doesn't mean one endless line: for longer text, use larger type or two or three columns that together reach both margins. The box being wide isn't enough; look at where the words actually end.
- **Footers and bands run the full width** below every panel and photo; size side panels to stop above them.
- **Everything fits,** with real margins: no text closer than 40px (about 0.33in) to any slide edge, source lines included. Jam-packed slides with text running off the page are the most common failure.
- **Room to read.** About 50 words per slide on the slide itself (DocSend's figure for decks read without a presenter); detail goes to the speaker notes and the text companion, not onto the slide. Big numbers get clear space above their labels.
- **Numbering follows reading order.** A process gets numbers or arrows so it reads as one. Anything numbered (steps, rings on a photo, panels) runs 1, 2, 3 left to right or top to bottom, and the captions run in the same order as the marks. If a founder's image has numbers baked in that run another way, use a clean version and draw your own marks.
- **Backgrounds are designed, and they come from the company.** A deck of plain white slides is unfinished, and so is one where the background could be any company's. See `styles.md`, "Through the deck". The same picture behind slide after slide doesn't pass either (three slides at most), nor does a wall, strip or grid of small pictures (one slide inside the deck at most, and only when the amount is the point; never the cover or ending), nor a place that feels empty or eerie. Designed doesn't mean filled with pictures: solid brand color, strong type and the logo's shapes are enough for most slides, and every picture has to show that slide's point. Curves, shapes, shadows and light are welcome when they're drawn from the company and done with care (`styles.md`, "Brainstorm the styles first"). What never passes is the same thing with no reason: grids, random squares and circles, stray wavy lines, neon glows, stock gradients.
- **Logos instead of names** wherever the reader knows the logo faster than the words: past employers and schools on the team slide, customers, partners, investors, competitors, the platforms it works with. Cut every one out with the kit's `logo(src, out, ground)`: it takes off the background, makes the logo white on a dark ground and near-black on a light one, and leaves a many-colored mark in its own colors. Never put a logo on a white box, tile or sticker. Use the real files (their site, their deck, the company's press page), one height by eye. On the team slide the employers and schools are logos beside each person, not words, and a row is all logos or all words: find the missing one. Keep the word when the logo is obscure, or say in text what they did there ("Amazon AGI" under the Amazon logo). Only companies with a true tie; never imply a customer or backer that isn't one.
- **No chrome without meaning** (the architect's title-block footer was cut).

## 4. Pictures

- **Decide the picture's job first, in one sentence**, then choose or compose images that do exactly that. For a camping-gear brand the job was to show everything they make, not to tag one tent.
  - Show the range → one real scene containing several of their products with a callout on each (the preferred version: a campsite with the tent, stove, lamp and chairs labeled); fallback when the products never share a scene, a labeled grid of real examples.
  - Show the product working → one large real screenshot or photo.
  - Show scale or reach → the whole map or a wide shot.
  - Show the people → real portraits.
  - Show before and after → two images, same framing.
- **Read the whole image before cropping.** Keep everything that carries the meaning (a supplier map that tells an expansion story shows every region; a vision render of a whole property runs uncropped). If a meaningful image won't fill the slot, change the layout, not the image.
- **Brand illustration counts as their own imagery.** When a company's brand runs on illustration (a tea company's hand-drawn hillsides), use it for the cover and closing mood, and keep real photos, screenshots and charts for every claim.
- **Illustrative renders** the founder made (or commissioned) to explain an example are allowed when the slide says so in its source line ("Renders made for <Company> · illustrative values") and nothing on the slide presents them as real customers or results.
- **Real over generated.** Founder photos, product pages on their site, their deck, then openly licensed pictures of their world that you look up. Generated ones are fine for covers, backgrounds and scenes, never as evidence of product, team or customers. Go looking; don't settle for what was in the deck (`styles.md`, "Pictures").
- **See the scene first.** Before any layout, write one line for the slide: "if this were a photo or one frame of a film, what would we be looking at?" Then build that frame. Layout comes after, and only holds what the picture can't say.
  - **The picture is the argument, and the words sit on the thing they're about.** "AI turns a chat into a parts list" is one finished room filling the slide, the customer's sentence large across it, and the list itself on the room: each part on its own line with a thin line to the real thing, and the total at the bottom. It isn't a quote in a colored box, an arrow, and four stamps in a table.
  - **If the words name a thing, the slide shows that thing.** A title that says "turns a chat into a parts list" needs the chat and the parts list, with real lines on it: the part, the material, the size, the price. A quote and four photos isn't a list. Same for "a dashboard", "a map", "one prompt", "in three steps". Read each title, underline its nouns, and point to each one on the slide. If you can't show it truthfully, change the title.
  - **These mean nobody looked for the scene:** a quote in a colored box, an arrow between two columns, a table with a tiny photo in each row, a color swatch standing in for a material, a row of equal small pictures. If a real picture of it exists, they're out. `small_pictures()` catches the stamps.
  - **Before and after, input and output, cause and effect are one picture,** not two columns: the same room half drawn and half built, the same street before and after, the sentence becoming the thing.
  - **Never shrink the idea to fit a small picture.** If the one you have is too low in resolution to lead, get a better one of the same thing: their website's full size files, their social posts, a frame from their video, then a real photo search. Say under it what it is when it isn't their own product or demo.
  - **No picture of it?** Then the scene is the object itself drawn well at full size, or a chart that fills the slide. Only lists that are truly lists (team, terms, a comparison) stay tables.
- **Big moments.** A deck where every slide is a small headline with things in boxes under it is flat, however good each slide is. About one slide in four between the cover and the ending (three in a 12 to 15 slide deck) breaks the pattern:
  - **A picture that is the slide.** Edge to edge, full strength, a few words on its calm part. No panel, no box, no fade into the brand color. If the company sells something beautiful or visual, at least two are this: its idea, the thing being made, the result. Pictures cropped into small boxes are the biggest miss a visual company's deck can make.
  - **One number that is the slide.** The most surprising one they have, large, with one line saying what it is and something real to look at with it. Never a quote or a sentence made huge, and never letters cut up. Not a big number on the left with the usual things beside it.
  - **The best story told by scale.** When the point is a gap or a jump, show it as two sizes anyone feels at once: one shape that fills the slide next to one that's tiny. Never a field of tiny dots or a small chart.
  Size follows importance: before you draw, name the three points an investor has to remember and give those the moments. The logo and page number stay where they are, in the version that reads on the picture. The words on it pass `readability()`.
- **Keep the promise of the style they picked.** They picked it for what it showed them. Write its main idea in one line ("beautiful rooms filling the slide") and count the slides that do it. Fewer than three between the cover and the ending means the deck drifted back to the template.
- **Pictures where they add something, with rhythm.** Not every slide needs one, but never four slides in a row without a picture or graphic.
- **Match a screenshot's brightness to the slide** (parchment-colored screenshots on a black slide are very hard to read). The eye adapts to the brightest thing on the slide, so a light screenshot, card or diagram on a dark field makes both the slide's own text and the small text inside the screenshot harder to read, and the dark area around it goes muddy. Rules:
  - Light product screens go on light slides; dark screens go on dark slides. A deck can mix light and dark slides as long as the palette and type stay one theme, so let the product's own screen decide the slide's field.
  - Prefer the product's dark mode on dark slides when it exists. Never recolor a screenshot so its data changes meaning.
  - If a light screen has to sit on a dark slide (rare), make it a small zoomed crop of the one feature that proves the point, under about a fifth of the slide, never a big panel.
  - No cream, parchment or beige cards, diagrams or captions on dark slides at all (the AI palette again). Diagrams drawn for the deck use the slide's own field with hairlines in the ink color.
  - Text inside a screenshot that the reader needs must be readable at the slide's body size; otherwise zoom-crop it or restate it as live text beside the screen.
  - `readability()` flags this as PANEL: a light block over 5% of a dark slide, or a dark block on a light one.
  Sources: Microsoft's PowerPoint color guidance (light on dark or dark on light, never mixed) https://support.microsoft.com/en-us/office/555e1689-85a7-4b2e-aa89-db5270528852 ; Apple HIG dark mode (adjust images and illustrations so they sit in the dark context) https://developer.apple.com/design/human-interface-guidelines/dark-mode ; Butterick on presentation contrast and lighting https://practicaltypography.com/presentations.html
- **A photo behind words has to leave them easy to read.** If it's busy, put the words on plain ground and give the photo its own space. A visual product is shown as a range, like a catalog page.
- **Icons, where they help someone skim.** A real picture, screenshot or logo comes first. But a deck with no icons at all reads as walls of words and bars, so look for the two to four slides where icons do a job:
  - **Parallel things:** three or four kinds of customer, uses, revenue lines or ways to spend the raise. One icon leads each.
  - **Steps:** what goes in, what happens, what comes out.
  - **Numbers nobody can picture:** put the thing under the unit. On a chart of prompt length, 8K, 256K and 1M mean little; an email, a book and a whole codebase mean a lot, and a small icon with the two words under each tick says it.
  How: one line family (`icon_png`), one stroke, one color from the deck, all the same size, at least 0.4in, sitting right beside or above the words it belongs to. Name the picture "Icon". Pick the plain object (a phone, a truck, a contract), not a symbol someone has to decode.
  Never: an icon on every line, icons in colored circles, check marks, sparkles for AI, a gear for "process", a light bulb for "idea", or an icon where the real product, person or logo could be.

## 5. The white-line annotation language

Thin white hairlines on photos (the deck's light line color on dark fields), one weight, no fills. Each device must point at something real and have a reason you can say in one sentence; if the reason is weak, leave the photo clean. If you're going to do a callout, you'd better have a reason.
- **Inset frame** (`D.inset_frame`): a hairline just inside a photo's edge; marks it as a deliberate plate.
- **Callout** (`D.callout`): ring on the real thing, one short ~45-degree leader, a rule exactly as wide as the label, label on the rule in small caps. Point labels into open space; the helper refuses to place a callout that overlaps another.
- **Corner brackets** (`D.corners`): two or three corners of a frame, rotating corners from slide to slide.
- **Dimension line** (`D.dimension`): slash ticks measuring a real span (the plan's months); ticks only where something real happens.
- **Detail callout:** a box on a small spot and an enlarged inset; only when that detail is the slide's proof, nothing else on the slide says it, and the inset can be large.
- **Region marker or trace:** a hairline around an area or along a real edge; sparingly, exactly on the subject.
- Put a soft dark floor under white labels (`photo(..., floor=150)`) so they read on any image.

## 6. Every graphic is informed; charts wherever they add something

Graphics should be smart and informed so they are always purposeful, unless it's the rare slide that needs aesthetics. Use charts where doable and where they actually add something.
- **Every graphic encodes something real:** data (a chart, a map with real values), a real structure (a diagram that matches how the product or market actually works), or a real object (a photo of the actual product, place or person). Write what it encodes and its source in `story.md`'s graphics plan.
- **Aesthetic-only images are rare:** the cover, the closer, and at most one mood slide where the feeling is the point. Everything else earns its place.
- **Look for the chart first.** For every slide with numbers, ask what shape the data has: change over time (line), comparison across items (bars), parts of a whole (stacked bar or nested circles), relationship (scatter), before and after (paired bars or slope). If the founder's data, their site, or a public dataset has the series, chart it. Mine for it: founder metrics over time, per-storm or per-customer results, cohort numbers, their own published charts (redraw them from the data, never paste a screenshot).
- **The shape matches the title at a glance.** Nobody reads axes on a first pass. If good news slopes down, or an advantage looks like it's closing, plot the measure that shows the gain (how many times faster, not seconds) without hiding anything.
- **A chart must show what a sentence can't:** a trend, a gap that holds, a gain that grows, a distribution. Two numbers side by side are type, not a chart.
- **Every chart explains itself.** Without the title, a stranger can still say what is measured. That takes: both axes named in words with units ("Minutes to a full charge", "Battery size, in kWh"), every line or bar named right beside it, the number on the points that matter, what a bigger number means if it isn't obvious, and the source and date. Say what the colors mean the first time. `D.chart(..., x_title=, y_title=)` adds the axis names; `template_check()` flags a chart without them.
- **Decide where a chart's words go, every time there's a chart and text on one slide.** For each sentence ask: is it about one spot on the chart?
  - **About a spot** (a peak, a gap, a crossover, the last point, the moment something changed) → annotate it there: a short label by the point, a thin line only if the label can't sit beside it. Don't also say it in a block at the side.
  - **About the whole chart** (the total, the margin, what it means for the buyer) → a block beside it, with the biggest number.
  - **Already said by the title or plain from the shape** → nothing. Cut it.
  - **How it was measured** → the source line or the speaker notes.
  One annotation is normal and three is the limit; past that, pick the one that proves the title. It says why or so what ("Stops at 80 kWh", "7x the fastest rival"), never just the value. It can't cover data or cross a line. Write the decision per chart in the graphics plan: annotate, beside, or none, and why.
- **Build charts natively** with `D.chart(...)` so they stay editable: brand colors, the hero series in the accent and everything else muted, no legend (label the lines directly), no chart title (the slide title is the takeaway), faint gridlines, and the takeaway written on the chart next to the data. A source line under every chart.
- **Never chart an invented series.** If only endpoints are known, show the endpoints as numbers and put the series request on the founder question list.
- **Number slides are built around one hero number** with the rest annotated off it when there is no series to chart. A grid of stats is boring.
- **Numbers sit next to what they prove;** every number is live text with its source in the notes.

## Standard slides every deck has

- **Team: a photo of every cofounder, and what each has done.** CEO first. Real headshots from the founders (their deck, site or a request; never generated). Next to each: name, role and full-time status, then their track record, ideally with a picture of it (the company, school or work; for example, a photo of the bridge an engineer built). When a headshot is missing, the slot shows initials in a circle and the request goes on the founder question list.
- **Market: TAM, SAM and SOM as nested circles**, always, sized by area to the figures, each labeled with its number, definition and source. Full circles, never half circles, boxes or arcs. The circles can take a form from the company's world (a tree-planting startup's are a trunk's rings) as long as they still read as three nested circles. SOM is always there: work it out as `market.md` says (you should always be able to calculate SOM bottom-up). **The slide is about who the buyers are; the arithmetic is the footer** (`market.md`, "Show it"): one small line, units x share reachable in five to seven years x price per unit a year, labeled "Our estimate" (the request to confirm it goes in `todo.json`, never on the slide). Every input is either sourced (exposure counts, buyer counts, comparable prices) or named as an assumption in the notes, and the request for their real pricing and pipeline goes on the founder question list. Sanity-check it against the SAM (SAM divided by units should be a plausible spend per unit). Only TAM or SAM figures that can't be sourced at all stay out. The playbook's bottom-up math goes in the label or notes.
  - **The circles are plain, solid color.** Three clearly different shades from the palette, the smallest the brightest. No photo, texture or pattern inside a circle: it reads as a picture instead of an amount, and one circle no longer compares with the next. If the slide needs a picture, put it beside the circles. A circle too small to see gets a line out to its label.
  - **All three are named on the slide:** TAM, SAM and SOM, each with the plain words beside it ("Everyone who could use it", "Who we can reach", "What we can win in five years"), who is in it (the biggest words), then its dollar figure. Year and source go in the small line at the bottom. If one has no honest number yet, show its circle and who is in it, and put the missing number in `todo.json`. A reader should never have to work out which circle is which.

## 7. Layouts that worked in the Editorial plate system (see `assets/template.py`; other systems in `styles.md`)

- **Cover:** built from its own idea and passing the tests in `styles.md` ("The cover"). When the idea is a photo: their best real one full bleed, soft floor, inset frame, stacked headline bottom left. In every cover their name and logo are large enough to be what people remember (never a small mark in a corner). When the product is a range, show a few real pieces.
- **Labeled scene + argument:** photo half with their products called out, problem points on the other half.
- **Product:** the real product screenshot large, steps beside it as plain rows.
- **Hero number:** one number, annotated.
- **Sequence + band:** a picture (map, product) beside a short sequence on a thin line, and a labeled full-width band for the second point.
- **Timeline + band:** the raise as a dimension line with phases on the ticks, use of funds as its own band.
- Vary which side photos sit on; no two neighboring slides share a layout. Light, dark and full-color slides are mixed on purpose: the working slides (tables, dense charts) get the calmest ground, the big moments get the strongest.

## 8. Vibe-coded tells and their fixes

- Icon-circle flow diagrams with arrows → text sequence on a thin line, or a real image with callouts.
- A small icon beside every fact → icons only on the parallel items or steps (section 4); plain lines for the rest.
- Uppercase widely spaced labels → sentence case.
- Equal columns of bullets under equal headings → one sentence per row, varied widths.
- Small boxed panels floating beside content → a full-height photo half.
- Everything crammed into a middle band → fewer elements with room.
- Five font sizes in one row → the slide's three sizes.

## 9. Readable by AI agents

VCs increasingly have an agent read the deck before a person does, and most agents read the PDF (an upload or a DocSend link), not the PowerPoint. Speaker notes never reach the PDF, so the slides themselves must carry the story, and a text companion carries the rest.
- **Titles** in the real title placeholder (`as_title=True`); they also become the PDF's bookmarks.
- **Every fact as live text** on the slide, never only inside an image or chart; numbers next to what they describe.
- **Letter-spacing capped at 1.5pt** (the kit enforces it). Wider tracking makes extracted text read "A P A C  1 0 0" and breaks names and numbers.
- **Reading order:** kicker, title, then content; the page number is moved last (the kit does this) so extracted text doesn't read "Traction 4 Demand...".
- **Alt text** on every meaningful image (what it shows, why it's there, where it came from); none on decorative icons. The render exports a tagged PDF so alt text survives.
- **Document properties** via `D.meta(title, subject, author, keywords)`: they become the PDF's title and keywords.
- **Speaker notes on every slide:** the point in plain sentences, each number with its source. `memo()` turns titles and notes into `<Company>_Investor_Deck_text.md`, a plain-text companion to send with the deck or put in the data room.
- **Check what an agent gets:** read `agent_view(pptx)` and the PDF's extracted text (`fitz.open(pdf)[i].get_text()`); the story must come through from each.

## 10. Checks before anyone sees it

- `readability(pdf)` clean: it measures every line of text the way a reader meets it (size floor 10.5pt and 13pt for sentences, contrast against what is actually behind the text at WCAG 4.5:1, or 3:1 at 18pt and up, lines over about 85 characters, more than five text sizes, more than about 55 words). Light text on photos gets a soft shade baked into the photo behind it, or the kit's `halo=True` glow (callouts have it by default); never a box or pill.
- `pdf_check(pdf)` clean: it reads the rendered PDF and flags text off the page or too close to the edge, lines of text colliding, and slides over about 60 words.

- `narrow_text(pdf)` clean: no text wrapping partway across with nothing beside it. Pass `skip=[...]` only for slides where you chose a narrow column and can say why.
- `template_check(pptx, pdf)` clean: logo on every slide in one place, every chart axis named, TAM, SAM and SOM named, not too many plain slides, no one picture behind more than three, no ground three times in a row or on more than half the deck, enough big moments. Then look at all the slides side by side, small: could you tell them apart from across the room? `ST deck` refuses a first version that's flat.
- `check()` clean (nothing off the slide unless named "Bleed", nothing under 10.5pt).
- Every rendered slide looked at after the last change: no overlaps, no stub lines, no crowding, labels readable.
- Contact sheet: every slide from one designer, no two the same template refilled.
- `before-after.png`: every new slide beats the founder's original.
- `agent_view()` reads as the full story.
