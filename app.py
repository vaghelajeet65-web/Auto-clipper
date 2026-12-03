import os, re, subprocess, tempfile
from pathlib import Path
import streamlit as st
import yt_dlp
import whisper
from moviepy.editor import VideoFileClip, CompositeVideoClip, TextClip
from moviepy.video.fx.all import crop

st.set_page_config(page_title="Auto Clipper", page_icon="✂️", layout="centered")
st.title("✂️ Auto Clipper")
st.write("Turn a video you own or have permission to use into 90–120 second vertical clips.")

@st.cache_resource
def load_model():
    return whisper.load_model("base")

def run(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr[-2500:])
    return p.stdout

def get_video(upload, url, folder):
    target = Path(folder) / "source.mp4"
    if upload is not None:
        target.write_bytes(upload.getbuffer())
        return str(target)
    if url:
        opts = {"format": "mp4/bestvideo[ext=mp4]+bestaudio[ext=m4a]/best", "merge_output_format":"mp4",
                "outtmpl": str(Path(folder) / "download.%(ext)s"), "noplaylist":True}
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            return ydl.prepare_filename(info).rsplit(".",1)[0] + ".mp4"
    raise ValueError("Upload a video or enter a URL.")

def choose_segments(transcript, duration, count, clip_len):
    # Rank transcript windows by energetic language and speech density; avoid pretending this is a viral guarantee.
    segments = []
    words = re.compile(r"\b(amazing|secret|truth|never|always|mistake|shocking|important|because|लेकिन|क्यों|सच|गलती|जिंदगी|ध्यान|सोचिए|कमाल)\b", re.I)
    for start in range(0, max(1, int(duration - clip_len)), 15):
        end = min(duration, start + clip_len)
        text = " ".join(s["text"] for s in transcript if s["start"] < end and s["end"] > start)
        wc = len(text.split())
        score = wc / max(1, clip_len) + 0.18 * len(words.findall(text))
        if wc > 15:
            segments.append((score, start, end))
    segments.sort(reverse=True)
    chosen=[]
    for score, start, end in segments:
        if all(abs(start - old[0]) > clip_len * 0.7 for old in chosen):
            chosen.append((start,end))
        if len(chosen) >= count: break
    return sorted(chosen)

def make_srt(segments, start, end, out):
    def stamp(t):
        ms=int(t*1000); h=ms//3600000; ms%=3600000; m=ms//60000; ms%=60000; s=ms//1000; ms%=1000
        return f"{h:02}:{m:02}:{s:02},{ms:03}"
    lines=[]; idx=1
    for seg in segments:
        a=max(start,seg["start"]); b=min(end,seg["end"])
        if b<=a: continue
        lines += [str(idx), f"{stamp(a-start)} --> {stamp(b-start)}", seg["text"].strip(), ""]
        idx+=1
    Path(out).write_text("\n".join(lines), encoding="utf-8")

def render_clip(src, start, end, transcript, output):
    video=VideoFileClip(src).subclip(start,end)
    w,h=video.size
    # Fill 9:16 frame by center-cropping; original audio is retained.
    target_w=int(h*9/16)
    if w > target_w:
        video=crop(video, x_center=w/2, width=target_w, height=h)
    else:
        target_h=int(w*16/9)
        video=crop(video, y_center=h/2, width=w, height=target_h)
    video=video.resize(height=1920)
    video=video.resize(width=1080)
    srt=output.replace(".mp4",".srt")
    make_srt(transcript,start,end,srt)
    # Burn subtitles using ffmpeg for reliable Hindi/Unicode support where fonts are available.
    temp=output.replace(".mp4","_silent.mp4")
    video.write_videofile(temp, codec="libx264", audio_codec="aac", fps=30, preset="ultrafast", logger=None)
    escaped=srt.replace("\\","/").replace(":","\\:")
    try:
        run(["ffmpeg","-y","-i",temp,"-vf",f"subtitles='{escaped}':force_style='FontSize=18,Outline=2,Alignment=2,MarginV=100'","-c:a","copy",output])
    except Exception:
        os.replace(temp,output)
    finally:
        video.close()
        if os.path.exists(temp): os.remove(temp)

upload=st.file_uploader("Upload video (MP4/MOV)", type=["mp4","mov","mkv"])
url=st.text_input("Or paste a video URL (only content you own / are allowed to download)")
count=st.slider("Number of clips",1,5,3)
clip_len=st.slider("Clip duration (seconds)",90,120,100)
language=st.selectbox("Transcript language",["Auto detect","Hindi","English"])
if st.button("Create clips", type="primary", use_container_width=True):
    if upload is None and not url.strip():
        st.error("Please upload a video or paste a URL.")
    else:
        try:
            with tempfile.TemporaryDirectory() as work:
                with st.spinner("Getting video..."):
                    src=get_video(upload,url,work)
                video=VideoFileClip(src)
                duration=video.duration
                video.close()
                if duration < clip_len:
                    st.error(f"Video is only {duration:.0f}s long. Please provide a longer video.")
                    st.stop()
                with st.spinner("Transcribing audio and finding candidate moments..."):
                    model=load_model()
                    opts={} if language=="Auto detect" else {"language":"hi" if language=="Hindi" else "en"}
                    result=model.transcribe(src, **opts)
                    moments=choose_segments(result["segments"],duration,count,clip_len)
                if not moments:
                    st.error("Could not find enough speech. Try a clearer video or upload a longer clip.")
                    st.stop()
                st.success(f"Found {len(moments)} candidate clips.")
                for i,(start,end) in enumerate(moments,1):
                    out=str(Path(work)/f"clip_{i}.mp4")
                    with st.spinner(f"Rendering clip {i}/{len(moments)}..."):
                        render_clip(src,start,end,result["segments"],out)
                    st.write(f"Clip {i}: {start:.0f}s–{end:.0f}s")
                    st.video(out)
                    st.download_button(f"Download clip {i}",Path(out).read_bytes(),file_name=f"auto_clip_{i}.mp4",mime="video/mp4",key=f"dl{i}")
        except Exception as e:
            st.error(f"Could not create clips: {e}")
            st.info("Large videos may exceed free hosting memory/time limits. Try a shorter source video.")
