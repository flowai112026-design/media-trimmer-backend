import subprocess
import tempfile
import uuid
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class TrimRequest(BaseModel):
    url: str
    start: str = "00:00:00"
    end: str = "00:00:15"

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/api/trim")
def trim_media(req: TrimRequest):
    job_id = str(uuid.uuid4())
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        raw_file = tmp_path / f"{job_id}_raw.mp4"
        out_file = tmp_path / f"{job_id}_trimmed.mp4"

        dl_cmd = ["yt-dlp", "-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/mp4", "-o", str(raw_file), req.url]
        dl_res = subprocess.run(dl_cmd, capture_output=True, text=True)
        if dl_res.returncode != 0:
            raise HTTPException(status_code=400, detail=dl_res.stderr[-500:])

        trim_cmd = [
            "ffmpeg", "-y",
            "-ss", req.start,
            "-to", req.end,
            "-i", str(raw_file),
            "-c", "copy",
            str(out_file),
        ]
        trim_res = subprocess.run(trim_cmd, capture_output=True, text=True)
        if trim_res.returncode != 0:
            raise HTTPException(status_code=500, detail=trim_res.stderr[-500:])

        return {"job_id": job_id, "status": "trimmed", "file_size_bytes": out_file.stat().st_size}
