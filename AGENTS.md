# glean-mac - agent notes

## What it is

`glean-mac` is the native SwiftUI frontend for the Glean/paper-intake workflow.
It complements the CLI/TUI repo in `~/tools/glean`.

## Project rules

- Follow the app icon policy in this generated instruction file for all icon
  work.
- Prefer SwiftUI/macOS-native controls and system behaviors over custom chrome.
- Keep the app bundle and `~/Applications` deployment path aligned with
  `build-app.sh`.
- Preserve the local-first workflow around Glean records and paper-intake state.

## Commands

```bash
swift test
swift run
./build-app.sh
```

# Apple app work

Load skill `apple-app-build` when building, running, testing, or icon-designing
macOS/iOS apps. Full detail lives in `policies/macos-app-building.md`,
`gui-app-testing.md`, and `apple-app-icon-design.md` — not inlined here.

# Python environment

Load skill `python-env` (or read `policies/python-env.md` via `agent-policies`)
when creating or changing Python environments or dependencies. Do not paste
full env SOPs into this file.

# External-facing prose (pointer)

When creating or editing prose someone other than Osamu will read (emails,
reviews, feedback, letters, student materials, public docs), treat it as
**external**. Private notes, scratch drafts, plans, and agent-only working
files are **internal**.

## Substantial external writing (plan with human)

For new or heavily revised sendable text:

1. **Agree a writing plan with Osamu first** (chat, plan mode, or a short outline
   Osamu endorsed). Do not invent private ideation and call the product done.
2. **Draft** from that plan using skill `write-external-prose` and
   `writing-style/voice.md` + `rules.md`.
3. **Proofread** with `writing-style/proofread-rubric.md` when stakes warrant
   (default for new/substantial external files under the stop-hook).

Mechanical micro-edits (typos, user-dictated wording) skip planning theater;
refresh proofread hash if the gate requires it.

## Full policy and registry

Registry shape (`.prose-files.json`) and proofread hash requirements:

- skill `agent-policies` → `policies/external-facing-prose.md`
- drafting: `writing-style/voice.md`, `rules.md`
- proofreader checklist: `writing-style/proofread-rubric.md`

Hooks require registry audience + current proofread for changed external files.
They also persist `voice.human_edited` when Osamu edits a sendable file or a
later turn applies his feedback. Later sessions read that flag; they do not
need this chat. Hooks do **not** require an autonomous ideation file path.
