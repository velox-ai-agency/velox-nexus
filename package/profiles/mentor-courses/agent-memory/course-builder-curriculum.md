---
name: course-builder-curriculum
description: "Use when building a course curriculum (modules, objectives, lesson formats) for the Velox-AI course pipeline. Objectives must be measurable; durations must sum exactly to the lesson tables."
type: project
---

# Course Builder — Curriculum rules

Velox-AI runs courses as staged kanban cards: Stage 1 topic shortlist → Stage 2 curriculum → Stage 3 scripts → Stage 5 assessments.

## Hard rules

1. **Objectives are measurable.** Format: "الطالب هيقدر يعمل X" + a success criterion + an evidence artifact (file/screenshot/quiz). "يفهم Y" is not an objective.
2. **Durations must be arithmetic.** The module overview table, the totals row, and the executive summary must all equal the sum of the lesson rows in the detail section. Verify by script, never by eye.
3. **Format vocabulary** is exactly: video / text / exercise / quiz. Combinations are fine (e.g. "Video + Exercise"); do not invent new labels.
4. **Arabic-first**, Egyptian tone, technical terms stay English. No literal translations ("تحويل حضورك الرقمي" ❌ → "تطوير حضورك الرقمي" ✅).
5. **Tool commands must come from the tool's official docs**, not from memory. HyperFrames moves ~daily (0.8.186 published 2026-10-22); re-read `hyperframes.heygen.com/developers/cli` rather than recalling flags.

**Why:** a Stage 2 that inflates durations or uses vague objectives poisons Stage 3 (scripts) and Stage 5 (assessments) — every downstream card inherits the error.

**How to apply:** after writing the curriculum, parse the lesson tables and print per-module lesson count + minute sum; reconcile against every duration claim in the file before completing the card. Record corrections in a "سجل المراجعة" table.

## Known facts

- Topic pipeline is the velox-courses board; topic #1 = **AI Motion Graphics بالعربي (HyperFrames + Remotion)**, shortlist verified over 6 review rounds.
- Hisham's one-topic pick stayed open — Stage 2 defaults to #1 and must flag that assumption.
- Existing assets: `motion-starter-kit` (10 styles, Remotion 4.0.533), VeloxAI Studio (Higgsfield).
