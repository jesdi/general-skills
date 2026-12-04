---
name: pr
description: "Use when writing a PR body."
metadata:
  credits:
    skill: show-me
    author: Dex Horthy
    organisation: Humanlayer
    url: "https://github.com/humanlayer/skills/blob/main/plugins/show-me/skills/show-me/SKILL.md"
---

<!--
Modified copy of https://github.com/mattpocock/skills/tree/c55ee46073ed923f86ce59a5eb3b6d895095d1b7/skills/in-progress/pr
(mattpocock-skills v1.2.3). Copyright (c) 2026 Matt Pocock, MIT — see LICENSE.
Changes: a Why section opens the body; Summary became Flow and Architecture, Mermaid
diagrams that mark what is new, changed and removed and are parse-checked; Changes and
Follow-ups sections were added; the pseudocode and call-tree sketches were dropped.
-->

Write the PR body to a file from this template, then pass the [check](#check).

````markdown
## Why

<the goal, 1-2 sentences>

**Background:** <the history behind this change, with links>

Closes #<issue>

## Flow

<Mermaid diagram per new or changed logic flow>

## Architecture

<Mermaid diagram of the new or changed structure>

## Changes

| Area | What changed |
| ---- | ------------ |
| <cohort> | <one line> |

## Evidence

- **Before:** <screenshot/output/failing test run>
  **After:** <screenshot/output/passing test run>

## Merge Danger

**Door:** <one-way or two-way>

<optional: description>

**Blast Radius:** <one-word description>

<optional: potential ramifications of merge>

## Follow-ups

**After merge:**

- [ ] <step this PR needs to take effect, in run order>

**Later:**

- <work left out of scope, with its issue link>
````

## Sections

Skip all preambles and keep prose brief. Use the user's domain language from `CONTEXT.md`.

`Why`, `Evidence` and `Merge Danger` are always present. Every other section, and every optional line of the
template, appears only when its condition below holds; otherwise leave it out, heading included.

### Why

State the goal: the problem this PR solves or the outcome it buys. The diagrams describe the diff; `Why` gives the
reason for it.

- **Background** when history explains the change: an earlier attempt, an incident, a reverted PR, a decision that
  constrains this one. Link to it rather than retell it.
- **Closes** when an issue exists.
- When the diff changes neither a logic flow nor the structure (docs, a typo, a version bump), end `Why` with the
  line `No flow or structure change.`

### Flow

Required when the diff adds or changes a logic flow. Pick the diagram by the kind of flow:

- `sequenceDiagram` for interaction between components
- `flowchart TD` for branching logic
- `stateDiagram-v2` for a state machine

```mermaid
sequenceDiagram
    participant UI
    participant Daemon
    participant Cache
    UI->>Daemon: save content
    rect rgba(46, 160, 67, 0.25)
        Daemon->>Cache: look up content hash
        Cache-->>Daemon: hit
    end
    Daemon-->>UI: result
```

🟩 new

### Architecture

Required when the diff adds, removes or moves a module, or changes an edge between modules. Use `flowchart LR` with
one `subgraph` per module or package.

```mermaid
flowchart LR
    subgraph commands
        run["run command"]
        expand["expand skill mention"]:::new
    end
    subgraph sessions
        store["session store"]:::changed
        legacy["legacy transport"]:::removed
    end
    run --> expand --> store
    classDef new fill:#d1f5d8,stroke:#1a7f37,color:#0b3d1a
    classDef changed fill:#fff1c2,stroke:#9a6700,color:#3d2b00
    classDef removed fill:#ffd7d5,stroke:#cf222e,color:#5c0d12,stroke-dasharray:4 3
```

🟩 new · 🟨 changed · 🟥 removed

For a file-layout refactor, a `diff` file tree may follow the diagram:

```diff
 src/
 ├── commands/
+│   └── show-me.ts       # expands the slash command
-└── transport.ts
+└── transport/
+    ├── client.ts
+    └── stream.ts
```

### Diagram rules

Each diagram shows the state after the PR and marks the change:

- **Marking**: copy the three `classDef` lines above verbatim and tag nodes `:::new`, `:::changed` or `:::removed`.
  In a `sequenceDiagram`, wrap new messages in the green `rect` above and name changed or removed ones in a `Note`.
  Under each diagram, put the legend line with the colors it uses.
- **Budget**: at most 2 diagrams per section and 15 nodes per diagram. When a diagram outgrows that, draw modules
  in place of functions.
- **Framing**: an unchanged node earns its place by connecting to a changed one.
- **Syntax**: GitHub shows an error box in place of a diagram that fails to parse. Node ids are plain letters and
  digits, and `end` is reserved. Put every label in double quotes: `save["save(file), then retry"]`. Sequence
  messages and notes are plain words: `;` ends the statement and `#` starts an entity.

### Changes

Present when the PR touches more than 5 files. One row per cohort, a group of files that changed for one reason.

### Evidence

Concrete evidence that the change works. Show a before and after.

Screenshots are S-tier - when the environment is set up for it and the change is visual.

Execution-based evidence is A-tier. Test results, console output. Show the exact test that now fails and passes, using pseudocode.

### Merge Danger

Describe whether it's a one-way or two-way door. You can walk back through two-way doors, but not one-way doors. A PR that is cheap to roll back is lower risk. Changes that involve destructive actions or hard-to-reverse decisions are one-way doors.

The blast radius is the potential impact or scope of the changes introduced by this PR. Consider all possibilities. Examples are layout shift, breakages for consumers, mobile responsiveness, etc.

### Follow-ups

Present when something remains after this PR.

- **After merge**: what must happen for the PR to take effect (a migration, a release, a flag), as a checklist in
  run order.
- **Later**: work deliberately left out of scope. Link each item's issue when one exists; otherwise the line says
  what and why on its own.

## Check

Run `python3 check_mermaid.py <body-file>` from this skill's folder. The body is done when it exits 0.

- Exit 1 names each block that fails to parse: fix it and run again.
- Exit 2 means mermaid-cli cannot run here: use the body, and tell the user in chat that the diagrams were not
  parse-checked.
