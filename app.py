import asyncio
import os
import subprocess
import tempfile
from flask import Flask, Response, request
import edge_tts

app = Flask(__name__)
VOICE = "tr-TR-EmelNeural"  # İstersen "tr-TR-AhmetNeural" yapabilirsin


async def text_to_mp3(text: str, mp3_path: str):
    communicate = edge_tts.Communicate(text, VOICE)
    await communicate.save(mp3_path)


@app.route("/")
def health():
    return "OK", 200


@app.route("/speak", methods=["POST"])
def speak():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    if not text:
        return {"error": "text is required"}, 400

    text = text[:350]

    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as mp3_file:
        mp3_path = mp3_file.name

    try:
        asyncio.run(text_to_mp3(text, mp3_path))

        # 16000 Hz, 16-bit signed little-endian, mono ham PCM
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            mp3_path,
            "-f",
            "s16le",
            "-acodec",
            "pcm_s16le",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-",
        ]
        proc = subprocess.run(cmd, capture_output=True, check=True)
        return Response(proc.stdout, mimetype="application/octet-stream")
    except Exception as e:
        return {"error": str(e)}, 500
    finally:
        if os.path.exists(mp3_path):
            os.remove(mp3_path)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
