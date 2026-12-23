# 06 · Persona, evidence checks and routing

## Who is speaking

The application supplies the current speaker, channel and output mode to [`persona.prepare`](../persona.py#L96-L132). The [introduction](../identity.py#L48-L55) uses the name when available. The prompt still includes the channel and reply mode on a teaching turn or after a tone-classification error. Tone and stance can change without changing the destination.

In the [recorded channel switch](02-interface-voice.md#observed-channel-switches), the voice prompt included “I'm talking with Ben” and “I'm replying aloud via voice.” The next keyboard turn included “I'm talking with Maya” and “I'm replying in text via terminal.” Those details came from the incoming route. The model never needs to generate a routing tag. [Delivery](../channels.py#L93-L110) uses the route captured before generation.

## Three separate decisions

1. **How to respond.** The profile supplies the agent’s identity, voice and starting temperament. The speaker can receive task, chat, banter, reflection or support instructions plus a compatible mannerism. Teaching requests bypass tone inference.
2. **Who takes the task.** The speaker decides whether to call `plan_task`. For a new goal, D1 chooses a workspace using the available tools. An explicitly named skill already identifies its workspace. [Routing](../agent.py#L628-L652)
3. **Whether evidence is sufficient.** If prior material exists and the request qualifies, the speaker can invoke recall before generating. The memory worker can check its own search results again. A missing verdict supplies a search query or reuses the original question. [agent.py L599–606](../agent.py#L599-L606) · [memory.py L108–138](../memory.py#L108-L138) · [memory.py L313–349](../memory.py#L313-L349)

## Models and fallback behavior

| Configuration | Runtime path | Consequence |
|---|---|---|
| Default D1 | Pinned local Transformers model. PyTorch uses CUDA when available, otherwise CPU. It uses bfloat16 on supported CUDA devices and float32 elsewhere. The binary memory decision uses a strict probability above 0.5. | Supports both tone routing and evidence decisions. [memory.py L17–44](../memory.py#L17-L44) · [memory.py L67–100](../memory.py#L67-L100) |
| Other registered checkpoint | Same checkpoint loader and a categorical evidence question. | The worker classifies mode, style and stance. [memory.py L17–26](../memory.py#L17-L26) · [memory.py L67–100](../memory.py#L67-L100) · [persona.py L96–122](../persona.py#L96-L122) |
| Other nonempty checker tag | Ollama structured decision via the shared generation path. | Can supply a rewritten search query. The worker separately classifies tone. [memory.py L108–138](../memory.py#L108-L138) · [persona.py L41–49](../persona.py#L41-L49) |
| Empty checker setting | Skip evidence checking. | Tone classification can still invoke the worker. [memory.py L108–113](../memory.py#L108-L113) · [persona.py L110–122](../persona.py#L110-L122) |

D1 temporarily disables the PyTorch fast path during classification, restores it in `finally` and discards a result at the configured model length. The setup path downloads named revisions. Inference loads cached code with `trust_remote_code=True`. The checkpoint is part of the executable dependency boundary. [setup L39–49](../setup#L39-L49) · [memory.py L30–62](../memory.py#L30-L62)

## How personality persists

Task and support modes skip mannerism and earlier-view recall. Banter admits humor styles. Other conversational modes draw from non-humor styles. A current compatible cue wins. Otherwise the most frequent compatible style needs more than one observation. Review counts are combined with post-review events and invalidated by a later retraction. [persona.py L51–82](../persona.py#L51-L82)

The system searches earlier prompts and eligible reviewed answers, excludes replies already in recent context and separates banter from other views. It may add one sufficiently similar earlier answer within the page allowance. The speaker prompt combines identity, mode and style. The task worker receives a separate task prompt. Persona events are recorded when the turn had no tool steps and no automatic memory focus. [persona.py L83–94](../persona.py#L83-L94) · [persona.py L117–132](../persona.py#L117-L132) · [agent.py L584–591](../agent.py#L584-L591) · [agent.py L618–626](../agent.py#L618-L626)

## Audit findings

- **Changing the checker can also change routing.** With a different checker or a failed D1 classification, the router compares embeddings of the goal and each workspace’s tool list.
- **A successful answer can hide a degraded decision path.** A tone exception logs `persona_error` and uses the introduction. An evidence failure logs `evidence_error` and returns no search. Check these events independently of response quality. [persona.py L127–132](../persona.py#L127-L132) · [memory.py L127–138](../memory.py#L127-L138)
- **The classifier sees intended evidence.** Final prompt fitting can still remove a session pair, recent dialogue or excerpts after the evidence decision. Compare the eventual `input` event with the decision state before diagnosing a recall miss. [memory.py L67–100](../memory.py#L67-L100) · [agent.py L599–618](../agent.py#L599-L618) · [context_window.py L76–101](../context_window.py#L76-L101)

**Acceptance check · pending.** Compare a conversational discussion, a request for advice about an app and an explicit request to use that app. Verify the visible action, actual tool sequence, decision records and whether a persona observation was saved.

[Return to the audit index](README.md)
