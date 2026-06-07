# YouTube Transcript Downloader

A Chrome extension that downloads a clean, plain-text transcript of the
current YouTube video using your locally installed `yt-dlp`.

## Prerequisites

- Google Chrome
- Python 3
- [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) installed and available on your `PATH`
  (verify with `yt-dlp --version`)

## Setup

1. Open `chrome://extensions`, enable "Developer mode" (top right), click
   "Load unpacked", and select this project's directory.
   The extension should load with ID `inkelfkeafkjedjabkhilgndlmdaaimp`.
2. Register the native messaging host with Chrome:

   ```bash
   python3 install.py
   ```

   This writes a host manifest into Chrome's native-messaging-hosts directory
   and makes `native_host/host.py` executable. Re-run it any time you move
   the project directory.
3. Go back to `chrome://extensions` and click the reload icon on the
   extension's card, so Chrome picks up the newly registered native host.

## Usage

1. Open any YouTube video (a `youtube.com/watch?v=...` page).
2. Click the extension's toolbar icon.
3. Click "Download Transcript".
4. The cleaned transcript is saved as `<Video Title>.txt` in your `~/Downloads`
   folder. The popup shows the saved filename, or an error message if the
   video has no English captions or `yt-dlp` failed.

## Troubleshooting

- **"yt-dlp is not installed or not on PATH"** — install yt-dlp and confirm
  `yt-dlp --version` works in a terminal.
- **"No English captions available for this video"** — the video has neither
  manual nor auto-generated English captions.
- **"Unexpected error — see host log"** — check `~/.ytdlp_chrome_host.log`
  for a full traceback.
- **"Specified native messaging host not found"** — run `python3 install.py`
  (if you haven't yet) and reload the extension in `chrome://extensions`.
