# 07 · Skills, super-tools and specialization

## What gets persisted

A skill lives under the active profile at `skills/<name>/SKILL.md`. YAML holds its name, description and metadata. The body holds the method. The containing folder is the catalog key. The loader hashes that key plus the full text, reports malformed entries and reads the latest maintenance snapshot. A lesson bypasses derived plans so edits target the underlying procedure. [skills.py L57–96](../skills.py#L57-L96)

A worker uses `save_skill` to save the method, description and tools. The first recognized specialist tool or group identifies the owner, with the current workspace as the fallback. Saving over an existing method replaces its metadata, so a changed method needs fresh evidence before compaction. [Skill storage](../skills.py#L168-L198)

| Mechanism | Scope and behavior | Code |
|---|---|---|
| Ordinary method | A worker can load its own methods and general methods. The speaker delegates through `plan_task`. | [Skill activation](../skills.py#L222-L250) |
| Super-tool | A fixed schema named `run_<slug>` and ordered steps. Registered dynamically during skill activation. Revalidates supported steps, invokes built-ins and returns fresh results. | [skills.py L26–40](../skills.py#L26-L40) · [skills.py L200–220](../skills.py#L200-L220) |
| Plugin | A separately installed executable with its own schema and group. Reloaded from the profile during tool refresh. | [agent.py L183–192](../agent.py#L183-L192) · [Execution report](11-execution.md) |
| Library | An owner recorded in Markdown. Older skills can derive their owner from the tools they declare. Web search and web playback share the browser library. | [Owners](../skills.py#L120-L133) |

## Selection and activation

The worker compares names and descriptions in its own library and the general library. An explicit name wins. Otherwise the best score must exceed both 0.60 and the highest tool-group score. If the delegated task misses, the first worker also checks the original user wording. [Matching](../skills.py#L265-L278)

`use_skill` expands declared groups into tool names, tries binding the saved shortcut, pins the tools and logs activation. A binding failure logs `shortcut_unavailable` and retains the method. The ordinary task suite remains expandable. One match per selection pass does not imply one active skill per turn. [skills.py L222–250](../skills.py#L222-L250) · [agent.py L290–309](../agent.py#L290-L309) · [agent.py L390–403](../agent.py#L390-L403)

The reader inherits the current body of active file or reading methods, or compatible prior methods when no current ones match. Unrestricted methods qualify. Lesson mode suppresses inheritance. This is how a user can develop a particular analysis method without embedding a profession in the reader. [skills.py L252–260](../skills.py#L252-L260)

## How a routine becomes reusable

- **Machine discovery** can create sound and default-application shortcuts once. [skills.py L152–165](../skills.py#L152-L165)
- **Playback** records the stable URL and fullscreen state that the player verified. A new search that selects a different video counts as a different result.
- **Combined checks** can group two or more distinct, supported, argument-free reads in the same order.
- **Overnight review** compares receipts from separate completed turns that used the same unchanged method. Two or more matching runs qualify. A disagreement leaves the method alone. [Review logic](../maintenance.py#L49-L106)

## Audit findings

**Preferences and routines have different evidence.** A Firefox preference lives in notes. The worker can nominate a routine when exactly one skill is active and its actions succeeded. Review writes the shortcut and receipt IDs into that skill. There is no new skill name to generate from the wording of a replay.

**The super-tool is the receipt boundary.** Bound steps call built-in methods directly. The outer dispatcher records one aggregate return. If a later step raises, earlier effects may exist without individually logged dispatch results. A plugin's arbitrary program cannot become a repeatable built-in merely by naming it in the skill. [skills.py L11–39](../skills.py#L11-L39) · [skills.py L200–220](../skills.py#L200-L220) · [agent.py L469–501](../agent.py#L469-L501)

**Loading and execution are separate events.** A `skill` event shows which worker loaded the method. Check the following `call` and `result` to see whether it chose the shortcut or the individual tools. The original instructions remain accessible with `use_skill`.

**Acceptance check · pending.** Teach a method for reviewing a recurring type of document. Use it on another file without naming the method, inspect which skill reached the worker and compare the output with the requested format. Correct the procedure and verify subsequent work reflects the edited Markdown.

[Return to the audit index](README.md)
