# 05 · Journal, automatic retrieval and explicit recall

## Durable state

The profile has one `journal.db`. The `history` table stores original questions and answers, `events` stores observations and decisions, and `vectors` caches embeddings by literal text. [Connection setup](../agent.py#L106-L149) creates four temporary views.

| View | What it contains |
|---|---|
| `conversation` | The personal and hands-free history in one timeline |
| `memory` | The same questions with retracted answers replaced by null |
| `transcript` | The visible conversation joined to user and answer events for speaker, agent name, channel, local date and session |
| `exchanges` | The model-facing history with attribution and a labeled `utterance` for retrieval |

A session starts with the first user event in each Agent instance. Several people can use one session, and separate processes can read the same profile. The [desktop](../app.py#L248-L257) shows the original messages. Recent context and ordinary recall use labels such as `[Maya · terminal]`. Historical rows without route metadata keep their original text.

The inbound event names the human as `actor` and the agent as `recipient`. The outbound event reverses those roles. Its `source` points to the inbound event ID and its `turn` points to the history row. [Request recording](../agent.py#L540-L557) · [Answer recording](../agent.py#L618-L626)

## Four routes back into context

| Route | Sources and selection | Destination |
|---|---|---|
| Recent dialogue | Newest complete non-retracted pairs within the [recent allowance](04-context.md#defaults-and-units) | Labeled user messages and assistant replies in chronological order. [History scan](../agent.py#L564-L584) |
| Earlier in this session | Older complete pairs in this Agent's session, selected by either side | At most one pair, independently removable. [agent.py L215–254](../agent.py#L215-L254) · [context_window.py L33–42](../context_window.py#L33-L42) |
| Automatic general recall | Older user requests, Markdown notes and generated guide sections | Ranked labeled excerpts attached to the system message. [agent.py L256–287](../agent.py#L256-L287) · [agent.py L311–345](../agent.py#L311-L345) |
| Explicit or triggered recall | Both speakers across sessions, notes, skill descriptions, document overviews and targeted searches | A scoped worker's answer, or literal search and raw receipt lookup via applicable tool variants. [agent.py L520–538](../agent.py#L520-L538) · [memory.py L217–255](../memory.py#L217-L255) · [memory.py L309–349](../memory.py#L309-L349) |

### Session selection and de-duplication

The scan starts with the first pair outside the recent pool. It subtracts the cost of both messages, including the session label, before testing the individual pair allowance. An oversized pair consumes scan budget even if ineligible. The first pair crossing the total scan limit ends the scan. Either nonpositive setting disables this route. [agent.py L215–235](../agent.py#L215-L235)

Each side competes independently. For a side to qualify it needs an exact clue or semantic score above 0.48. Exact clues include capitalized names matched by the expression, numbers and quoted phrases. Final score adds semantic similarity, up to 0.2 of normalized BM25, a recency term of `0.04 / (age + 1)` and 0.3 for an exact clue. The winner contributes both speakers. [agent.py L236–254](../agent.py#L236-L254)

An ordinary excerpt is marked covered if its text is a substring of either winning side. Persona checks the turn ID separately. The evidence checker and final fitting omit covered entries. Dropping the pair during fitting restores the original eligible entries. This catches literal overlap, while paraphrases, independently generated summaries and later memory-worker answers can still repeat content. [agent.py L333–342](../agent.py#L333-L342) · [agent.py L584–606](../agent.py#L584-L606) · [memory.py L67–70](../memory.py#L67-L70) · [context_window.py L53–55](../context_window.py#L53-L55) · [context_window.py L86–89](../context_window.py#L86-L89)

### General retrieval

Tool descriptions compete by group. The same query embedding scores notes and older questions. Preference files split by line, other notes split by page fragments. Speaker-only lexical search uses BM25 candidates from the whole query and individual clues, then computes normalized log-frequency and inverse-document-frequency scores. Style notes get priority and notes receive a random gamma bonus. Complete entries use the [configured retrieval allowance](04-context.md#calibration). [agent.py L256–306](../agent.py#L256-L306) · [agent.py L311–345](../agent.py#L311-L345) · [memory.py L146–185](../memory.py#L146-L185)

The `remember` tool saves a note under its topic. It appends distinct lines for `preferences` and `style-preferences` and replaces the text of other topics on correction. It reads the file back before reporting verification. A conversational acknowledgment alone does not establish a write. Notes and skills belong to the shared profile, so a speaker label does not isolate a browser default or create a private notebook. [Note storage](../agent.py#L406-L418) · [Browser defaults](13-browser.md#selecting-the-browser)

### Deeper search

A speaker request or evidence check can start [a deeper search](../memory.py#L217-L284). Each passage retains the session, turn, channel when available and direction, for example `Ben → Assistant` or `Assistant → Ben`. The lexical index includes the human’s name on both sides. A search for Ben can therefore find a follow-up that used only “I”. Embeddings use the passage text. Notes, skill descriptions and document overviews remain separate sources.

The worker combines normalized BM25 scores with embedding similarity. It can narrow a search by session or turn. Results fit within twice the reader budget and stop at the first passage that would exceed the remaining space. A second search can contribute more evidence within that same allowance. [Follow-up search](../memory.py#L313-L349)

Topic grouping subtracts the result-set mean vector, requires positive residual similarity with all members of a group and sorts each group by source turn and passage order. Ranking still determines what can be removed. Date labels depend on question wording and transcript headers. The worker can follow clues and ask a document specialist. Original reader selection is restored afterward. [memory.py L188–215](../memory.py#L188-L215) · [memory.py L286–349](../memory.py#L286-L349) · [context_window.py L56–59](../context_window.py#L56-L59)

## Audit findings

- **Cache compatibility.** The vector key contains only the text. A changed embedding deployment can leave stale or dimensionally incompatible vectors under identical keys. A dimension mismatch can affect ranking before a reply is generated. [agent.py L201–213](../agent.py#L201-L213) · [agent.py L282–288](../agent.py#L282-L288)
- **Growth cost.** The automatic path iterates older questions. The deeper path reconstructs its passage list and lexical index from the profile each time. Caching vectors reduces inference work while leaving scans and ranking dependent on corpus size. [agent.py L564–588](../agent.py#L564-L588) · [memory.py L217–284](../memory.py#L217-L284)
- **Provenance matters.** A prior assistant answer remains a statement by the assistant. The worker preserves speaker labels, but retracting a turn does not automatically remove copies in independent notes or raw events. [agent.py L118–146](../agent.py#L118-L146) · [memory.py L218–246](../memory.py#L218-L246)

**Acceptance check · pending.** Discuss two options, have the assistant introduce a name, then return to it after enough ordinary dialogue to move the pair outside recent history. Inspect the actual speaker input for one complete pair and overlapping excerpts. Reopen the window and confirm the earlier exchange is still searchable across sessions.

[Return to the audit index](README.md)
