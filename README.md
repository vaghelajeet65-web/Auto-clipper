# Auto Clipper

A simple Streamlit app that creates **90–120 second vertical clips** from a video file or a URL to content you own or are authorized to use.

## What it does
- Accepts MP4/MOV/MKV uploads or a supported video URL
- Transcribes speech with Whisper
- Ranks speech-heavy windows and selects non-overlapping candidate moments
- Exports 9:16 MP4 clips and attempts to burn subtitles into the video
- Lets you download each clip

> First version: moment selection uses transcript density and keyword heuristics. It does not guarantee viral clips or fully understand story context. Review clips before publishing.

## Run locally
Python 3.10 or 3.11 recommended. FFmpeg must be available.

```bash
git clone https://github.com/vaghelajeet65-web/Auto-clipper.git
cd Auto-clipper
pip install -r requirements.txt
streamlit run app.py
```

## Deploy
1. Sign in at https://share.streamlit.io/
2. Create an app and select this repository.
3. Set main file path to `app.py`.
4. Deploy.

Whisper and video rendering need significant RAM/CPU. Free hosting may time out or run out of memory on long/high-resolution videos. Start with a shorter source.

## Responsible use
Only upload or download videos you own or have permission to edit. Respect copyright, platform terms, privacy, and creator rights. Do not use this app to bypass access controls or download private/restricted content.
