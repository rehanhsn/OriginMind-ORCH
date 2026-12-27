# OriginMind website: what we have so far

Date: 27 December 2026
Repo: `rehanhsn/OriginMind-ORCH`, branch `Website-creation`, folder `website/`

## The current first page

- **Logo:** the original branching mark, large and centred. It draws itself on load, sways gently and redraws on click or tap.
- **Background:** slowly drifting stippled dunes (a WebGL shader) with a soft light from the upper left that shifts with the pointer.
- **Colours:** Paper `#FEF7EB` and Ink `#100F0D`, with no accent colour.
- **Text:** none visible. "OriginMind" is kept for screen readers.
- **Reduced motion:** the animation is switched off for people who ask for less motion.

## Files

| File | What it is |
| --- | --- |
| `index.html` | The current first page |
| `brief/OriginMind.md` | The Chapter 01 creative brief |
| `brief/origin.png` | The concept image |
| `plan/first-page.md` | Early ideas from the reference sites (partly outdated) |
| `plan/palette.md` | The current colours |
| `SUMMARY.md` | This file |

## References

- https://www.igloo.inc/
- https://lusion.co/
- https://runout.ooo/

## What we tried, in order

| Version | What changed |
| --- | --- |
| `7d95853` | Large sphere made of ASCII characters and grain |
| `5b67a79` | Drag to spin, linked "agent" points, one red dissenter, orbit ring |
| `b542196` | Sizes balanced across screens |
| `0f820d5` | Shaded, smaller sphere and a new "one dissents" logo |
| `4d2a2eb` | Sphere removed; logo morphing between three forms at 60 fps |
| `167d1c5` | Changes on interaction only, ORIGINMIND lettering, orange palette |
| `fe7165e` | Cream and ink, stippled logo dots, dune background, lettering removed |
| `051094e` | Original branching logo restored (current) |

Any earlier version can be brought back from the branch history.

## Still open

- Logo position: centred, or small at the top left as in the concept image
- What goes in the centre if the logo moves
- "Chapters" menu, chapter label and scroll cue from the brief
- Chapters 02 to 08 and the "Press F" challenge
- Testing on a real phone, accessibility and speed checks
- Publishing the site
