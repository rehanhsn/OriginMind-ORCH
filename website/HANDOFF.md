# OriginMind website: handoff

Written 27 December 2026, so another assistant or developer can continue the work.

## 1. Project in brief

OriginMind is Rehan's open-source educational project about AI agents checking each other's work. Central line on the site: "Agreement is not proof." The experiments are offline and scripted, so the site must not suggest live AI or production reliability. The full story and eight-chapter plan are in `brief/OriginMind.md`.

## 2. Working rules from Rehan

- Repo `rehanhsn/OriginMind-ORCH`, branch `Website-creation`. Use it to store the website files.
- Do not open other parts of the repo until he says so. All work here is in `website/`.
- Keep token use low.
- Keep things simple. He rejects complicated or decorative solutions.
- He describes effects in everyday words, not frontend terms.

## 3. Final result: `OriginMind.html`

This is the main page: Rehan's own seven files (HTML, CSS, five scripts) combined into one self-contained file, plus the changes in section 4. Open it directly in a browser. No build step, libraries or external files.

### What the visitor sees

- **No opening screen and no logo intro.** It starts on slide 1.
- **Slide 1 (Origin):** dotted ink sphere in the centre, windblown ink grains in the lower part, "// Copyright © 2026, OriginMind by rehanhsn" at the left, the Manifesto at the right, "Scroll down to discover." and "01 / 08" at the lower left.
- **Slide 2 (Intelligence):** the question "How does a team of AI agents know when the work is done?", an up arrow and "02 / 08".
- **Logo (top left):** a still ink drop. Clicking it reveals the name ORIGIN for a few seconds.
- **Sound button (lower right):** off by default.
- **Pointer (desktop):** the sphere, title and dust layers shift with depth. Letters fade and pulse on hover.
- Slides use vertical scroll snapping. Only two of the eight chapters exist.

Colours: background `#FEF7EB`, ink `#100F0D`.
Fonts: system monospace for small text, Georgia for the slide 2 question.

### Code sections inside the file

Each is marked with a `===== name =====` comment.

| Section | Job |
| --- | --- |
| `page.css` | Layout, type, scroll snap, responsive rules |
| `navigation.js` | Slide number, arrow direction, URL hash, letter hover fade |
| `ink.js` | `createInk()`: windblown grains on a canvas |
| `sphere.js` | `createSphere()`: dotted sphere on a canvas |
| `scene.js` | Shared animation clock, depth layers, pointer parallax |
| `logo.js` | Logo drop, name reveal on click |
| `sound.js` | Sound button and three generated sounds |

## 4. Changes made to Rehan's original code

1. **Logo intro switched off.** At the end of `logo.js`, `else useCompact();` replaces the call that started the intro.
2. **Logo stays still.** In `floatDrop`, `if (revealStart === null) return;` stops the idle wobble until clicked.
3. **Leftovers from a removed opening** (unused now): the `* 2.2` speed factor and the `om:logo-done` event inside `opening()`. Safe to tidy. If the intro is restored, the speed factor will make it 2.2 times faster.
4. **Sound added** (`sound.js`): wind loop, sweep on slide change, drop on logo click, all made with Web Audio. Levels: `VOLUME = .5, WIND = .06, SWEEP = .22, DROP = .25`. A click is needed before browsers allow sound.

## 5. Other files in `website/`

| File | Status |
| --- | --- |
| `index.html` | Separate experiment page. **Rehan changed it himself** (commit `661393a`); it now has a logo that pauses and plays. Not reviewed. Ask before editing. |
| `opening.html` | Blank page in the background colour. Not used by the site. |
| `brief/OriginMind.md`, `brief/origin.png` | Original brief and concept image |
| `plan/first-page.md` | Early ideas from reference sites. Partly outdated. |
| `plan/palette.md` | Colours |
| `SUMMARY.md` | Older summary of the `index.html` experiments. Outdated. |

The original HTML pointed to `website/first/` and `website/logo.js`. Those files were attached in chat; they are not in this branch's `website/` folder.

## 6. What was tried and dropped

References Rehan liked: igloo.inc, lusion.co, runout.ooo (inspiration only, not to be copied).

On the experiment page (`index.html`), in order: ASCII and grain sphere; draggable sphere with linked points; new logo marks and a morphing logo; ORIGINMIND lettering with an orange accent; cream-and-ink stipple with shader dunes; return to the original branching logo.

Opening screens for `OriginMind.html`, all removed:

| Attempt | Commit | His response |
| --- | --- | --- |
| Grain ring with sound choice | `68597fe` | Wanted something simpler |
| Ink line while loading | `f9c9cad` | Disliked it |
| Watery ink droplet | `79fa893` | Too complicated |
| Dot crossing the screen in 2 s | `a2e18c9` | Asked for a different effect |
| Corner sweep into an oval with logo inside | `001ac96` | Rejected, asked to remove it |

His last description of the opening he wanted: macOS-like; a thick black dot that stretches, starts in one corner, goes to the opposite corner and returns as a full oval about the size of the sphere, with the logo animation inside; then the real page without a logo animation. The attempt at this did not match. **Ask for a sketch or screen recording before trying again.**

A lesson from those attempts: hiding page overflow, or adding an overlay, could make the page jump to slide 2 on load. The fix was to scroll back to the top instantly when the overlay left, unless the URL was `#intelligence`.

## 7. Testing so far

- Checked in headless Chromium: the final page loads on desktop without script errors and the arrow reaches slide 2.
- Sound button and slide change checked at desktop and phone sizes, before the last removals. Nobody has confirmed how it sounds.
- Not checked: real phone, other browsers, hover and parallax, the logo click in the final version, accessibility and speed.

## 8. Open items

- `initial-scale=0.67` in the viewport tag makes phones render zoomed out. `1` was suggested; not yet approved.
- Decide whether `index.html` or `OriginMind.html` is the real homepage.
- Chapters 03 to 08, a Chapters menu, keyboard navigation and the "Press F" challenge (do not reveal the flaw before the visitor answers).
- Publishing.
