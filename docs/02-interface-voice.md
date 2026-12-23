# 02 · Speakers, reply channels and voice

[Switch speakers](guide.md#sharing-one-conversation) · [Set up Telegram](guide.md#optional-telegram-direct-messages) · [Inspect a delivery](14-services.md#telegram-direct-messages)

## How a reply finds its way back

A request has two independent attributes. **Speaker** tells the model who “I” refers to. **Channel** tells the application where the reply belongs. If Ben speaks while Maya is typing, the agent can discuss either person without changing the destination of a pending answer.

1. The input handler creates an immutable [`Route`](../channels.py#L12-L27) with the speaker, channel and speech setting. A Telegram route also carries the private chat ID and incoming message ID.
2. The [desktop queue](../app.py#L233-L281) carries the question and its route together. The worker handles one request at a time. The Telegram polling thread waits for the worker to finish each submitted message. The [terminal](../app.py#L25-L57) calls the same response path directly.
3. [`Agent.ask`](../agent.py#L540-L557) records the inbound event. The [adaptive prompt](06-persona-decisions.md#who-is-speaking) uses the speaker and reply mode. Workers can use the name when interpreting the task.
4. [`respond`](../app.py#L14-L23) passes the original route and the finished answer to [`Channels.deliver`](../channels.py#L93-L110). The application handles delivery. A name, account number or request for another destination inside the generated text cannot reroute this reply.

| Input | Speaker source | What the application does with the answer |
|---|---|---|
| Desktop keyboard | Current desktop speaker | Displays text and reads it aloud if **Speak** was on when submitted |
| Terminal text | Current terminal speaker | Prints text and adds speech with `--speak` |
| Microphone | Current voice speaker | Displays text and speaks the reply |
| `--audio FILE` | Introduction in the file or profile default | Prints text and adds speech with `--speak` |
| Telegram | Private sender ID mapped to a contact | Replies to the original message and displays the exchange locally |

The [local speaker selector](../identity.py#L34-L46) reads the start of a single-line request after wake-word handling. For a single given name, the selector accepts “Ben speaking.” or “Hey, this is Ben speaking.” Several shorter greetings require capitalization. [Local aliases](../channels.py#L30-L52) are case-insensitive. They apply after the introduction has been recognized.

Each process remembers its own last introduction per local channel. A missed introduction leaves the previous speaker in place, or the profile default if there is none. Restarting clears this selection. The shared [transcript](05-memory.md#durable-state) retains the recorded names. There is no voiceprint matching or separation of overlapping speech.

## Observed channel switches

The December 23 check used one fresh profile, interactive terminal chat and synthesized questions submitted through `--audio --speak`. The table follows the recorded events in order.

| Turn | Input | Recorded outcome |
|---|---|---|
| 1 | Maya typed a question about fullscreen playback in Firefox. | The speaker prompt identified Maya and the terminal. |
| 2 | The recording began “This is Ben.” | Whisper produced “This has been.” The reply went to voice with no speaker name. |
| 3 | “Hey, this is Ben speaking. Can you tell me what Maya was asking about earlier?” | The prompt identified Ben. The answer recalled Maya’s question. The speech event recorded 89,600 frames and no interruption. |
| 4 | Maya asked how Ben got in touch. | The terminal was still assigned to Maya. The answer identified voice as Ben’s channel. |
| 5 | Ben introduced himself at the keyboard and asked what he had asked aloud. | The prompt switched to Ben and text. The reply recalled his voice question. |

A further recording of “Maya speaking” became “May I speak?” The speaker remained unnamed. On that turn the model also claimed it could not check the volume and issued no tool call. Treat speech attribution, task execution and audio delivery as three separate checks.

This run exercised audio files and the playback process. Live microphone handoffs, overlapping speakers and Telegram delivery were outside the test.

## What becomes a spoken request

| Stage | Actual decision | Source |
|---|---|---|
| Capture | Use selected or default PipeWire input, 16 kHz, signed 16-bit mono. Skip recording while busy. A short read reports a disconnect. | [voice.py L50–80](../voice.py#L50-L80) |
| Speech start | Evaluate 30 ms frames with WebRTC mode 2. Five voiced frames among up to twelve start a candidate and retain the lead-in. | [voice.py L59–60](../voice.py#L59-L60) · [voice.py L69–92](../voice.py#L69-L92) |
| Speech end | Count consecutive quiet frames. The default 780 ms requires 26 frames. Stop capture before the second voice check. | [voice.py L56–57](../voice.py#L56-L57) · [voice.py L93–104](../voice.py#L93-L104) |
| Second check | Require a detected speech span at threshold 0.6 with 96 ms minimum. Whisper runs locally on CPU in int8, in English, without conditioning on the previous transcription. | [voice.py L20–24](../voice.py#L20-L24) · [voice.py L45–47](../voice.py#L45-L47) · [voice.py L101–109](../voice.py#L101-L109) |
| Addressing | At the start of a transcript accept the configured name alone or after Hey, OK, Okay, Hi or Hello. A name-only utterance gets “Yes?”. A follow-up can omit the name. | [voice.py L110–128](../voice.py#L110-L128) |
| Playback | Strip links and several Markdown characters. Stream Piper samples to `pw-play`, check cancellation between chunks and record submitted frames. | [Speech output](../voice.py#L27-L42) · [Speech receipt](../channels.py#L104-L110) |

The default follow-up interval is three seconds after the request is handled or the wake acknowledgement finishes. Expiry is checked **before speech starts**. A candidate already in progress may finish after that deadline. Push-to-talk uses a timed initial listen and returns after a submitted request. [voice.py L50–59](../voice.py#L50-L59) · [voice.py L81–90](../voice.py#L81-L90) · [voice.py L117–128](../voice.py#L117-L128)

## Diagnosing an unexpected reply

- **Wrong name.** Read the transcribed `user.text` and the `actor` on that event. A wake word addresses the agent. The introduction identifies the human. Background speech can satisfy the same detection conditions. [Wake and follow-up handling](../voice.py#L101-L128)
- **Wrong channel.** Compare the original `user` event with the `answer` that references it through `source`. For Telegram, compare the chat and message IDs with each [delivery event](14-services.md#telegram-direct-messages).
- **Text appeared but the room stayed quiet.** Check `aloud`, then the `speech` or `interrupted` event. A frame count measures audio submitted to the player. Check the output device and volume separately.
- **Still listening.** Continuous detected speech can postpone the silence boundary. **Stop** clears the microphone and requests cancellation. Actions already performed remain in effect. [Capture loop](../voice.py#L72-L104) · [Stop](../app.py#L309-L317)

[Return to the audit index](README.md)
