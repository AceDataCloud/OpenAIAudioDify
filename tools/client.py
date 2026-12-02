import base64
import binascii
import json
import re
from typing import Any

import requests

API = "https://api.acedata.cloud"
MODEL = "whisper-1"
MAX_AUDIO = 8 * 1024 * 1024
MAX_REPLY = 2 * 1024 * 1024
MIMES = {"wav": "audio/wav", "mp3": "audio/mpeg"}
TIMESTAMP = re.compile(r"([0-9]{2,4}):([0-5][0-9]):([0-5][0-9]),([0-9]{3})\Z")
LANGUAGE = re.compile(r"[a-z]{2}\Z")
STATUS_ERRORS = {
    400: "Ace rejected the audio or language parameter.",
    401: "The Ace application key is invalid.",
    403: "The Ace application key lacks permission or available balance.",
    413: "Ace rejected the audio size.",
    429: "Ace transcription rate limit reached. Try again later.",
}


def audio_bytes(raw: Any, format_name: Any) -> bytes:
    if not isinstance(format_name, str) or format_name not in MIMES:
        raise RuntimeError("Choose WAV or MP3.")
    encoded_limit = 4 * ((MAX_AUDIO + 2) // 3)
    if not isinstance(raw, str) or not 1 <= len(raw) <= encoded_limit:
        raise RuntimeError("Supply nonempty base64 audio bytes, up to 8 MiB decoded.")
    try:
        data = base64.b64decode(raw, validate=True)
    except (binascii.Error, ValueError):
        raise RuntimeError(
            "Supply raw base64 audio bytes without a URL or data URI prefix."
        ) from None
    if format_name == "wav":
        matches_format = data.startswith(b"RIFF") and data[8:12] == b"WAVE"
    else:
        matches_format = data.startswith(b"ID3") or (
            len(data) >= 2 and data[0] == 255 and data[1] & 224 == 224
        )
    if not matches_format or len(data) > MAX_AUDIO:
        raise RuntimeError(
            "Audio bytes must match the selected format and be at most 8 MiB."
        )
    return data


def milliseconds(value: str) -> int:
    timestamp = TIMESTAMP.fullmatch(value)
    if not timestamp:
        raise RuntimeError("Ace returned an invalid SRT time range.")
    hours, minutes, seconds, fraction = map(int, timestamp.groups())
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + fraction


def parse_srt(raw: bytes) -> dict:
    try:
        srt = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n").strip()
    except UnicodeError:
        raise RuntimeError("Ace returned invalid SRT text.") from None
    segments = []
    for cue in re.split(r"\n[ \t]*\n", srt) if srt else ():
        lines = cue.splitlines()
        if len(lines) < 3 or not re.fullmatch(r"[0-9]{1,6}", lines[0].strip()):
            raise RuntimeError("Ace returned an invalid SRT cue.")
        timing = re.split(r"[ \t]+-->[ \t]+", lines[1].strip())
        if len(timing) != 2:
            raise RuntimeError("Ace returned an invalid SRT time range.")
        start, end = map(milliseconds, timing)
        text = " ".join(line.strip() for line in lines[2:] if line.strip())
        if start > end or not text or (segments and start < segments[-1]["start_ms"]):
            raise RuntimeError("Ace returned an invalid SRT cue.")
        segments.append({"start_ms": start, "end_ms": end, "text": text})
    return {
        "transcript": " ".join(seg["text"] for seg in segments),
        "srt": srt,
        "segments": segments,
    }


class AudioTranscription:
    def __init__(self, token: Any):
        token = token.strip() if isinstance(token, str) else ""
        if not token or any(char.isspace() for char in token):
            raise RuntimeError("Enter an Ace application key without a Bearer prefix.")
        self.token = token

    def _request(
        self, method: str, path: str, accept: str, timeout: int, **kwargs: Any
    ) -> bytes:
        try:
            with requests.request(
                method,
                API + path,
                headers={"Authorization": f"Bearer {self.token}", "Accept": accept},
                timeout=(4, timeout),
                allow_redirects=False,
                stream=True,
                **kwargs,
            ) as response:
                if response.status_code != 200:
                    raise RuntimeError(
                        STATUS_ERRORS.get(
                            response.status_code, "Ace did not return a transcription."
                        )
                    )
                raw = bytearray()
                for chunk in response.iter_content(chunk_size=65536):
                    raw.extend(chunk)
                    if len(raw) > MAX_REPLY:
                        raise RuntimeError(
                            "Ace returned a response larger than the plugin can process."
                        )
        except requests.RequestException:
            raise RuntimeError("The connection to Ace transcription failed.") from None
        return bytes(raw)

    def validate(self) -> None:
        raw = self._request("GET", "/v1/models", "application/json", 12)
        try:
            result = json.loads(raw)
        except (ValueError, RecursionError):
            raise RuntimeError("Ace returned an invalid model catalog.") from None
        if isinstance(result, dict) and isinstance(result.get("data"), list):
            return
        raise RuntimeError("Ace returned an invalid model catalog.")

    def transcribe(self, raw: Any, format_name: Any, language: Any = "") -> dict:
        audio = audio_bytes(raw, format_name)
        language = language.strip().lower() if isinstance(language, str) else ""
        if language and not LANGUAGE.fullmatch(language):
            raise RuntimeError(
                "Use a two-letter ISO 639-1 language code or leave it empty."
            )

        form = {"model": MODEL, "response_format": "srt"}
        if language:
            form["language"] = language
        result = self._request(
            "POST",
            "/v1/audio/transcriptions",
            "text/plain",
            310,
            data=form,
            files={"file": (f"clip.{format_name}", audio, MIMES[format_name])},
        )
        return parse_srt(result)
