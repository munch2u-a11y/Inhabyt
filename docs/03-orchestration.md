# 03 · Turn orchestration, delegation and tool receipts

The [reply channel](02-interface-voice.md) belongs to the request. The [task workspace](07-skills.md) belongs to a branch of work. For example, a browser worker can carry out a request from Telegram without receiving a bot token or choosing a chat ID in its tool arguments.

## Follow one request

1. The application associates the text with a route. [`Agent.ask`](../agent.py#L540-L563) records the original text, sender, recipient and channel. It starts a session on the first user event, converts oversized input into a working request and refreshes tools and browser state.
2. The speaker receives relevant history, notes and [the active speaker and channel](06-persona-decisions.md#who-is-speaking). An evidence check can ask the memory worker for more context before generation. [Context assembly](../agent.py#L564-L617)
3. The speaker can answer, save a preference, look up history or delegate with `plan_task`. A named skill routes to its owner. Otherwise D1 chooses a workspace from the available groups, with embedding similarity as a fallback. [Workspace selection](../agent.py#L628-L652)
4. [Task workers](../agent.py#L654-L693) receive the person’s name when known. Their tool results feed subsequent model calls. They return findings to the caller, which can request more work.
5. The final answer is saved with the original route and any routine candidates. [The response handler](../app.py#L14-L23) delivers it through the originating channel. A failed delivery can leave a complete answer in history.

## Tool visibility and isolation

| Path | Model-facing interface | Enforcement |
|---|---|---|
| Speaker | `plan_task`, `recall`, `remember` outside lessons and `next_page` when needed. | [Speaker tools](../agent.py#L714-L730) |
| Task worker | Shared core, its own tool groups and tools pinned by a matching skill. It can load another group or delegate a distinct task. | [Worker tools](../agent.py#L654-L714) |
| Document worker | `consult_source` with the source receipt injected by the caller. Only pages created in this scope are exposed. | [agent.py L741–757](../agent.py#L741-L757) · [agent.py L776–783](../agent.py#L776-L783) |
| Memory worker | Search and optional document queries supplied as a specific method dictionary. | [memory.py L309–349](../memory.py#L309-L349) · [agent.py L741–762](../agent.py#L741-L762) |

The decorator sets a group attribute. Schema generation reads declared parameters or infers string, boolean and integer properties from signatures. Each dispatch records arguments, checks the tool name against the available table, calls Python, serializes results and logs a receipt. Model JSON schema describes arguments, while Python functions perform the operative validation. [agent.py L49–71](../agent.py#L49-L71) · [agent.py L469–492](../agent.py#L469-L492)

A branch has its own request, loaded skills, available tools and pending pages. The first worker can use the original wording for skill lookup if the delegated task loses the purpose. A nested task can call another workspace. Returning restores the caller’s state. The journal, notes, browser session and action receipts are shared. [Branch lifecycle](../agent.py#L654-L693)

## Receipts and failure semantics

- **Trace a result.** Join `result.payload.call` to the event ID of `call`. The model sees the result event ID in a receipt prefix. Original values remain retrievable even when the model receives an overview or page. Answer events link to user events and history turns, while ordinary calls carry no explicit parent request ID. Interleaved processes complicate reconstruction. [agent.py L193–196](../agent.py#L193-L196) · [agent.py L469–538](../agent.py#L469-L538) · [agent.py L619–623](../agent.py#L619-L623)
- **Tool success has layers.** A caught exception sets the error flag and marks skill learning as failed. A normal return containing an application-level error may still have `error=false`. Media status has a special stop condition. Inspect the payload and the tool's independent read-back before interpreting a success. [agent.py L482–501](../agent.py#L482-L501)
- **A repeat guard is local.** An identical non-paging call from the immediately preceding step stops the speaker or returns observations from a delegated worker. Longer cycles and changed arguments can continue. Multiple calls within a response run serially. [agent.py L767–783](../agent.py#L767-L783)
- **Persistence is incremental.** SQLite autocommit and separate history and event writes permit an action receipt without a final answer, or a history row without session metadata after interruption. A cancellation raised inside dispatch can leave a call with no result. [agent.py L106–146](../agent.py#L106-L146) · [agent.py L469–492](../agent.py#L469-L492) · [agent.py L619–626](../agent.py#L619-L626)

**Acceptance check · pending.** Ask for a sound check through the normal window. Compare the displayed answer with the active desktop player and system volume. Trace the outer delegation and inner observations. Ask for clarification of that result and confirm the second answer uses the same conversation.

[Return to the audit index](README.md)
