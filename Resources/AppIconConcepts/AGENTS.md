# Glean app-icon concept workspace

Before doing any app-icon work in this directory, read:

1. The repository `AGENTS.md` and `APPLE_APP_MAP.md`.
2. `ICON_DESIGN_WORKFLOW.md`, including its current-state block and latest
   decision-log entry.
3. The `apple-app-build` skill and the current Apple app-icon policy available
   from one of the provider policy roots listed by that skill.

`ICON_DESIGN_WORKFLOW.md` is authoritative for the active phase, approved
decisions, exclusions, and next permitted action. Do not cross an aesthetic
gate or promote a form, palette, or material treatment without an explicit
user decision recorded there.

Generic consent such as "proceed," "continue," approval of this workflow, or
permission to work autonomously does not pass an aesthetic gate. Gate approval
must identify the reviewed artifact or expressly approve the named gate, and
the artifact IDs must be recorded in the decision log.

Keep these invariants:

- Preserve the dense academic-packet thesis while its exact construction and
  palette remain open.
- Do not use one-shot generated artwork as a final candidate, ask an AI system
  to select its own output, or recursively regenerate an AI critique.
- Do not invent palettes from broad mood adjectives. Use attributable physical
  references and the palette gate in the workflow.
- Treat `ArchivalPacket.icon` as a frozen technical proof, not an approved
  visual direction.
- Do not replace the shipping `Resources/AppIcon.icon` until the workflow state
  records explicit final approval.
- Verify the standalone Icon Composer version before the material phase; an
  accepted download agreement is not evidence that version 2 is installed.
- Update the workflow state and append a decision-log entry after meaningful
  progress or a new user decision. Never rewrite earlier decision history.
- Keep durable editable source and decision records in this directory. Put
  ordinary rendered exports in `.build`. A comparison board may be promoted
  alongside its source and deterministic hash manifest only when it is the
  exact evidence for a user decision gate; never version a reproducible binary
  in place of its SVG or `.icon` source.
- Put reusable Icon Composer build or review tooling in `apple-app-tools` and
  update the Apple app blueprint; keep Glean-specific artwork here.
