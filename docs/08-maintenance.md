# 08 · Overnight maintenance and publication

## Trigger and consistency model

The installer configures a persistent 03:00 systemd user timer when available. Manual `./inhabyt --maintain` uses the same interpreter and entry point. The command acquires a nonblocking profile lock. With no journal it reports an uninitialized agent. Maintenance constructs the Agent in a mode that skips normal hardware discovery and startup seeding. [setup L79–107](../setup#L79-L107) · [inhabyt L7–9](../inhabyt#L7-L9) · [maintenance.py L140–153](../maintenance.py#L140-L153) · [maintenance.py L228–231](../maintenance.py#L228-L231) · [agent.py L149–166](../agent.py#L149-L166)

Three values serve different roles. `cursor` is a high-water mark over selected events. `through` is the latest conversation ID. `inventory` hashes skill and note paths and contents and includes worker, embedding model, skill budget and page size. Unchanged cursor and inventory return early. A pass can cover more than a calendar day. [maintenance.py L12–28](../maintenance.py#L12-L28) · [maintenance.py L140–159](../maintenance.py#L140-L159)

## Review sequence

1. Embed fragments of newly completed questions. Rebuild compatible style counts from observed persona and viewpoint events for non-retracted answers. Embed eligible new conversational answers and current note fragments. [maintenance.py L154–173](../maintenance.py#L154-L173)
2. Require a recognized worker tokenizer. Review existing shortcut bindings, repeated routines and oversized methods. The default skill budget is one third of context after reserving reply space. `INHABYT_SKILL_TOKENS` can override it. [maintenance.py L12–21](../maintenance.py#L12-L21) · [maintenance.py L73–137](../maintenance.py#L73-L137) · [maintenance.py L174–181](../maintenance.py#L174-L181)
3. Count selected failures since the previous cursor. Apply proposed plans in memory, embed resulting labels and measure their combined size. Oversized labels split into library groups only when there is meaningful group diversity. [maintenance.py L182–198](../maintenance.py#L182-L198)
4. Begin an immediate SQLite transaction and recheck progress and inventory. Write qualifying shortcuts into their existing Markdown files, record the new inventory and publish the review. Each file is replaced individually. The SQLite transaction covers journal entries only. [Publication](../maintenance.py#L199-L222)

## Which changes qualify

**Repeated actions.** Review checks the worker, skill signature and receipts on separate completed turns. It requires the same verified player URL and fullscreen state, or the same sequence of supported argument-free checks. A different result, an edited method or an existing shortcut prevents promotion. [Evidence and promotion](../maintenance.py#L49-L106)

**Large procedures.** A section candidate retains the preamble and a complete level-two Markdown section. Fenced code, missing content, ambiguous names, collisions, overly large parts and existing shortcuts can prevent a split. The worker is asked whether sections make sense independently. If the review input cannot fit, the independence check declines the split. [skills.py L42–55](../skills.py#L42-L55) · [maintenance.py L31–46](../maintenance.py#L31-L46) · [maintenance.py L108–137](../maintenance.py#L108-L137)

**Applying a split.** A matching plan constructs derived entries and replaces the in-memory parent body with navigation instructions. Where possible it narrows each part to already-declared built-ins mentioned there. The original disk file remains authoritative and changing it invalidates the prior plan. [skills.py L97–119](../skills.py#L97-L119)

## Audit findings

- **Publication is atomic only for the review event.** Cache writes precede the final transaction and may remain after a rejected publication. The inventory recheck observes files at a point in time. It cannot lock out an external editor. [agent.py L201–213](../agent.py#L201-L213) · [maintenance.py L154–220](../maintenance.py#L154-L220)
- **Failure totals are selective.** Progress excludes standalone result failures and some decision events. A trailing tool error may remain beyond the cursor until a qualifying event advances it. The summary cannot substitute for querying raw events during an incident. [maintenance.py L24–28](../maintenance.py#L24-L28) · [maintenance.py L182–189](../maintenance.py#L182-L189)
- **Maintenance has a stricter tokenizer dependency than chat.** Unrecognized tokenizers can use byte accounting in the chat fitter. Maintenance raises before publishing its plan. [context_window.py L14–20](../context_window.py#L14-L20) · [context_window.py L45–49](../context_window.py#L45-L49) · [maintenance.py L174–181](../maintenance.py#L174-L181)
- **No forced nightly rewrite.** The reviewer writes a skill only when a shortcut qualifies. Splits remain derived views. It leaves the conversation and model weights alone.

**Acceptance check · pending.** After normal use of a repeated workflow, run maintenance on that profile. Compare its reported review with the next request's actual skill binding and the original Markdown. A second pass without new work should report no changes. Edit the original skill and check that the previous derived plan ceases to apply.

[Return to the audit index](README.md)
