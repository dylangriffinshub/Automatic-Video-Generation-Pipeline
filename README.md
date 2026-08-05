
# Automatic Video Generation With MoviePy

This project creates short-form videos by fetching top posts from reddit, generating AI voiceovers with Eleven Labs, and adding subtitles using OpenAI Whisper—all edited together with MoviePy. It combines web scraping, browser automation, text-to-speech, speech-to-text, and video editing into a seamless pipeline.

<img src="./img/Video%20Automation%20Pipeline.gif" width="500" height="500"/>

## Features

- PRAW – Get tops posts and comments from reddit.
- Speech-to-text (STT) – Generate automatic subtitles for video using **OpenAI whisper model**.
- Browser Automation – Automatically get screenshots of reddit posts and comments using **Selenium**
- Text-to-speech (TTS) – Generate high quality AI voice using **Eleven labs**
- Video Generation: Combine screenshots, background videos, subtitles and audio using **moviepy**|

##  How It Works

1. **Content Collection**
   - Scrapes top Reddit posts and comments from `r/AskReddit`.
   - Captures screenshots of posts using a headless browser.

2. **Voiceover Generation**
   - Sends text to Eleven Labs for high-quality TTS audio.

3. **Subtitles with Whisper**
   - Transcribes audio using OpenAI's Whisper to get word-level timing for subtitles.

4. **Final Video Compilation**
   - Combines background gameplay, screenshots, audio, and subtitles into a full video using MoviePy.

### Installation
1. Clone the project:

```bash
git clone https://github.com/Kaif987/Automatic-Video-Generation-Pipeline.git
```

2. Create a virtual environment:

```bash
python3 -m venv venv
```

3. Install the required dependencies:

```bash
pip install -r requirements.txt
```

4. Run the python script:

```bash
 python main.py
```

## B-roll / travel-video mode (Gemini Vision + Claude)

The pipeline can also turn a folder of raw B-roll clips into a narration
script, using the same render path as the Reddit flow:

1. `vision_script.py` samples frames from each clip (one every 3 seconds),
   sends them to **Gemini Vision** in chronological order for a scene summary,
   then prompts **Claude API** to write a numbered travel narration.
2. The narration is saved to `OutputDirectory/broll_narration.txt`.
3. Feed that narration into the assembler (voiceover + Whisper captions +
   MoviePy) exactly like the Reddit script.

Run it with:

```bash
python main.py --broll /path/to/broll/folder
```

Environment variables: `GEMINI_API_KEY`, `ANTHROPIC_API_KEY` (and the
existing `XI_API_KEY` for voiceover, `YOUTUBE_TOKEN` / `IG_USER_ID` +
`IG_TOKEN` for `autopost.py`).

## Auto-posting

`autopost.py` uploads a finished video to YouTube (Data API v3) and Instagram
( Graph API reels). Both functions are optional and raise if credentials are
missing, so the build step stays decoupled from publishing.

```bash
python autopost.py finished_video.mp4
```
