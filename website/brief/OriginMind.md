# OriginMind • Creative brief for Chapter 01

Use this as standalone context for a design experiment. Return one still image of the opening screen. Do not build a webpage, write application code, publish anything or change the project. The accompanying [concept image](origin.png) is optional. All essential specifications follow.

## What the project is

OriginMind is an open-source educational project about how AI agents can work together and verify their work. Its central question is **If every agent agrees, how do we know they’re right?** A writer produces a draft. A critic may approve it even when it contains a mistake. A rule-based verifier can flag the problem and ask for a revision. The experiments run offline with scripted agents. Avoid implying production reliability or live AI performance.

The public story introduces the problem and purpose before offering a demo. A visitor eventually reviews “Press F twice to mark target.” Only one press is required. The critic accepts the hint, but a separate check catches “twice.” Preserve that reveal until the visitor answers.

## Decisions and experiments

- Keep four persistent elements only. Use the asymmetrical branching mark alone at the upper left, Chapters and two hairlines at the upper right, the chapter counter and name at the lower left, and an unboxed arrow above the scroll cue at the lower center. The lower right stays empty.
- Keep the first screen quiet, warm ivory with near-black ink. Remove the italic “Write. Question. Check.” line below the name. Keep “Scroll to explore” in the footer.
- The current proposal is a single compact dot made of many independently visible points, directly above a restrained OriginMind wordmark. From far away it reads as one answer. Up close it reveals the many contributions behind that answer. The particle sphere and its arrangement are still being explored.
- Exclude giant titles, sweeping waves, neural flowers, generic AI imagery, glowing centers, floating debris, gradients, stars, cards, visible grid lines, extra labels, CTA buttons and device frames.

## Measured composition

The supplied PNG is 1672 × 941 px. The following are exact reconstruction targets rounded to a clean grid. The generated image can vary by a few pixels. Coordinates start at the upper left. All boxes are invisible alignment guides.

| Element | Left | Top | Width | Height |
| --- | ---: | ---: | ---: | ---: |
| Branching mark | 40 | 15 | 86 | 80 |
| Chapters and two-line menu | 1504 | 34 | 132 | 20 |
| Central group | 708 | 321 | 256 | 332 |
| Particle sphere | 716 | 321 | 240 | 240 |
| OriginMind wordmark including descenders | 708 | 595 | 256 | 58 |
| Chapter counter and name | 40 | 890 | 176 | 16 |
| Thin down arrow | 823 | 842 | 26 | 32 |
| Scroll cue | 756 | 890 | 160 | 16 |

Both central elements share x = 836. The sphere and wordmark have a 15:16 width ratio. The sphere is a strict 1:1 circle, centered at (836, 441), with 34 px of untouched paper before the wordmark. The entire group fits a 64:83 rectangle, with its midpoint at 51.75% of screen height. No particle may escape the circle. The footer label and counter share a baseline.

For another desktop canvas, scale the center group uniformly by the smaller of width / 1672 and height / 941. Keep it horizontally centered. Pin navigation to the edges. For a phone experiment at 390 × 844, try a 150 px sphere, 21 px gap and 160 px wordmark. Use 20 px side margins, 12 px minimum navigation type and stack the chapter name below the numbers when space runs short. The phone treatment is a proposal.

## Art direction

Use #FEF7EB for the ground and #100F0D for ink. Keep the surface flat. Set OriginMind with capital O and M in a delicate high-contrast serif, around 60 px at reference size. Choose by optical width rather than forcing stretched glyphs. Use a compact monospaced face around 16 px for the footer and 18 px for Chapters. The lettering in the concept is generated, so no exact font is implied.

Build the illusion of volume with roughly 3,500 individually visible stipples, 0.7–2.6 px in diameter. Arrange them along lightly perturbed curved bands over a sphere. Leave room between the upper-left points. Increase density and dot size toward the lower-right crescent. Keep ivory gaps even in the darkest region. Use depth and uneven ink density to suggest light without a drop shadow or solid fill.

### Branching mark

Here is the existing project’s vector tracing adapted to dark ink. Keep the uneven lengths, the single curved stem and the open spaces. Render the mark alone.

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="40 15 86 80" fill="none" stroke="#100F0D" stroke-width="1.35" stroke-linecap="round">
  <path d="M67 93 C61 82 64 71 69 63 C75 54 80 47 82 35 C83 28 86 22 91 17"/>
  <path d="M42 59 C50 57 51 65 58 61 Q65 57 69 63 C77 56 87 46 99 41 S111 34 116 34"/>
  <path d="M56 34 C57 44 70 47 69 63 C79 53 95 54 104 56 S118 62 124 59"/>
</svg>
```

## Eight chapters for continuity

| Chapter | Purpose | Possible transition |
| --- | --- | --- |
| 01 Origin | Introduce OriginMind with a single particle dot | The points become individually visible |
| 02 Intelligence | Explain what the project is | The dot moves aside to give the explanation room |
| 03 Agreement | Show how reviewers can repeat one error | Three small groups adopt the same arrangement |
| 04 Doubt | Ask the central question | Hold the composition still and isolate the shared discrepancy |
| 05 Verification | Explain why we test independent checks | One group compares the answer with a rule |
| 06 Exploration | Explain today’s repeatable scripted experiments | Points rearrange into counts |
| 07 Vision | Describe the goal of verified work within time, cost and permission limits | Several small groups coordinate |
| 08 Participation | Invite the visitor to judge the hint, then explain the results | The shape resolves into punctuation beside the hint |

Only render 01 in this task. Future transitions are suggestions. For experiments, change one variable at a time, such as point density, curvature or scale. Preserve the navigation, typography and negative space unless the user asks otherwise.

## Sources

Jack Rugile’s [Superposition, demo 8](https://tympanus.net/Development/3d-particle-explorations/index8.html) provides a motion reference. His [Codrops article](https://tympanus.net/codrops/2017/12/12/3d-particle-explorations/) explains the particle system, and the [source repository](https://github.com/jackrugile/3d-particle-explorations) is available for study. The bounded stippled dot is an original interpretation. No external source code or artwork is required.

## Prompt to use in another image model

> Generate one straight-on, full-bleed desktop opening slide for OriginMind, approximately 16:9. Warm ivory paper, near-black ink, minimalist editorial design. At 50% width and 46.9% height place one small perfect circle made entirely from thousands of clearly separated black stipples, diameter 25.5% of screen height. Shape its volume through sparse upper-left dots and denser lower-right curved bands. Keep every point inside the circle. Below it, leave a gap of 3.6% of screen height, then center the word “OriginMind” in a delicate high-contrast serif, width 15.3% of the canvas. No subtitle. Preserve the tiny asymmetrical branching mark at upper left, “Chapters” and two fine horizontal lines at upper right, “01 / 08    ORIGIN” at lower left, and a fine down arrow above “Scroll to explore” at lower center. Keep the rest blank. No visible box, artwork outside the dot, browser frame, additional text or controls. Return only the concept image.
