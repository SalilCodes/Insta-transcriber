from flask import Flask, render_template, request, jsonify
import yt_dlp
import subprocess
import whisper
import os
import uuid
import threading

app = Flask(__name__)

print("🧠 Loading Whisper model...")
model = whisper.load_model("base")
print("✅ Whisper loaded")

# Store job states
jobs = {}

@app.route("/")
def home():
    return render_template("index.html")


# --------------------------
# START JOB
# --------------------------
@app.route("/start", methods=["POST"])
def start():
    url = request.form["url"]
    job_id = str(uuid.uuid4())

    print(f"\n🚀 New job started: {job_id}")

    jobs[job_id] = {
        "status": "starting",
        "result": None
    }

    # Run in background
    thread = threading.Thread(target=process_job, args=(job_id, url))
    thread.start()

    return jsonify({"job_id": job_id})


# --------------------------
# PROCESS JOB (BACKGROUND)
# --------------------------
def process_job(job_id, url):
    try:
        jobs[job_id]["status"] = "downloading"
        print("⬇️ Downloading video...")
        video = download_video(url)

        jobs[job_id]["status"] = "extracting"
        print("🎧 Extracting audio...")
        audio = extract_audio(video)

        jobs[job_id]["status"] = "transcribing"
        print("🧠 Transcribing...")
        text = transcribe(audio)

        jobs[job_id]["status"] = "done"
        jobs[job_id]["result"] = text

        cleanup_files(video, audio)

        print("✅ Job completed")

    except Exception as e:
        jobs[job_id]["status"] = "error"
        jobs[job_id]["result"] = str(e)
        print(f"❌ Job failed: {e}")


# --------------------------
# STATUS CHECK
# --------------------------
@app.route("/status/<job_id>")
def status(job_id):
    return jsonify(jobs.get(job_id, {"status": "not_found"}))


# --------------------------
# DOWNLOAD VIDEO
# --------------------------
def download_video(url):
    filename = f"video_{uuid.uuid4().hex}.mp4"

    ydl_opts = {
        'format': 'mp4',
        'outtmpl': filename,
        'quiet': False
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

    if not os.path.exists(filename):
        raise Exception("Video file not found")

    return filename


# --------------------------
# EXTRACT AUDIO
# --------------------------
def extract_audio(video_path):
    audio_path = video_path.replace(".mp4", ".wav")

    subprocess.run([
        "ffmpeg",
        "-y",
        "-i", video_path,
        "-q:a", "0",
        "-map", "a",
        audio_path
    ], check=True)

    if not os.path.exists(audio_path):
        raise Exception("Audio file not created")

    return audio_path


# --------------------------
# TRANSCRIBE
# --------------------------
def transcribe(audio_path):
    result = model.transcribe(audio_path)
    return result["text"]


# --------------------------
# CLEANUP
# --------------------------
def cleanup_files(video, audio):
    try:
        if os.path.exists(video):
            os.remove(video)
        if os.path.exists(audio):
            os.remove(audio)
    except Exception as e:
        print(f"⚠️ Cleanup warning: {e}")


# --------------------------
# RUN APP
# --------------------------
if __name__ == "__main__":
    app.run(debug=True)