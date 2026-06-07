# YouTube Transcript Downloader (Chrome Extension + yt-dlp) — Design

## Goal

A Chrome extension that activates on YouTube video pages. Clicking the toolbar
icon shows a popup with a "Download Transcript" button. Clicking the button
fetches the video's English transcript via the locally-installed `yt-dlp`,
cleans it into plain flowing English text (no timestamps, no caption
repetition), and saves it as a `.txt` file in the user's `~/Downloads` folder,
named after the video title.

## Architecture

Three pieces — Chrome extensions cannot run shell commands directly, so a
native helper is required:

1. **Chrome Extension (Manifest V3)** — UI, detects YouTube watch pages,
   relays requests to the native host.
2. **Native Messaging Host (Python script)** — receives requests over stdio,
   runs `yt-dlp`, cleans the transcript, writes the file to `~/Downloads`,
   reports status back.
3. **Install script** — one-time setup that registers the native host
   manifest with Chrome and makes the host script executable.

```
[Popup UI] <-> [Background service worker] <-> [Native host (Python)] -> yt-dlp -> ~/Downloads/<title>.txt
```

## Extension

### Manifest & activation

- Manifest V3, with:
  - `host_permissions`: `*://*.youtube.com/*`
  - `permissions`: `nativeMessaging`, `activeTab`
  - `action.default_popup`: popup HTML
  - A fixed public `key` field, so the extension's ID is deterministic across
    loads/reloads. This lets the install script hardcode `allowed_origins`
    in the native host manifest without needing to know a runtime-generated ID.

### Popup behavior

- On open, the popup checks whether the active tab is a YouTube watch page
  (URL matches `youtube.com/watch?v=...`).
  - If not: show "Open a YouTube video to use this extension."
  - If yes: extract the video URL and title (from `document.title`, with the
    trailing " - YouTube" suffix stripped), display the (truncated) title and
    a **Download Transcript** button.
- Clicking the button sends `{action: "fetchTranscript", url, title}` to the
  background service worker and shows status text: "Fetching transcript…"
- The popup updates its status based on the response:
  - Success: "Saved as `<filename>` to Downloads"
  - Error: the human-readable message from the host (see Error Handling)

### Background service worker

- Relays the popup's request to the native host via
  `chrome.runtime.connectNative("com.ytdlp_chrome.host")`.
- Forwards the host's JSON response back to the popup.
- One native messaging connection per request; connection closes after the
  response is received.

## Native Messaging Host (Python)

### Registration

- Standard native messaging host manifest JSON
  (`com.ytdlp_chrome.host.json`) with `allowed_origins` set to
  `chrome-extension://<fixed-id>/`, installed by `install.py` into the
  OS-specific Chrome native-messaging-hosts directory
  (`~/Library/Application Support/Google/Chrome/NativeMessagingHosts/` on
  macOS).
- Communicates using the standard native messaging stdio protocol: each
  message is a 4-byte little-endian length prefix followed by UTF-8 JSON.

### Request handling

On receiving `{action: "fetchTranscript", url, title}`:

1. **Fetch captions**: run
   `yt-dlp --skip-download --write-subs --write-auto-subs --sub-langs "en.*" --sub-format vtt -o <tmpdir>/%(id)s -- <url>`
   into a temp directory.
2. **Select file**: prefer a manually-created English subtitle file over an
   auto-generated one if both exist.
3. **Parse & clean** (see Cleaning Algorithm below).
4. **Write file**: sanitize the title into a filename, resolve a non-colliding
   path under `~/Downloads`, write the cleaned text as UTF-8.
5. **Respond**: `{status: "ok", filename: "<name>.txt"}` or
   `{status: "error", message: "<human-readable reason>"}`.

### Cleaning algorithm

YouTube's auto-generated VTT captions are emitted as overlapping rolling
windows — each new cue typically repeats the tail end of the previous cue's
text plus a few new words. The cleaner:

1. Strips VTT structural lines (cue numbers, `-->` timing lines, `WEBVTT`
   header, and inline tag markup like `<00:00:01.234><c>word</c>`).
2. Splits each cue's text into a word list.
3. Walks cues in order, maintaining a single running word list. For each new
   cue's word list, finds the longest suffix of the running list that matches
   a prefix of the new cue's word list (the overlapping region), and appends
   only the words *after* that overlap.
4. Joins the final running word list with single spaces into one continuous
   plain-text string — true "word by word" flowing text with no line breaks,
   timestamps, or repeated phrases.

### File naming

- Sanitize the video title:
  - Replace filesystem-illegal characters (`/ \ : * ? " < > |`) and control
    characters with `_`.
  - Collapse repeated whitespace to a single space; trim leading/trailing
    whitespace and dots.
  - Truncate to ~150 characters.
  - Append `.txt`.
- Resolve the path under `~/Downloads` (`os.path.expanduser("~/Downloads")`).
- If a file with that name already exists, append ` (1)`, ` (2)`, etc. until
  a free name is found (never overwrite).

### Error handling

The host always responds with `{status: "error", message: "..."}` on failure,
using human-readable messages the popup displays directly:

| Condition | Message |
|---|---|
| `yt-dlp` not found / not on `PATH` | "yt-dlp is not installed or not on PATH." |
| No English captions (manual or auto) available | "No English captions available for this video." |
| `yt-dlp` exits non-zero / produces no subtitle file | "Failed to fetch transcript: `<short stderr summary>`." |
| `~/Downloads` not writable | "Could not write file to Downloads folder: `<reason>`." |
| Any other unexpected exception | "Unexpected error — see host log." (full traceback logged to `~/.ytdlp_chrome_host.log`) |

## Install Script & Setup

- `install.py`:
  - Writes the native messaging host manifest JSON to the correct
    OS-specific directory, with `allowed_origins` set to the extension's
    fixed ID derived from the pinned `key`.
  - Makes the host script executable.
- `README.md` documents prerequisites (Chrome, Python 3, `yt-dlp` on `PATH`)
  and setup steps: load the unpacked extension in `chrome://extensions`
  (Developer mode), then run `python3 install.py`.

## Out of Scope

- Languages other than English.
- Selecting between auto-generated vs. manual captions in the UI (host always
  prefers manual when available).
- Choosing a custom output directory or file format (always `.txt` to
  `~/Downloads`).
- Bundling/packaging for the Chrome Web Store (this is a locally-loaded
  unpacked extension with a local native host).
