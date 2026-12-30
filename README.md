# Read Aloud Downloader for Claude

Claude can read its replies aloud on claude.ai, but there's no download button. This Claude Code plugin adds a skill that saves that audio as an MP3.

**Hear a sample: [read-aloud-downloader.pages.dev](https://read-aloud-downloader.pages.dev)**

- **Same voice:** it saves the original audio, not a re-recording.
- **Silent:** playback is muted while it works.
- **Faster than listening:** in one test, 25 minutes of audio took about 5 minutes to download.
- **Checked:** it compares the length with the total Claude's server reports, and tells you if anything is missing.

## Install

In a terminal:

```bash
claude plugin marketplace add idontknowmajid/read-aloud-downloader-for-claude
claude plugin install read-aloud-downloader@read-aloud-downloader
```

## You need

- [Claude in Chrome](https://claude.com/chrome) connected to Claude Code, and Chrome signed in to claude.ai
- Python 3
- [ffmpeg](https://ffmpeg.org) for MP3 files. Without it you get an `.opus` file.

## Use

Paste a chat link and say what you want:

> Download the read aloud of the last message: https://claude.ai/chat/...

> Save the second reply in this chat as an MP3: https://claude.ai/code/session_...

Or run `/read-aloud-downloader:download-read-aloud` followed by the link. The file is saved to your Downloads folder.

## How it works

1. Claude opens the chat in your Chrome and adds a small temporary script to the page ([capture.js](skills/download-read-aloud/scripts/capture.js)).
2. It presses Read aloud. The script keeps a copy of the audio as it arrives and mutes the playback.
3. A Python script ([convert.py](skills/download-read-aloud/scripts/convert.py)) turns that copy into an MP3 on your computer.

The scripts send your audio nowhere and never read your password or cookies. Claude does see the chat page while it finds the right reply.

## Limits

- This is an unofficial project, not made or supported by Anthropic. It relies on how claude.ai works today and may break if the site changes.
- It works only on chats you can open in your own account.
- Your plan's limits and Anthropic's terms still apply.

## Test

```bash
python3 tests/test_convert.py
```

## License

[MIT](LICENSE)
