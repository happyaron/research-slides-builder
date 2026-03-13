---
name: research-slides-builder
description: |
  Iterative research presentation builder with page-by-page co-authoring workflow.
  Uses committed deck state plus operational workflow state so long-running projects
  can recover cleanly across sessions and compaction.

  USE WHEN:
  - Creating large research presentations (10+ slides)
  - User wants to discuss/refine each slide before moving on
  - Deep research content requiring iterative refinement
  - Multi-session presentation development

  TRIGGERS: "research slides", "research presentation", "deep dive slides", "let's work through this presentation page by page", "create slides for my research", "presentation with discussion"
---

# Research Slides Builder

Build research presentations iteratively, one slide at a time, with durable recovery and compile-safe artifacts.

## Purpose

- Create long-running research decks without losing progress when context compacts or sessions restart.
- Keep content quality high by forcing a per-slide research -> discussion -> generation -> QA loop.
- Treat rendered slide artifacts as first-class outputs in both template and non-template workflows.
- Support generic templates while preserving optimized behavior for a frequently used internal template family.

---

## Core Contract

| Truth Type | Source | What It Controls |
|---|---|---|
| **Committed truth** | `state.json` | Which slides are officially part of the deck and what compile includes |
| **Operational truth** | `workflow.json` | Which slide/task is active right now and how to resume |
| **Preference truth** | `decisions.json` | Global and slide-specific user decisions |
| **Artifact truth** | Filesystem | Whether required scripts, rendered slides, and QA outputs actually exist |
| **Intent truth** | User | Latest explicit direction overrides prior assumptions |

Rules:

- Compile reads committed truth only.
- Resume logic reads operational truth first, then reconciles with artifacts.
- A file existing does not mean it is approved; approval becomes durable only after `state.json` is updated.
- When state, workflow, and artifacts disagree, prefer deterministic repair. If repair would guess, stop and ask.

### Delegation Skill Loading

When delegating, include `research-slides-builder` only for tasks that need this skill's workflow/design knowledge.

| Task Type | `load_skills` | Why |
|---|---|---|
| Slide generation | `research-slides-builder`, `pptx` | Needs layout, artifact, and PowerPoint rules |
| Visual QA | `research-slides-builder`, `pptx` | Needs QA criteria and workflow expectations |
| Explore / codebase search | none | Search agents do not need deck workflow rules |
| Librarian / external research | none | Research agents do not need slide rendering guidance |

---

## Project Files

| File / Folder | Role |
|---|---|
| `state.json` | Stable project/deck state and compile source of truth |
| `workflow.json` | Active slide execution state, todos, delegations, transient artifacts |
| `decisions.json` | Durable preference log that survives compaction |
| `slides/` | Source slide scripts and rendered per-slide `.pptx` artifacts |
| `research/` | Per-slide research notes and saved sources |
| `output/` | Final deck and QA artifacts |

---

## State Schema Summary

### `state.json`

| Field | Type | Required | Notes |
|---|---|---:|---|
| `version` | number | yes | Durable schema version |
| `title` | string | yes | Presentation title |
| `created` | string | yes | Creation date |
| `last_modified` | string | yes | Last committed update timestamp |
| `language` | enum | yes | `zh-CN`, `en` |
| `audience` | enum | yes | `internal_technical`, `external_technical`, `executive`, `general` |
| `status` | enum | yes | `initialized`, `outline_confirmed`, `in_progress`, `compiling`, `complete` |
| `current_slide` | number | yes | Next slide expected to be worked on |
| `ending_mode` | enum | yes | `none`, `generated`, `template` |
| `template` | object | yes | Selected template state |
| `theme` | object | yes | Palette/fonts |
| `outline` | array | yes | Authored content structure only |
| `confirmed_slides` | array | yes | Canonical committed slide records |

### `template`

| Field | Type | Required | Notes |
|---|---|---:|---|
| `enabled` | boolean | yes | Whether template mode is selected |
| `path` | string/null | yes | Template path if selected |
| `profile` | enum | yes | `generic`, `known_internal_common` |
| `layouts` | object/null | yes | Resolved role mapping |
| `layout_status` | enum | yes | `unresolved`, `partial`, `resolved_low_confidence`, `resolved_high_confidence` |

### `confirmed_slides[]`

