"""Google Gemini API provider for vox-ank (google-genai >= 3.5.0).

Supports:
  - Image generation/editing: gemini-nano-banana-2.1, gemini-3-pro-image
  - Video generation/editing: gemini-omni-1.2-flash
  - Speech (TTS): gemini-3.8-flash-tts, gemini-3.8-flash-lite-tts
  - Music: lyria-3.5
  - Transcription/alignment: gemini-3.5-transcribe
  - Calibrated QC decisions: gemini-decision-1 (v1beta)
"""
import base64
import json
import os
from pathlib import Path


def load_gemini_key():
    if os.environ.get("GEMINI_API_KEY"):
        return os.environ["GEMINI_API_KEY"]
    for cand in (Path.cwd() / ".env", Path("/Users/gauravmongia/Desktop/Instagram skill/.env")):
        if cand.exists():
            for line in cand.read_text().splitlines():
                if line.startswith("GEMINI_API_KEY="):
                    val = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if val:
                        os.environ["GEMINI_API_KEY"] = val
                        return val
    raise SystemExit("GEMINI_API_KEY not set in environment or .env")


def _client(api_version=None, timeout_s=600):
    from google import genai
    from google.genai import types
    load_gemini_key()
    opts = {"timeout": timeout_s * 1000}
    if api_version:
        opts["api_version"] = api_version
    return genai.Client(http_options=types.HttpOptions(**opts))


def _upload(client, path):
    f = client.files.upload(file=str(path))
    while getattr(f, "state", None) and getattr(f.state, "name", "") == "PROCESSING":
        import time
        time.sleep(2)
        f = client.files.get(name=f.name)
    return f.uri, f.mime_type


def generate_image(prompt, out_path, model="gemini-nano-banana-2.1", aspect_ratio="16:9", ref_images=None):
    client = _client(timeout_s=300)
    parts = []
    for rp in (ref_images or []):
        uri, mime = _upload(client, rp)
        parts.append({"type": "image", "uri": uri, "mime_type": mime})
    parts.append({"type": "text", "text": prompt})
    res = client.interactions.create(
        model=model,
        input=parts if len(parts) > 1 else prompt,
        response_format={"type": "image", "aspect_ratio": aspect_ratio},
    )
    img = res.output_image
    if not img or not img.data:
        raise RuntimeError(f"No image returned by {model}")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_bytes(base64.b64decode(img.data))
    return Path(out_path)


def generate_video(prompt, out_path, model="gemini-omni-1.2-flash", aspect_ratio="16:9",
                   duration=5, resolution="1080p", first_frame=None, last_frame=None,
                   ref_images=None, video_path=None):
    client = _client(timeout_s=900)
    parts = []
    if first_frame:
        u, m = _upload(client, first_frame)
        parts.append({"type": "image", "uri": u, "mime_type": m})
    if last_frame:
        u, m = _upload(client, last_frame)
        parts.append({"type": "image", "uri": u, "mime_type": m})
    for rp in (ref_images or []):
        u, m = _upload(client, rp)
        parts.append({"type": "image", "uri": u, "mime_type": m})
    if video_path:
        u, m = _upload(client, video_path)
        parts.append({"type": "video", "uri": u, "mime_type": m})
    parts.append({"type": "text", "text": prompt})

    fmt = {"type": "video", "aspect_ratio": aspect_ratio, "resolution": resolution,
           "duration": f"{int(duration)}s", "delivery": "uri"}
    res = client.interactions.create(model=model, input=parts, response_format=fmt)
    ov = res.output_video
    if not ov or not ov.uri:
        raise RuntimeError(f"No video returned by {model}")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_bytes(client.files.download(file=ov.uri))
    return Path(out_path)


def generate_tts(text, out_path, model="gemini-3.8-flash-tts", voice="Charon", style=None):
    client = _client(api_version="v1beta", timeout_s=180)
    content = {"type": "text", "text": text, "annotations": [{"type": "speech_metadata", "speaker": voice}]}
    if style:
        content["annotations"][0]["style"] = style
    res = client.interactions.create(
        model=model,
        input=[content],
        response_format={"type": "audio"},
    )
    aud = res.output_audio
    if not aud or not aud.data:
        raise RuntimeError(f"No audio returned by {model}")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_bytes(base64.b64decode(aud.data))
    return Path(out_path)


def generate_music(prompt, out_path, model="lyria-3.5"):
    client = _client(api_version="v1beta", timeout_s=300)
    res = client.interactions.create(
        model=model,
        input=prompt,
        response_format={"type": "audio"},
    )
    aud = res.output_audio
    if not aud or not aud.data:
        raise RuntimeError(f"No music returned by {model}")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_bytes(base64.b64decode(aud.data))
    return Path(out_path)


def transcribe_words(audio_path, model="gemini-3.5-transcribe"):
    client = _client(timeout_s=300)
    u, m = _upload(client, audio_path)
    res = client.interactions.create(
        model=model,
        input=[{"type": "audio", "uri": u, "mime_type": m},
               {"type": "text", "text": "Transcribe verbatim with word-level timestamps as JSON."}],
    )
    return res.output_text


def qc_decide(image_path, questions):
    client = _client(api_version="v1beta", timeout_s=120)
    u, m = _upload(client, image_path)
    return client.decisions.create(
        model="gemini-decision-1",
        input=[{"type": "image", "uri": u, "mime_type": m}],
        questions=questions,
    )
