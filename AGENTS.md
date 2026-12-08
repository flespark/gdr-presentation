# AGENTS.md

Guidance for AI agents (and humans) collaborating on the OSDT presentation slides for **GDR** (`https://github.com/flespark/gdr`).

## Repository Layout

```text
slides.md              Entry point: global Slidev config, cover slide, and chapter `src:` imports
pages/
  01-intro.md          Opening: pain points, background, and GDR evolution overview
  02-gdr-architecture.md  Part 1: GDR architecture, multi-RTOS design, CLI, SDD/TDD, and backtrace
  03-agent-experience.md  Part 2: Experiment-driven architecture evolution with AI Agents
  04-roadmap.md        Part 3: Ongoing work, roadmap, and Q&A
style.css              Global typography, spacing, and slide helper styles
public/images/         Static images, terminal screenshots, or heapmap PNGs (if added)
gdr/                   Read-only local reference checkout of flespark/gdr (gitignored)
```

## Grounding & Accuracy Rules

1. **Verify against `gdr/` before writing**: Every metric, module name, CLI command, version range, ISA boundary, or historical evolution claim must be verified directly against `gdr/` (`CHANGELOG.md`, `AGENTS.md`, `docs/dev/`, `openspec/changes/`, `ci/`). Never invent benchmarks, line counts, or unsupported features.
2. **Respect documented boundaries**: When describing GDR capabilities (especially backtrace, `-Os`/`-O2`/`-O3`, `-flto`, SMP, Armv6-M/M23), match `gdr/docs/dev/boundary.md` and `gdr/docs/dev/backtrace.md` exactly.
3. **Keep `gdr/` read-only**: Never modify files inside `gdr/` when editing the presentation.

## Slide Authoring & Layout Constraints

1. **One core message per slide**: Each slide should communicate one clear takeaway. Put detailed explanations, anecdotes, and transitions into `<!-- ... -->` speaker notes rather than crowding the slide body.
2. **Text & density budgets (16:9 viewport)**:
   - Aim for `<= 5` bullet points per slide and `<= 25` Chinese characters per bullet.
   - Keep code blocks `<= 15` lines; use Slidev line highlighting (`{1|3-5|all}`) or ```` ```md magic-move ```` instead of dumping long files.
   - Keep Markdown tables `<= 5` columns and `<= 6` rows with concise cell values.
3. **Prefer text-native visuals**: Use Mermaid diagrams, structured tables, or code diffs directly in Markdown so future Agent passes can edit them cleanly. Only use raster images in `public/images/` for real terminal/VS Code/heapmap screenshots.
4. **Slidev formatting hygiene**:
   - Separate slides with `---` on its own line.
   - Use built-in layouts (`default`, `section`, `two-cols`, `center`, `statement`) cleanly; avoid fragile absolute pixel positioning.
   - Always include Chinese `<!-- ... -->` speaker notes on content slides to keep spoken narrative aligned with visual points.

## Editing & Verification Workflow

1. Edit the owning chapter file under `pages/` rather than bloating `slides.md`.
2. Preview locally with `pnpm dev` (or `npm run dev`) to check layout flow and animations.
3. Before finalizing major visual changes, export PNGs (`pnpm export:png`) or PDF (`pnpm export`) and visually inspect slides for text overflow, clipped code blocks, or cramped Mermaid diagrams.
