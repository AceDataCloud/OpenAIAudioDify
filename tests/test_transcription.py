import base64
import unittest
from unittest.mock import patch

import requests

from tools.client import API, MODEL, AudioTranscription, parse_srt

WAV = b"RIFF\x28\x00\x00\x00WAVEfixture"
MP3 = b"ID3fixture"
SRT = "\ufeff1\r\n00:00:00,000 --> 00:00:00,125\r\nHello\r\n\r\n2\r\n00:00:00,125 --> 00:00:00,250\r\nWorld\r\n"
SRT_BYTES = SRT.encode()
EXPECTED = [
    {"start_ms": 0, "end_ms": 125, "text": "Hello"},
    {"start_ms": 125, "end_ms": 250, "text": "World"},
]


class Reply:
    def __init__(self, value=SRT_BYTES, status=200):
        self.body = value
        self.status_code = status

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def iter_content(self, chunk_size):
        yield self.body


class TranscriptionTests(unittest.TestCase):
    def setUp(self):
        self.client = AudioTranscription("unit-test-key")
        self.wav = base64.b64encode(WAV).decode()
        self.mp3 = base64.b64encode(MP3).decode()

    @patch("tools.client.requests.request")
    def test_one_multipart_wav_request_returns_all_outputs(self, request):
        request.return_value = Reply()
        result = self.client.transcribe(self.wav, "wav")
        request.assert_called_once()
        self.assertEqual(
            request.call_args.args, ("POST", API + "/v1/audio/transcriptions")
        )
        self.assertEqual(
            request.call_args.kwargs["data"], {"model": MODEL, "response_format": "srt"}
        )
        self.assertEqual(
            request.call_args.kwargs["files"], {"file": ("clip.wav", WAV, "audio/wav")}
        )
        self.assertFalse(request.call_args.kwargs["allow_redirects"])
        self.assertEqual(result["segments"], EXPECTED)
        self.assertEqual(result["transcript"], "Hello World")
        self.assertNotIn("\r", result["srt"])

    @patch("tools.client.requests.request")
    def test_mp3_language_and_timeout(self, request):
        request.return_value = Reply()
        self.client.transcribe(self.mp3, "mp3", " EN ")
        self.assertEqual(request.call_args.kwargs["data"]["language"], "en")
        self.assertEqual(
            request.call_args.kwargs["files"], {"file": ("clip.mp3", MP3, "audio/mpeg")}
        )
        self.assertGreaterEqual(request.call_args.kwargs["timeout"][1], 300)

    @patch("tools.client.requests.request")
    def test_credentials_read_model_catalog_without_audio(self, request):
        request.return_value = Reply(b'{"data":[]}')
        self.assertIsNone(self.client.validate())
        self.assertEqual(request.call_args.args, ("GET", API + "/v1/models"))
        self.assertNotIn("files", request.call_args.kwargs)
        request.return_value = Reply(b"[]")
        with self.assertRaisesRegex(RuntimeError, "invalid model catalog"):
            self.client.validate()

    @patch("tools.client.requests.request")
    def test_invalid_input_never_sends_audio(self, request):
        for raw, kind, lang in [
            ("https://example.test/a.wav", "wav", ""),
            (self.mp3, "wav", ""),
            (self.wav, "unknown", ""),
            (self.wav, "wav", "en-US"),
        ]:
            with self.subTest(kind=kind, lang=lang), self.assertRaises(RuntimeError):
                self.client.transcribe(raw, kind, lang)
        with patch("tools.client.MAX_AUDIO", 4), self.assertRaises(RuntimeError):
            self.client.transcribe(self.wav, "wav")
        request.assert_not_called()

    def test_zero_speech_has_empty_outputs(self):
        self.assertEqual(
            parse_srt(b" \r\n"), {"transcript": "", "srt": "", "segments": []}
        )

    def test_rejects_malformed_or_reversed_timestamps(self):
        for invalid in (
            b'{"text":"not subtitle text"}',
            b"1\n00:00:01,000 --> 00:00:00,200\nBad",
            b"1\n00:00:61,000 --> 00:02:15,000\nBad",
            b"\xff",
        ):
            with (
                self.subTest(invalid=invalid),
                self.assertRaisesRegex(RuntimeError, "invalid SRT"),
            ):
                parse_srt(invalid)

    @patch("tools.client.requests.request")
    def test_api_errors_are_sanitized_without_retry(self, request):
        for code, summary in [
            (302, "did not return"),
            (403, "balance"),
            (413, "audio size"),
            (429, "rate limit"),
        ]:
            request.reset_mock()
            request.return_value = Reply(b"unit-test-key private audio", code)
            with self.assertRaisesRegex(RuntimeError, summary) as error:
                self.client.transcribe(self.wav, "wav")
            self.assertNotIn("unit-test-key", str(error.exception))
            request.assert_called_once()
        request.side_effect = requests.Timeout("unit-test-key")
        with self.assertRaisesRegex(RuntimeError, "connection") as error:
            self.client.transcribe(self.wav, "wav")
        self.assertNotIn("unit-test-key", str(error.exception))
