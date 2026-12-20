"""Exercise the native app's direct Gemini setup without using a real API key."""
import io
import json
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from island.services import ai_search as ai


class TestDirectGemini(unittest.TestCase):
    def test_fresh_install_never_uses_public_relay(self):
        with patch.dict(ai.os.environ, {}, clear=True), patch.object(ai, "build_opener") as wire:
            provider = ai.create_search_provider(allow_public_relay=False)
            self.assertFalse(provider.status().available)
            self.assertEqual(provider.status().code, "AI_KEY_REQUIRED")
            with self.assertRaisesRegex(ai.SearchError, "Add your Gemini API key"):
                provider.search("Hello", web_search=False)
            wire.assert_not_called()

    def test_key_is_only_in_google_header_and_normal_chat_does_not_use_web(self):
        key = "test-synthetic-key-for-unit-tests"
        with patch.dict(ai.os.environ, {}, clear=True), patch.object(ai, "build_opener") as wire:
            opener = wire.return_value
            opener.open.side_effect = [
                io.BytesIO(b'{"name":"models/gemini-3.5-flash-lite"}'),
                io.BytesIO(b'{"candidates":[{"content":{"parts":[{"thought":true,"text":"hidden"},{"text":"Hello"}]}}]}'),
            ]
            provider = ai.create_search_provider(gemini_key=key, allow_public_relay=False)
            self.assertTrue(provider.status().available)
            answer = provider.search("Hi", history=(ai.ConversationTurn("assistant", "Welcome"),), web_search=False)
            self.assertEqual(answer.answer, "Hello")
            status, request = (c.args[0] for c in opener.open.call_args_list)
            self.assertTrue(status.full_url.startswith("https://generativelanguage.googleapis.com/"))
            self.assertTrue(request.full_url.endswith(":generateContent"))
            self.assertNotIn(key, request.full_url)
            self.assertNotIn(key.encode(), request.data)
            self.assertEqual(dict((k.lower(), v) for k,v in request.header_items())["x-goog-api-key"], key)
            contents = json.loads(request.data)
            self.assertNotIn("tools", contents)
            self.assertEqual(contents["contents"][0]["role"], "model")

    def test_automatic_grounding_keeps_https_citations(self):
        provider = ai.DirectGeminiProvider("synthetic-key")
        fake = {"candidates": [{"content": {"parts": [{"text": "Fact"}]},
            "groundingMetadata": {"groundingChunks": [
                {"web": {"uri": "https://example.org/reference", "title": "Reference"}},
                {"web": {"uri": "file:///private", "title": "Not a web source"}},
            ]}}]}
        with patch.object(provider, "_request", return_value=fake) as request:
            result = provider.search("Source?")
        self.assertEqual(request.call_args.args[1]["tools"], [{"google_search": {}}])
        self.assertTrue(result.web_search)
        self.assertEqual([s.url for s in result.sources], ["https://example.org/reference"])

    def test_rejected_grounding_retries_once_on_same_model(self):
        with patch.object(ai, "build_opener") as wire:
            wire.return_value.open.side_effect = [
                HTTPError("https://example.org", 400, "", {}, io.BytesIO(b"google_search unsupported")),
                io.BytesIO(b'{"candidates":[{"content":{"parts":[{"text":"Answer"}]}}]}'),
            ]
            result = ai.DirectGeminiProvider("synthetic-key").search("Test")
            first, second = [call.args[0] for call in wire.return_value.open.call_args_list]
            self.assertEqual(first.full_url, second.full_url)
            self.assertIn("tools", json.loads(first.data))
            self.assertNotIn("tools", json.loads(second.data))
            self.assertFalse(result.web_search)

    def test_quota_errors_do_not_expose_server_body(self):
        with patch.object(ai, "build_opener") as wire:
            wire.return_value.open.side_effect = HTTPError(
                "https://generativelanguage.googleapis.com", 429, "private-debug", {}, None
            )
            provider = ai.DirectGeminiProvider("synthetic-key")
            with self.assertRaises(ai.SearchError) as cm:
                provider.search("Hi")
            self.assertEqual(cm.exception.code, "AI_QUOTA")
            self.assertNotIn("private-debug", str(cm.exception))

    def test_cancelled_request_never_starts(self):
        provider = ai.DirectGeminiProvider("synthetic-key")
        with patch.object(provider, "_request") as wire:
            with self.assertRaises(ai.SearchError) as cm:
                provider.search("Hi", is_cancelled=Mock(return_value=True))
        self.assertEqual(cm.exception.code, "CANCELLED")
        wire.assert_not_called()

