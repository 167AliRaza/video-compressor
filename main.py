from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import StreamingResponse
import tempfile
import subprocess
import os
import io

app = FastAPI()

@app.post("/process_video")
async def process_video_endpoint(file: UploadFile = File(...), speed: float = 1.5):
    if not (0.25 <= speed <= 4.0):
        raise HTTPException(status_code=400, detail="Speed must be between 0.25x and 4x.")

    # Save uploaded file
    video_bytes = await file.read()
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp_input:
        tmp_input.write(video_bytes)
        input_path = tmp_input.name

    output_path = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4").name

    video_speed = 1 / speed
    audio_speed = speed

    cmd = [
        "ffmpeg", "-i", input_path,
        "-filter_complex", f"[0:v]setpts={video_speed}*PTS[v];[0:a]atempo={audio_speed}[a]",
        "-map", "[v]", "-map", "[a]",
        "-vcodec", "libx264", "-crf", "28", "-preset", "fast",
        "-movflags", "+faststart",
        "-y", output_path
    ]

    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    process.wait()

    if process.returncode != 0:
        os.remove(input_path)
        os.remove(output_path)
        raise HTTPException(status_code=500, detail="Video processing failed.")

    with open(output_path, "rb") as f:
        processed_data = f.read()

    os.remove(input_path)
    os.remove(output_path)

    return StreamingResponse(
        io.BytesIO(processed_data),
        media_type="video/mp4",
        headers={"Content-Disposition": "attachment; filename=processed_video.mp4"}
    )
