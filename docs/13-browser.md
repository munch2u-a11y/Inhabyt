# 13 · Browser routing and playback verification

## Selecting the browser

A browser preference applies to the shared profile. The speaker and channel on an incoming message determine where the reply goes. They do not select a separate browser profile for each person.

[`Browser.begin`](../browser.py#L19-L39) clears the request flags, checks for an explicit browser choice and looks up a verified prior result for a replay request. In the browser branch, [`focus`](../browser.py#L41-L59) uses that choice first. Otherwise it scans notes with “browser” or “youtube” in the filename, newest first. It uses the first note whose filename and text together mention YouTube and exactly one of Firefox or Chromium.

For a persistent change, check the [saved note](../agent.py#L406-L418) as well as the browser that opens. The worker can use the Firefox instruction for a YouTube request, a selected music-source skill or a YouTube replay. Spotify and Netflix are excluded from this automatic preference check. [Worker setup](../agent.py#L670-L678) · [Playback instructions](../agent.py#L695-L704)

| Requested operation | Chromium | Firefox path |
|---|---|---|
| Open a URL | Persistent visible Playwright context under the profile, foreground working tab and accessibility snapshot. | Open a new tab, or route a stable YouTube link through playback. Arbitrary page inspection is unavailable. [browser.py L61–98](../browser.py#L61-L98) |
| Search | Google through `browse`, or the first visible YouTube watch result in `play_music`. | YouTube lookup uses yt-dlp's first flat result. Other URLs can open without a readable snapshot. [browser.py L101–106](../browser.py#L101-L106) · [browser.py L126–141](../browser.py#L126-L141) · [firefox_player.py L9–15](../firefox_player.py#L9-L15) |
| Act on a web page | Exact accessible role and name. Nonempty text fills a field, with a textbox/searchbox fallback. Otherwise click and reread the working tab. | `interact` rejects this route. [browser.py L108–124](../browser.py#L108-L124) |
| Direct video | Navigate by HTTPS, recognize login path prefixes and inspect a visible video element. | Selected YouTube links use a dedicated Firefox window. Other direct video links take the Chromium branch. [browser.py L143–155](../browser.py#L143-L155) |

## What “verified” establishes

**Chromium.** The player waits for visible video, handles an offered skip button, checks for player errors and waits for readiness. It attempts to unmute and play, then requires over two seconds of playback advance with a connected, visible, unpaused, unmuted, non-ad video. Optional fullscreen checks both window and player state. Final checks inspect errors, content ID and normalized URL where available. [browser.py L157–227](../browser.py#L157-L227) · [browser.py L228–238](../browser.py#L228-L238)

**Firefox.** Before opening a new window, the controller can pause its previous matching player. It identifies a new X11 window ending in the YouTube title suffix, gets its PID and looks for a running PipeWire output stream matching both PID and media title. Playback keys target the checked window. Fullscreen is derived from X11 window properties. The configured wait defaults to 30 seconds. [firefox_player.py L18–57](../firefox_player.py#L18-L57) · [firefox_player.py L59–100](../firefox_player.py#L59-L100)

A browser worker can nominate a verified result from an active skill. [Overnight review](../maintenance.py#L49-L106) compares the normalized video URL and fullscreen state across separate turns using the same version of that skill. If all qualifying runs agree and at least two turns qualify, the reviewer can save one `play_video` step. The shortcut calls the current player when invoked. [URL normalization](../browser.py#L265-L273) · [Shortcut binding](../skills.py#L200-L220)

## Audit findings

- **Different evidence under one flag.** Firefox returns the requested URL alongside matched window and audio state. It has no equivalent check of current DOM video ID, ad state or time advance. A running stream can satisfy the test during different content. A silent video or title change can give a negative result. [firefox_player.py L44–75](../firefox_player.py#L44-L75) · [firefox_player.py L94–100](../firefox_player.py#L94-L100) · [browser.py L199–227](../browser.py#L199-L227)
- **Verification is a point observation.** Neither path monitors for later stalls after returning. A later Chromium status error causes dispatch to stop with the player message. A successful start and a subsequent refresh error are compatible outcomes. [browser.py L240–255](../browser.py#L240-L255) · [agent.py L493–499](../agent.py#L493-L499)
- **Request flags and player state differ.** `begin` resets `firefox_task` but retains `firefox_tab`. A later status request can still target the last player. A regular Chromium navigation resets the tab flag. Check both the chosen tool and the current player when investigating switches. [browser.py L11–30](../browser.py#L11-L30) · [browser.py L82–98](../browser.py#L82-L98) · [browser.py L240–245](../browser.py#L240-L245)
- **Replay has a narrower history than the skill catalog.** The SQL filter names `play_video`, `play_music` and `media`. A bound `run_*` shortcut executes steps directly and can leave only its aggregate result. The latest playback and the latest replay candidate can therefore differ. [browser.py L29–39](../browser.py#L29-L39) · [skills.py L200–220](../skills.py#L200-L220)

**Acceptance check · pending.** Establish a YouTube browser preference in ordinary chat, play a named video, ask for status later and replay through a learned shortcut. Compare the visible browser, actual title, audible output, fullscreen and selected receipt. Repeat with a one-time browser override and inspect the next ordinary request.

[Return to the audit index](README.md)
