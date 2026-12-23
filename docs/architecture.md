# Inhabyt architecture

A single request can involve several models and tools. The [incoming route](02-interface-voice.md#how-a-reply-finds-its-way-back) determines who receives the answer. The [task router](03-orchestration.md#follow-one-request) selects a worker when the speaker needs help. Those decisions have different lifetimes. A worker can hand off part of a job while the reply stays bound to the original request.

## Runtime topology

```mermaid
flowchart TD
    Text["Desktop or terminal text"] --> Local["Local speaker selection"]
    Mic["Microphone or audio file"] --> Whisper["Local Whisper"]
    Whisper --> Local
    Telegram["Telegram private text"] --> Contact["Contact lookup by sender ID"]
    Local --> Request["Question and immutable reply route"]
    Contact --> Request
    Request --> Ask["Agent.ask"]
    Ask --> Evidence["Recent dialogue, session recall and notes"]
    Evidence --> Speaker["Speaker with name, channel and reply mode"]
    Evidence -->|evidence gap| Memory["Memory worker"]
    Speaker -->|recall| Memory
    Memory -->|findings| Speaker
    Speaker -->|plan_task| Worker["Specialist with matching skills and tools"]
    Worker -->|results| Speaker
    Worker --> Tools["Browser, desktop, files and services"]
    Worker --> Reader["Document reader and writer"]
    Memory --> Reader
    Speaker --> Answer["Record final answer"]
    Answer --> Deliver["Channels.deliver"]
    Request -.->|original route| Deliver
    Deliver --> Display["Local transcript"]
    Deliver -->|aloud| Audio["Piper and PipeWire"]
    Deliver -->|Telegram| DM["Reply to original message"]
```

The diagram follows conversation turns. The [setup wizard](01-installation.md) prepares the runtime and [overnight maintenance](08-maintenance.md) reviews completed turns in a separate process. During a turn, most workers run in the same Python process. They share the journal, [prompt fitting](04-context.md) and local Ollama endpoint.

## Execution and state ownership

| Owner | Lifetime | State and responsibility |
|---|---|---|
| Checkout and installer | Until moved or refreshed | Source, virtual environment, voice assets, shared UI assets, shortcuts and timer installation. [setup L14–23](../setup#L14-L23) · [setup L52–109](../setup#L52-L109) |
| User profile | Across launches | Identity, contact mappings, Telegram polling offsets, notes, skills, plugins, browser state, journal, documents and configured services. [Storage](guide.md#profiles-and-maintenance) · [Contacts](../channels.py#L30-L52) |
| Application process | Window or terminal lifetime | Local speaker names by input, SQLite connection, session ID, reader indexes, browser state, built-ins and cancellation event. [Startup](../agent.py#L106-L183) · [Channel state](../channels.py#L30-L52) |
| Request | Input through delivery | Original route, user event, recent and retrieved evidence, browser override and action receipts. [Request](../agent.py#L540-L626) · [Delivery](../channels.py#L93-L110) |
| Nested model loop | Delegation through return | Task, local skills, visible functions, pending pages and tool exchanges. The worker returns its findings to the caller. [Branch state](../agent.py#L654-L693) · [Generation loop](../agent.py#L741-L783) |

## Compute paths

| Responsibility | Model or engine selected by this tree | Evidence |
|---|---|---|
| Main response | `INHABYT_MODEL`, default `qwen3.5:9b` | [agent.py L20–36](../agent.py#L20-L36) · [agent.py L758–770](../agent.py#L758-L770) |
| Task, reader, writer and review | `INHABYT_WORKER`, defaults to main model | [agent.py L20–24](../agent.py#L20-L24) · [reader.py L165–177](../reader.py#L165-L177) · [writer.py L93–97](../writer.py#L93-L97) · [maintenance.py L31–46](../maintenance.py#L31-L46) |
| Embeddings | `qwen3-embedding:0.6b` via localhost with truncation disabled | [agent.py L201–213](../agent.py#L201-L213) |
| Decisions | Default D1 through local Transformers on CUDA when available, otherwise CPU. Alternative choices change the routing path. | [memory.py L17–65](../memory.py#L17-L65) · [persona.py L96–132](../persona.py#L96-L132) |
| Vision and plugin synthesis | Explicit `qwen3.5:4b` calls | [actions.py L93–109](../actions.py#L93-L109) · [actions.py L118–139](../actions.py#L118-L139) |
| Voice | CPU Whisper, Piper and PipeWire | [voice.py L14–47](../voice.py#L14-L47) |
| Optional external assistance | Explicitly configured HTTP service | [services.py L73–83](../services.py#L73-L83) |

Changing the main model does not automatically replace all inference paths. Ollama chooses where to run each model. Inhabyt logs the loaded models after a response for diagnostics. The decision model independently selects CUDA or CPU through PyTorch. A speech failure can occur after a complete text answer. [agent.py L361–387](../agent.py#L361-L387) · [memory.py L35–43](../memory.py#L35-L43) · [app.py L14–23](../app.py#L14-L23)

## How to investigate a disputed answer

Follow evidence in this order. Event IDs and history IDs belong to separate tables. A `source` field means the user event on an answer but can mean a source receipt elsewhere. Use the emitting function to interpret it.

1. **Find the turn.** Match the visible exchange to `history.id` and the `answer` event's `turn`. Use that event's `source` and `session` to recover the original request. A failed request may have a user event and no history row. [agent.py L540–554](../agent.py#L540-L554) · [agent.py L618–626](../agent.py#L618-L626)
2. **Reconstruct input.** Compare `retrieval` candidates with the actual `input.messages`, `budget.retrieved` and `budget.session_turn`. Excerpt IDs are hashes of labeled text. A high retrieval rank alone does not prove inclusion. [agent.py L324–345](../agent.py#L324-L345) · [context_window.py L9–10](../context_window.py#L9-L10) · [context_window.py L76–83](../context_window.py#L76-L83) · [agent.py L349–360](../agent.py#L349-L360)
3. **Separate model proposal from execution.** `output` records a model message. A tool call event precedes execution. A result links back by call ID. Match the nested result with the outer task's summary. The speaker can finish without running a tool. [agent.py L366–385](../agent.py#L366-L385) · [agent.py L469–518](../agent.py#L469-L518) · [agent.py L760–783](../agent.py#L760-L783)
4. **Check the external effect.** For a file, read it back. For a player, identify the browser and inspect its current state. For an application launch, look for the window. For a document claim, reopen the supporting source lines. Each tool proves a different postcondition. [actions.py L18–24](../actions.py#L18-L24) · [browser.py L240–255](../browser.py#L240-L255) · [desktop.py L64–73](../desktop.py#L64-L73) · [reader.py L453–491](../reader.py#L453-L491)
5. **Check who received the answer.** Match `answer.source` to the inbound event. The actor and recipient swap places. The channel stays the same. An answer in history establishes generation. For voice, inspect `speech.frames` and `speech.interrupted`. For Telegram, look for a `delivery` event for each part and check the destination chat. [Delivery code](../channels.py#L93-L110) · [Telegram recovery](14-services.md#telegram-direct-messages)

## Cross-system failure boundaries

- **No transaction spans desktop effects, history, speech and learning.** A partial failure calls for checking the last completed side effect before retrying. This is especially important for sending mail and publishing documents. [services.py L65–71](../services.py#L65-L71) · [writer.py L301–331](../writer.py#L301-L331)
- **Several components share the profile.** The maintenance lock coordinates maintenance runs. It does not serialize ordinary chat, browser actions or other profile writers. The reviewer rechecks its publication inputs separately. [maintenance.py L199–231](../maintenance.py#L199-L231) · [agent.py L106–146](../agent.py#L106-L146)
- **Prompt size and stored data grow differently.** Fitting removes complete context items, while the journal can retain raw results, model inputs and extracted manuscripts. The profile can grow even with a stable model window. [context_window.py L84–101](../context_window.py#L84-L101) · [agent.py L353–364](../agent.py#L353-L364) · [agent.py L492–511](../agent.py#L492-L511) · [writer.py L319–330](../writer.py#L319-L330)
- **A checkout needs the imported modules.** Both the launcher and the conversation path have dependencies outside their entry scripts. Check the [source inventory](sources.md) when preparing a release.

[Return to the audit index](README.md)
