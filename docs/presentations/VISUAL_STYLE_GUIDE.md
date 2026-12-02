# Visual Style Guide

[Primary visual reference (PDF)](PDn_Control_Week_7_Presentation_1.pdf) · [Additional visual references](references/README.md)

## Visual character

The reference uses a near-black canvas, large light type, small monospaced labels and limited color. Matte graphite surfaces, thin rules and soft light create a restrained technical mood. Most of the frame stays neutral so that a route, a key value or a state marker can stand out immediately. Keep the current project's identity, copy and visual assets.

At thumbnail size, the eye should find a headline, a number or an image first. Cards, section labels, folios and the brand mark sit lower in the hierarchy. If a glow or frame appears first, soften its contrast and check the focal point again.

## Canvas, alignment and spacing

- **Wide canvas.** The reference is 16:9. Its recurring left axis connects the mark, section label, headline and supporting text. Give the right edge an equally stable margin, especially around a large interface image. A repeated bottom rule can frame metadata without competing with the subject.
- **Header stack.** The small mark sits apart from the section label. The headline gets the strongest size and weight. Keep closely related lines together and leave a distinct gap before the body. Break long headlines at semantic boundaries and avoid a stranded last word.
- **Columns.** Equal columns help with an even comparison. Give a screenshot or technical drawing the larger share when it carries the main evidence. Use a gutter wider than a card’s internal padding. Add a hairline only where it helps distinguish dense neighboring regions.
- **Rhythm.** Align related text boxes along a shared edge. Give comparable cards consistent top edges and internal padding. Align metrics by their baselines, with the unit and label close to the value. Leave enough space around narrow rows so that the scan path stays clear.
- **Negative space.** The cover’s quiet right field gives the title room. Other layouts can move that space to the outer margin or between blocks. Reposition or enlarge the focal object when the open area feels accidental.

## Colors, light and materials

| Role | Reference value | Application |
| --- | --- | --- |
| Main canvas | `#080A10` | Cool near-black field under text and exhibits. |
| Graphite panel | `#111319` | Flat cards, screenshot frames and subtle grouping. |
| Primary text | `#F3F3EF` | Warm white title, critical labels and key values. |
| Secondary text | `#A7ADB8` | Supporting copy and explanatory captions. |
| Muted service text | `#6F7684` | Quiet overlines and metadata in the reference. Brighten captions that carry meaning. |
| Success | `#68B88A` | Compact markers, short rules or a restrained glow. |
| Attention | `#D6AD56` | Warnings and exceptions, always with a readable label. |
| Error | `#E36666` | A highlighted problem or closed route, paired with a separate visual cue. |
| Links | `#467886` | Reference hue. Small links on dark panels need more contrast. Start at `#8FCDE0` for important links. |

Use a smooth falloff when adding local light. Keep light away from dense copy and preserve the edge of the main object. Vary surfaces by tone and whitespace first. A thin outline can define a panel and a soft shadow can help an image stand clear of the canvas. Consistent radius and depth make a group of objects feel related.

Pair states with words, geometry or line patterns. A closed road can be red and dashed, an updated route bright and solid, and unchanged roads muted. Add a legend only where the marks require one. Keep category colors stable across related views.

## Typography

The PDF uses **Segoe UI** and **Consolas**. Segoe UI carries expressive headlines, captions and reading text. Consolas carries short technical labels, IDs, numbers and compact links. When replacing the fonts, match these roles and check the required glyphs at export. For a new Dark Tech deck, the reusable [design system](DESIGN_SYSTEM.md) provides English-compatible type choices and fallback families.

| Layer | Character |
| --- | --- |
| Cover title | The largest type in the deck, bold and warm white. Uppercase can work for a short name with generous space around it. |
| Body headline | Large bold sans serif, with the text block separated from the material below. Watch ragged endings and unbalanced wraps. |
| Section label | Small uppercase mono, kept on one line and visibly secondary. |
| Reading text | Regular sans serif with comfortable line spacing. Bold is useful for a short lead phrase within a bullet. |
| Figure, quote or key term | Distinct focal type. Keep its label or attribution close. Give comparable figures equal visual weight. |
| Annotation, URL and footnote | Short, readable supporting copy. Brighten text that the audience needs to read from a distance. |

## Components and layouts

| Pattern | What works in the reference | What to refine |
| --- | --- | --- |
| Cover with a low-key image | A bold left-aligned title remains clear against a dark field. The image creates atmosphere while the title stays dominant. | Reduce competition between repeated brand elements. Keep highlights and texture clear of the title’s letterforms. |
| Two-column text | The top alignment, wide gutter and faint rules create clear regions. | Weaken the secondary column if both compete. Give dense rows more interline space and shorten visual runs. |
| Text and a screenshot | A single graphite surround turns the capture into a readable object. | Enlarge the relevant area of the UI. A quiet border or slightly lighter ground separates a dark capture from a dark slide. |
| Centered image | One centered object creates a clear visual resting point. | Crop browser edges and scrollbars where possible. Give the caption a more legible tone with a quieter weight than the title. |
| Metrics and status cards | Large figures and consistent surfaces make comparison quick. | Align values and labels; apply glow only to specific states. Label the status independently of its color. |
| Quote and annotation | A bold quote can hold space and its short rule can group the attribution. | Ensure the attribution and related note stay legible in a dim room. Balance the quote’s line breaks and keep it close to its source caption. |
| Paired QR codes | Matching light frames create focal points and labels clarify destinations. | Use comparable visual density and a clean white quiet zone around each code. Text links should remain visible without scanning. |

Flat rows with subtle rules make tables easier to scan than individually boxed cells. Keep labels and numeric columns fixed and line up comparable values. Use common geometry and consistent stroke widths across icons and diagrams. Match arrow direction, endpoint attachment and color to their meaning. Increase line contrast when the connector needs to be read.

## Screenshots and technical graphics

Start from a sharp source and preserve aspect ratio. Place the product view at the size required to recognize its key labels. Crop the view to a useful region and retain orientation through a small inset or a simple callout when needed. Keep UI colors accurate so that states stay recognizable. On a dark slide use a graphite frame, a thin boundary or a tone shift to separate the captured view. Restrict gradients to outer edges and keep the relevant part of the screenshot clear.

An enlarged detail, one short label and a light pointer are usually enough. The annotation should remain outside the important interface text where space permits. A technical map works best when background roads and grid lines are subordinate to the active path. Preserve real labels and legend conventions, and use the same stroke treatment for the same route state across screenshots.

The additional references reinforce four choices. A single polished object can anchor a cover. Cool cyan light is strongest when applied locally. A technical architecture visual gains clarity when the background is very quiet. A grid of panels suits comparable concepts, while a route map, a large image or an open text composition deserves its own form. Use these as design observations and create original illustrations and layouts for the subject.

## Visual acceptance

At thumbnail scale, the focal point, layout family and hierarchy should remain obvious. At viewing size, check outer alignment, line breaks, matched card padding, the contrast of captions and the legibility of labels inside screenshots. Review a grayscale copy when color codes an important state. Make sure significant actions and states still have a visible label or form. Confirm that shapes, icons, image proportions and baseline alignments survive export.
