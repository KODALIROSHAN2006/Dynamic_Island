"""Test that the native OpenRouter provider is isolated from Gemini and paid routes."""
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from island.core.models import Settings
from island.services.ai_search import (
    OPENROUTER_PROVIDER_ID,
    DirectGeminiProvider,
    OpenRouterProvider,
    SearchError,
    create_search_provider,
    openrouter_free_catalog,
)


class TestOpenRouter(unittest.TestCase):
    def test_uses_or_key_free_route_and_official_host(self):
        router = create_search_provider(
            backend_url=OPENROUTER_PROVIDER_ID, gemini_key="never-send-gemini",
            openrouter_key="synthetic-router-key", allow_public_relay=False,
        )
        self.assertIsInstance(router, OpenRouterProvider)
        with patch("island.services.ai_search.build_opener") as network:
            network.return_value.open.side_effect = [
                io.BytesIO(b'{"data":{"label":"synthetic"}}'),
                io.BytesIO(b'{"model":"free/example","choices":[{"message":{"content":"Ready"}}]}'),
            ]
            status = router.status()
            self.assertTrue(status.available)
            self.assertFalse(status.web_search_supported)
            answer = router.search("Hi", model="paid-model", web_search=True)
            self.assertEqual(answer.answer, "Ready")
            self.assertFalse(answer.web_search)
            get, post = (call.args[0] for call in network.return_value.open.call_args_list)
            self.assertEqual(get.full_url, "https://openrouter.ai/api/v1/key")
            self.assertEqual(post.full_url, "https://openrouter.ai/api/v1/chat/completions")
            self.assertEqual(post.get_header("Authorization"), "Bearer synthetic-router-key")
            self.assertEqual(json.loads(post.data), {
                "model": "openrouter/free", "messages": [{"role": "user", "content": "Hi"}]
            })

    def test_no_key_does_not_fallback_to_gemini_and_gemini_still_available(self):
        router = create_search_provider(backend_url=OPENROUTER_PROVIDER_ID, gemini_key="another-key")
        with patch("island.services.ai_search.build_opener") as network:
            self.assertEqual(router.status().code, "AI_KEY_REQUIRED")
            with self.assertRaises(SearchError):
                router.search("Hi")
            network.assert_not_called()
        self.assertIsInstance(create_search_provider(gemini_key="another-key"), DirectGeminiProvider)


    def test_selected_openrouter_persists_between_launches(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            Settings(ai_backend_url=OPENROUTER_PROVIDER_ID).save(path)
            self.assertEqual(Settings.load(path).ai_backend_url, OPENROUTER_PROVIDER_ID)

    def test_explicit_free_model_and_response_label(self):
        router = OpenRouterProvider("test")
        with patch.object(router, "_request", return_value={
            "model": "publisher/served-model", "choices": [{"message": {"content":"Ready"}}]
        }) as call:
            result = router.search("Hi", model="publisher/selected:free")
        self.assertEqual(call.call_args.args[0]["model"], "publisher/selected:free")
        self.assertEqual(result.model, "publisher/served-model")

    def test_catalog_excludes_paid_and_non_text_models(self):
        def row(ident, price="0", output="text"):
            return {
                "id": ident, "name": ident,
                "pricing": {"prompt": price, "completion": "0"},
                "architecture": {"input_modalities": ["text"], "output_modalities": [output]},
            }
        rows = [row("publisher/valid:free"),row("publisher/paid:free","1"),
                row("publisher/standard"),row("publisher/image:free",output="image")]
        with patch("island.services.ai_search.build_opener") as network:
            network.return_value.open.return_value = io.BytesIO(json.dumps({"data":rows}).encode())
            self.assertEqual(openrouter_free_catalog(), [("publisher/valid:free", "publisher/valid:free")])
            self.assertFalse(network.return_value.open.call_args.args[0].has_header("Authorization"))

    def test_saved_free_model_survives_restart_but_paid_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            Settings(openrouter_model="publisher/model:free").save(path)
            self.assertEqual(Settings.load(path).openrouter_model, "publisher/model:free")
            Settings(openrouter_model="publisher/paid").save(path)
            self.assertEqual(Settings.load(path).openrouter_model, "openrouter/free")
