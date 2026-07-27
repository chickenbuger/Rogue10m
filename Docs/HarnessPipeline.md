# Harness Pipeline

This project uses a lightweight harness for Unreal Engine 5.8 development.
It is based on the role-separated pipeline described in `BaeJongHo/Unreal_Harness`, adapted for Codex and this repository.

## Purpose

Unreal work mixes C++, Blueprints, binary assets, generated code, editor-only state, and long builds.
The harness keeps those concerns separated so feature work is easier to review, test, and recover.

## Targeted Discovery

Before scanning source or content, classify the request with `Docs/ProjectReferenceMap.md`.

1. Inspect the listed primary reference path only.
2. Read the directly relevant files and their concrete dependencies.
3. Expand to an adjacent path only when an include, inheritance, call, asset reference, or error provides evidence.
4. Use repository-wide search only for cross-cutting changes or when the map has no valid route.

Keep generated and cached folders out of discovery. When ownership paths change, update the reference map in the same work item.

## Lazy Codex Overlay

For large or unclear requests, this project uses the Lazy Codex overlay defined in `Docs/LazyCodexHarness.md`.

The overlay does not require installing an external package. It adds a stricter work loop to this repository:

```text
Scope Gate -> Ultrawork Breakdown -> Architect -> Implementer -> Builder -> Reviewer -> Doc Writer -> Exit Gate
```

Use it when a request touches multiple gameplay systems, UI, data ownership, build settings, assets, or documentation.

The overlay adds four rules:

- Break big work into small Ultrawork Packets.
- Validate each packet with a concrete command or editor check.
- Route the work through the correct harness role.
- Stop repeated failed attempts and return to design or review.

## Pipeline Stages

| Game Pipeline | Harness Stage | Role | Output |
| --- | --- | --- | --- |
| Pre-production | 1 | Architect | `Feature/architect/<date>_<feature>.md` plan |
| Production | 2 | Implementer | Focused source/config/doc changes |
| Production / In-development Testing | 3 | Builder | Build result and compile-only fixes |
| Testing / QA Testing | 4 | Reviewer | Unreal-specific review findings |
| Distribution / Post-Production | 5 | Doc Writer | `Feature/doc/<date>_<feature>.md` result summary and DevLog update |

## Game Development Pipeline

Rogue10m follows this high-level development structure:

```text
Pre-production -> Production -> Testing -> Distribution -> Post-Production
```

- Pre-production: define the feature, scope, player-facing behavior, risks, and implementation plan.
- Production: implement the feature in C++, config, Blueprint setup instructions, or content organization.
- In-development Testing: build early and test while the feature is still being produced.
- Testing / QA Testing: verify integrated behavior on `test` before promoting to `main`.
- Distribution / Final Build: prepare stable builds, release candidates, and packaged output.
- Post-Production: handle DLC, patches, fixes, and future content updates.

The lower production/testing/distribution/post-production activities feed back into future packaging and patch work.
This means every feature should leave enough documentation for future release notes and patch notes.

## Stage 1: Architect

Architect work is read-first and design-focused.

- Use `Docs/ProjectReferenceMap.md` to inspect the smallest relevant set of classes, modules, config, assets, and branch context.
- Ask questions when the request changes core design, player experience, or technical ownership.
- Prefer UE 5.8 systems over legacy approaches.
- Decide the C++ / Blueprint boundary.
- Write a plan before implementation.

The plan must include:

- feature summary
- ultrawork packet list for large work
- touched modules and files
- new classes and responsibilities
- UPROPERTY/UFUNCTION exposure
- build dependencies
- validation plan
- risks and open questions

## Stage 2: Implementer

Implementation follows the plan.

- Keep changes scoped.
- Put gameplay behavior in C++.
- Use BP subclasses for data, asset references, and tuning.
- Avoid direct binary asset edits.
- Update `.Build.cs` only when a dependency is truly required.

## Stage 3: Builder

Builder work proves the project compiles.

Default command:

```powershell
.\Scripts\BuildEditor.ps1
```

If `.Build.cs` or module layout changed, regenerate project files first.
Compile fixes should be mechanical: includes, module dependencies, generated header order, export macros, or local const/type corrections.
Design changes go back to the Architect/Implementer stage.

## Stage 4: Reviewer

Review starts from the diff and focuses on Unreal-specific failure modes:

- GC tracking with `UPROPERTY` and `TObjectPtr`
- constructor vs `BeginPlay` responsibilities
- dynamic delegate `UFUNCTION` requirements
- Enhanced Input mapping and binding flow
- Tick usage and expensive per-frame lookups
- module boundaries and IWYU
- hard-coded asset paths
- generated/cache/binary file churn

Findings should identify file and line, severity, impact, and a concrete fix.

## Stage 5: Doc Writer

Write the result to `Feature/doc/` and update the daily DevLog.

Include:

- what changed
- why it changed
- ultrawork packets completed
- files touched
- build result
- review result
- editor or Blueprint setup still required
- test notes for the next playtest

## DevLog Rule

Every command that changes the repository must update the daily log:

```text
DevLog/YYYYMMDD.txt
```

- Create `DevLog/` if missing.
- Create the date file if missing.
- Append if the file already exists.
- Keep the text suitable for Tistory.
- Mark feature-level summaries as Notion candidates.

## When To Use The Full Pipeline

Use the full pipeline for:

- new gameplay systems
- player controls and combat
- AI, spawning, StateTree, or behavior logic
- HUD and menu flows
- save/progression systems
- room generation and level flow
- asset organization changes
- packaging, build, or automation changes

Tiny fixes can be direct, but still run the relevant build/check before calling the work done.
