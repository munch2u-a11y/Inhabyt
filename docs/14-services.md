# 14 · Telegram, downloads, Gmail and external AI

Model inference and speech run locally by default. A Telegram exchange crosses the network as part of the conversation. Downloads, browser navigation, Gmail and optional external AI use their own clients when a task calls for them. Only the public downloader applies the URL checks described below.

## Telegram direct messages

[Configuration and contact example](guide.md#optional-telegram-direct-messages) · [Receiver](../channels.py#L30-L91) · [Delivery](../channels.py#L93-L103)

The desktop starts a background receiver when `INHABYT_TELEGRAM_TOKEN` is present. The terminal starts it with `--telegram`. Both read `contacts.json` from the active profile at launch. A contact’s numeric `telegram` value maps to a name. Duplicate IDs or aliases assigned to different people raise a configuration error.

**Incoming messages.** The receiver calls [getUpdates](https://core.telegram.org/bots/api#getupdates) with a 30-second long poll. It submits a request only for a private chat whose ID matches the sender, whose sender is listed and whose message has text. The name comes from the ID mapping. Text such as “This is Ben” inside Maya’s message cannot change the route. Telegram has access to the message and reply. The local journal stores their text and routing metadata alongside other conversations.

**Outgoing replies.** The application splits long replies at natural boundaries within 4,096 characters. Each [sendMessage](https://core.telegram.org/bots/api#sendmessage) call uses the original chat ID and references the original message in `reply_parameters`. For each successful part the application checks the returned chat ID and records a `delivery` event with the local turn, recipient, original IDs and Telegram’s `sent_id`. A receipt establishes API acceptance. Only the recipient can confirm they read it.

**Recovery.** The next update number lives in `telegram-<bot-id>.offset` in the profile. The receiver advances it after each update, including skipped updates and submissions for which the [response handler](../app.py#L14-L23) caught an error. A crash before the offset write can repeat work. A failed send can leave a saved answer with no delivery, or only some parts delivered. Check the original chat and any completed tool actions before retrying. The application does not redirect a failed message to another outlet.

**Verification status.** The terminal reported the missing bot and contact configuration in the local check. Live Telegram receipt and delivery remain unverified. To verify a configured receiver, send a private question from a listed account and compare the reply in that chat with its `delivery` event.

## Public HTTPS files

`download_file` forwards a URL and filename to `public_download`. It requires a visible, printable basename and a separate absolute XDG Downloads directory. Existing entries and symlinks are rejected. [desktop.py L75–78](../desktop.py#L75-L78) · [downloads.py L24–34](../downloads.py#L24-L34)

For each hop the client validates the HTTPS URL, port and absence of embedded credentials, resolves the host and rejects non-global or multicast addresses. The connection uses the selected addresses with the original TLS hostname. Redirect targets are rechecked and a visited set identifies cycles. [downloads.py L15–21](../downloads.py#L15-L21) · [downloads.py L36–65](../downloads.py#L36-L65)

A 200 response streams into a temporary file. The client compares the advertised length when present, flushes, synchronizes and hard-links the completed file under its final name. It rereads the destination for its size and SHA-256. This establishes the saved bytes' identity. There is no comparison to an independently supplied publisher digest. [downloads.py L66–79](../downloads.py#L66-L79)

## Gmail

The `--connect-gmail` branch runs an installed-app OAuth flow using `google_credentials.json` from the profile. It requests read-only and send scopes, writes `gmail.json` and sets mode 0600. API requests create an authorized session for the current account, mapping missing credentials and refresh failures to a sign-in request. [Gmail entry point](../app.py#L360-L365) · [services.py L11–36](../services.py#L11-L36)

| Tool | Data and externally visible effect | Evidence |
|---|---|---|
| `inbox_count` | Requests total messages and unread message and thread counts for INBOX. | [services.py L43–46](../services.py#L43-L46) |
| `search_mail` | Queries ten messages per page, then makes a metadata request per returned message. The caller can pass the next page token. | [services.py L48–55](../services.py#L48-L55) |
| `read_mail` | Fetches raw MIME, decodes it and selects plain text preferentially, then HTML. Returns sender, subject, date and body. No attachment extraction or read-status mutation in this path. | [services.py L57–63](../services.py#L57-L63) |
| `send_mail` | Constructs an email, encodes it and immediately calls the send endpoint. The returned Gmail response is evidence of API acceptance. Recipient delivery requires separate evidence. | [services.py L65–71](../services.py#L65-L71) |

## Optional service

`ask_service` needs `INHABYT_AI_URL` and `INHABYT_AI_MODEL`. It adds a bearer credential when `INHABYT_AI_KEY` is set, sends one caller-supplied user message and takes the first returned message content. There is no automatic history upload in this function. The calling model can still include contextual material in that question. [services.py L73–83](../services.py#L73-L83) · [Service settings](../hardware.py#L11-L16)

## Audit findings

- **Service content can persist locally.** Dispatcher records include arguments and full results before paging. Email, external prompts and file content can therefore appear in the journal. The model input log can contain further copies. [Dispatch](../agent.py#L469-L518) · [Model input](../agent.py#L347-L365)
- **Sending is consequential at invocation.** Recipient clarification is described in the tool text. The method itself submits immediately. If a response is lost, inspect the sent mailbox before retrying to avoid duplicate delivery. [services.py L65–71](../services.py#L65-L71) · [agent.py L469–492](../agent.py#L469-L492)
- **The external endpoint is configuration-controlled.** The method uses the supplied URL directly and assumes the first choice has text. A missing model, connection failure or mismatched response format can surface as a tool failure. The downloader's HTTPS validation is not called here. [services.py L73–83](../services.py#L73-L83) · [downloads.py L15–21](../downloads.py#L15-L21)
- **Network requests can stall.** The Telegram long-poll duration controls how long the server waits for updates. The HTTP client has no explicit connection or read deadline. Desktop polling runs in a separate thread, but a slow send can hold up the response worker. [Telegram client](../channels.py#L54-L81) · [Desktop worker](../app.py#L241-L270)

**Acceptance check · pending.** On an already connected profile, compare unread counts and a known message with the mailbox UI and confirm read status is preserved. For a requested public file, compare its saved hash with a publisher-provided value when available. No outbound messages or service calls were made for this review.

[Return to the audit index](README.md)