Compile-critical fields:

- `id`
- `title`
- `type`
- `script`
- `rendered_pptx`
- `confirmed`
- `confirmed_at`

Workflow-quality fields (warn if missing on legacy projects, but don't silently invent them):

- `summary`
- `sources`
- `research_file`
- `revision`

### `workflow.json`

| Field | Type | Required | Notes |
|---|---|---:|---|
| `version` | number | yes | Workflow schema version |
| `current_slide_id` | number | yes | Active slide |
| `resume` | object | yes | Authoritative next-action pointer |
| `wip` | object/null | yes | Current slide WIP |
| `todos` | array | yes | Operational slide tasks |
| `delegations` | array | yes | Persisted delegated-task records |
| `artifacts` | object | yes | Active transient artifacts |
| `history` | array | yes | Compact prior-slide execution summary |

### Enums

- `ending_mode`: `none`, `generated`, `template`
- `template.profile`: `generic`, `known_internal_common`
- `template.layout_status`: `unresolved`, `partial`, `resolved_low_confidence`, `resolved_high_confidence`
- `wip.phase`: `research`, `propose`, `discuss`, `generate`, `render`, `qa`, `confirm`, `committed`, `revise`
- `todo.kind`: `research`, `propose`, `discuss`, `generate`, `render`, `qa`, `confirm_commit`
- `todo.status`: `pending`, `in_progress`, `completed`, `cancelled`

---

## Slide Lifecycle

Canonical per-slide todo chain:

1. `research`
2. `propose`
3. `discuss`
4. `generate`
5. `render`
6. `qa`
7. `confirm_commit`

The todo chain is coarse-grained. The phase model is finer-grained:

- `research`
- `propose`
- `discuss`
- `generate`
- `render`
- `qa`
- `confirm`
- `committed`
- `revise`

Rules:

- Only one slide may be active in `workflow.wip` at a time.
- Only one todo may be `in_progress` at a time.
- A slide cannot enter `generate` until research is complete and unresolved feedback is cleared.
- A slide cannot enter `confirm` until the script, rendered `.pptx`, and QA outputs exist.
- The next slide cannot start until the current slide is committed, unless an explicit revision workflow is active.

Allowed phase transitions:

- `research -> propose`
- `propose -> discuss`
- `discuss -> generate`
- `generate -> render`
- `render -> qa`
- `qa -> confirm`
- `confirm -> committed`
- `committed -> revise`
- `revise -> generate`

Forbidden shortcuts:

- `generate -> committed`
- `discuss -> qa`
- `qa -> next slide`
- `confirm -> next slide` without updating `state.json`

---

## Session Recovery

### Restore Precedence

1. User intent
2. `state.json` for committed deck truth
3. `workflow.json` for active execution state
4. Filesystem for artifact existence
5. Delegation records for orchestration provenance

### Deterministic Auto-Repair

Allowed when the next action is unambiguous:

- rebuild missing `workflow.json` in memory
- reset stale resume pointers
- roll workflow phase backward when an expected artifact is missing
- reconcile completed artifacts forward when they match the active spec snapshot

### Ambiguous Recovery Cases

Stop and ask if any of these happen:

- two plausible active slides exist
- template ending behavior cannot be inferred safely
- more than one candidate artifact could be canonical
- workflow or artifacts suggest newer work than committed state, but not clearly enough to adopt automatically

### Resume Algorithm

1. Load `state.json`, `workflow.json`, and `decisions.json`
2. Normalize legacy fields in memory
3. Validate committed state, workflow state, and artifact existence
4. Apply deterministic repairs
5. Resume from `workflow.resume.todo_id`
6. If `workflow.resume` is stale, use the first incomplete todo for the active slide

---

## Delegation Model

Delegate by default for:

- research with internal/external verification
- complex slide generation
- visual QA for fresh-eyes review

Persist enough delegation context to recover safely:

- task/session refs when available
- compact spec snapshot
- expected outputs
- produced outputs
- retry count and last error

Delegation records should be good enough to reconcile background work that finishes after the main session loses memory.

Whenever orchestration code launches or completes delegated work, update `workflow.json.delegations` with the compact task record instead of relying on chat history alone.

The primary agent remains responsible for:

- maintaining `state.json` and `workflow.json`
- validating artifacts before confirmation
- gating compile and user confirmation

---

## Artifacts and Confirmation

Required before a slide is confirmed:

- `slides/slide-N.js`
- `slides/slide-N.pptx`
- preview/QA evidence required by the active workflow
- committed slide record added to `state.json`

After render completes, `workflow.json` should update the active slide's artifact entry and move resume state toward `qa`.

After QA completes, store the QA report and preview artifact paths in `workflow.json.artifacts`, then move the workflow toward `confirm_commit` only if QA passed.

Compile-critical metadata:

- `id`
- `title`
- `type`
- `script`
- `rendered_pptx`
- `confirmed`
- `confirmed_at`

Workflow-quality metadata:

- `summary`
- `sources`
- `research_file`
- `revision`

Confirmation means:

- the user approved the slide
- compile-critical artifacts exist
- the committed slide record is written to `state.json`
- the workflow advances to the next slide or exits revision mode

---

## Template Semantics

### Detection vs Selection

- Detecting `template.pptx` is only an observation.
- Template mode becomes durable only after explicit user selection.
- Detection may suggest a profile and candidate layouts, but does not commit them.

### Template Profiles

- `generic`: unknown/custom template, minimal assumptions
- `known_internal_common`: optimized behavior for the most frequently used internal template family

Template profiles may influence:

- keyword-based layout discovery
- default blank-layout preference for content slides
- recommended ending behavior

Template profiles must not change:

- slide lifecycle rules
- confirmation rules
- compile safety invariants
- restore precedence

### Template Layout Discovery Rules

When template mode is enabled:

- discover layouts across all slide masters, not only the first one
- prefer `blank` for custom content slides because it preserves the master theme without placeholder conflicts
- use `cover` for the opening page only
- use `ending` only when `ending_mode == template`
- do not use cover/title layouts as generic content canvases

### Layout Resolution

Layout status is heuristic, not truth:

- `unresolved`
- `partial`
- `resolved_low_confidence`
- `resolved_high_confidence`

Template compile is allowed only when the roles needed by the chosen `ending_mode` are available.

---

## Ending Slide Policy

Canonical ending behavior is controlled by `ending_mode` only:

- `none`: no ending slide
- `generated`: add a generated closing slide in non-template mode
- `template`: add the template's ending layout in template mode

Rules:

- `generated` is valid for non-template compile
- `template` is valid only when template mode is enabled and the ending layout is resolved
- do not rely on `_ending` as a canonical outline structure

### Legacy `_ending` Compatibility

`_ending` in the outline is treated as a legacy/profile-specific shorthand:

- normalize it into `ending_mode`
- remove it from the authored outline
- never treat it as a regular slide that must go through research/discussion/generation

---

## Compile Policy

Compile always runs preflight first.

Preflight checks:

- schema validity
- workflow validity
- compile-critical artifact existence
- template/ending consistency
- deterministic repair opportunities
- active revision warnings

Compile rules:

- compile reads committed truth from `state.json` only
- workflow state is used only for contradiction detection and recovery hints
- unconfirmed WIP slides are excluded from the final deck
- neither compiler may silently skip or blank confirmed slides
- template compile must preserve committed slide order, including committed cover slides
- a template cover is added only when the project explicitly commits one as a slide artifact; the compiler must not synthesize an extra cover from title metadata alone

Common blockers:

- missing `script` for a confirmed slide
- missing `rendered_pptx` for a confirmed slide
- mode mismatch (`compile_deck.js` on a template project, or vice versa)
- invalid `ending_mode`
- ambiguous legacy normalization

Warnings that do not block compile:

- active revision on a committed slide
- low-confidence template profile/layout detection when required roles are still resolved
- missing workflow-quality metadata on a migrated legacy project

---

## Initialization Workflow

1. Ask language preference
2. Detect candidate template files inside the target project directory
3. Ask whether to enable template mode
4. If template mode is selected, resolve profile and candidate layouts
5. Confirm audience
6. Establish outline

Important:

- detecting a template does not enable template mode
- `scripts/init_project.py` checks `<project>/template.pptx`, not the shell's current working directory
- outline contains authored content only
- ending behavior is configured via `ending_mode`, not by adding synthetic `_ending` sections

---

## Per-Slide Working Procedure

### 1. Research

- identify slide claims
- verify important claims with internal/external sources
- save research notes in `research/slide-N-research.md`
- if research or generation runs through subagents, write/update the delegation record in `workflow.json.delegations`

### 2. Propose

- summarize research-backed content
- include title, layout, key points, and visual concept

### 3. Discuss

- refine with the user until unresolved feedback is cleared
- write durable decisions to `decisions.json`

### 4. Generate

- delegate non-trivial slide generation by default
- write/update `slides/slide-N.js`

### 5. Render

- render to `slides/slide-N.pptx`

### 6. QA

- generate preview artifacts
- check visual layout, clipping, overlap, and content accuracy
- write a QA report into `output/qa/slide-N.json`
- update workflow artifacts and move to `confirm_commit` only when QA passes
- if validation returns blockers, stop before mutating workflow state

### 7. Confirm and Commit

- ask for explicit user approval
- append committed slide metadata to `state.json`
- advance `workflow.json`

When confirm/commit happens, update both files together:

- `state.json.confirmed_slides` gains or updates the committed slide record
- `workflow.json` marks `confirm_commit` completed, updates `history`, and advances resume state to the next slide
- if the next slide exists in the outline, seed its default todo chain and WIP state automatically

---

## Revision Workflow

When revising a confirmed slide:

- keep the last committed slide as canonical until the revision is reconfirmed
- archive prior versions if needed
- track revision work in `workflow.json`
- warn during compile that an in-progress revision exists, but compile the committed version

---

## References

| File | Load When |
|---|---|
| `references/research-methodology.md` | Claim verification and research rigor |
| `references/visual-design.md` | Visual QA, typography, spacing, color rules |
| `references/research-slide-types.md` | Slide type templates and code patterns |
| `references/pptx-patterns.md` | Complex PowerPoint layout/diagram patterns |

Load guidance:

- use `research-methodology.md` when claims need verification depth or uncertainty handling
- use `visual-design.md` for render/QA work and any dense slide layout decisions
- use `research-slide-types.md` when choosing the structure for a new slide
- use `pptx-patterns.md` when building diagrams, connector-heavy layouts, or complex PowerPoint compositions

---

## Common Commands

```bash
# Initialize project
python3 scripts/init_project.py "Title" /path/to/project

# Validate / normalize / preflight
python3 scripts/validate_state.py /path/to/project

# Render a slide
node scripts/render_slide.js /path/to/project slide-N

# Record QA result and advance workflow
python3 scripts/report_qa.py /path/to/project slide-N output/qa/slide-N.json --passed

# Generate a simple QA report from workflow artifacts and advance QA status
python3 scripts/run_qa.py /path/to/project slide-N --check layout --check content

# Confirm a QA-passed slide and commit it into state.json
python3 scripts/confirm_slide.py /path/to/project slide-N "Slide Title" "One-line summary" --source "paper or code ref"

# Record or update delegation metadata for a slide workflow task
python3 scripts/record_delegation.py /path/to/project slide-N delegation-id slide_generation completed visual-engineering 1 '{"layout":"two-column"}' '["slides/slide-N.js","slides/slide-N.pptx"]'

# Compile final deck (non-template)
node scripts/compile_deck.js /path/to/project

# Compile final deck (template-based)
python3 scripts/compile_deck.py /path/to/project
```

## Environment Expectations

Required tooling:

- Python 3 with `python-pptx`
- Node.js with `pptxgenjs`
- LibreOffice / `soffice` for PDF conversion when generating previews
- Poppler tools such as `pdftoppm` for image extraction when needed

Language/font expectations:

- default language is `zh-CN`
- Chinese decks should use CJK-capable fonts such as Microsoft YaHei or Noto Sans CJK
- code snippets in Chinese decks should use a mono font with CJK coverage when possible

---

## Legacy Compatibility

Supported legacy normalization paths:

- `template: string | null` -> normalized template object
- top-level `template_layouts` -> moved into `template.layouts`
- `_ending` in outline -> normalized into `ending_mode`
- missing `workflow.json` -> reconstructed in memory when deterministic
- missing `confirmed` / `revision` on committed slides -> inferred conservatively

Legacy projects may compile with warnings when workflow-quality metadata is incomplete.
Legacy projects must still satisfy compile-critical artifact requirements.
