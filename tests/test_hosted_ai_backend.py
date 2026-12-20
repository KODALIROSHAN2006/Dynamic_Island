"""Unit tests for the zero-configuration HostedBackendSearchProvider client."""

from __future__ import annotations

import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

from island.services import ai_search


class TestHostedAiBackendProvider(unittest.TestCase):
    def test_factory_returns_hosted_provider_with_production_default(self) -> None:
        with patch.dict(
            os.environ,
            {k: v for k, v in os.environ.items() if k.lower() in ("no_proxy", "systemroot", "windir")},
            clear=True,
        ):
            provider = ai_search.create_search_provider()
            self.assertIsInstance(provider, ai_search.HostedBackendSearchProvider)
            self.assertEqual(provider.backend_url, ai_search.DEFAULT_AI_BACKEND_URL)
            self.assertTrue(provider.backend_url.startswith("https://"))

        # Insecure plain HTTP on non-loopback hosts falls back to HTTPS production default.
        self.assertEqual(
            ai_search.resolve_backend_url("http://evil.example.com"),
            ai_search.DEFAULT_AI_BACKEND_URL,
        )
        self.assertEqual(
            ai_search.resolve_backend_url("http://127.0.0.1:3099/"),
            "http://127.0.0.1:3099",
        )

    def test_zero_key_status_streaming_and_rate_limit_errors(self) -> None:
        seen_headers: list[dict[str, str]] = []
        seen_bodies: list[dict[str, object]] = []

        class FakeBackendHandler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: object) -> None:
                return None

            def do_GET(self) -> None:
                if self.path == "/api/ai/status":
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(
                        json.dumps(
                            {
                                "available": True,
                                "provider": "gemini",
                                "model": "gemini-3.5-flash-lite",
                                "webSearchSupported": True,
                            }
                        ).encode("utf-8")
                    )
                    return
                self.send_response(404)
                self.end_headers()

            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length).decode("utf-8")
                parsed = json.loads(raw) if raw else {}
                seen_headers.append({k.lower(): v for k, v in self.headers.items()})
                seen_bodies.append(parsed)

                if parsed.get("query") == "trigger-429":
                    self.send_response(429)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(
                        json.dumps(
                            {
                                "code": "RATE_LIMITED",
                                "error": "Too many requests. Please wait 5s.",
                            }
                        ).encode("utf-8")
                    )
                    return

                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.end_headers()
                self.wfile.write(b": connected\n\n")
                self.wfile.write(
                    f"data: {json.dumps({'type': 'delta', 'delta': 'Hello ', 'text': 'Hello '})}\n\n".encode(
                        "utf-8"
                    )
                )
                self.wfile.write(
                    f"data: {json.dumps({'type': 'delta', 'delta': 'world!', 'text': 'Hello world!'})}\n\n".encode(
                        "utf-8"
                    )
                )
                done_payload = {
                    "type": "done",
                    "answer": "Hello world!",
                    "model": "gemini-3.5-flash-lite",
                    "webSearch": True,
                    "sources": [{"url": "https://ai.google.dev", "title": "Google AI"}],
                }
                self.wfile.write(
                    f"data: {json.dumps(done_payload)}\n\n".encode("utf-8")
                )

        srv = ThreadingHTTPServer(("127.0.0.1", 0), FakeBackendHandler)
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()

        try:
            with patch.dict(
                os.environ,
                {k: v for k, v in os.environ.items() if k.lower() in ("no_proxy", "systemroot", "windir")},
                clear=True,
            ):
                provider = ai_search.create_search_provider(
                    backend_url=f"http://127.0.0.1:{port}"
                )
                status = provider.status()
                self.assertTrue(status.available)
                self.assertEqual(status.model, "gemini-3.5-flash-lite")

                chunks: list[str] = []
                res = provider.search(
                    "Say hi",
                    context="City: Tokyo",
                    history=(ai_search.ConversationTurn("user", "Earlier"),),
                    web_search=True,
                    on_chunk=lambda delta, _full: chunks.append(delta),
                )
                self.assertEqual(chunks, ["Hello ", "world!"])
                self.assertEqual(res.answer, "Hello world!")
                self.assertEqual(res.model, "gemini-3.5-flash-lite")
                self.assertEqual(len(res.sources), 1)
                self.assertEqual(res.sources[0].url, "https://ai.google.dev")

                # Confirm zero API keys are ever transmitted by the desktop client.
                self.assertNotIn("x-goog-api-key", seen_headers[0])
                self.assertNotIn("authorization", seen_headers[0])
                self.assertEqual(seen_bodies[0]["query"], "Say hi")

                with self.assertRaises(ai_search.SearchError) as ctx_rl:
                    provider.search("trigger-429")
                self.assertEqual(ctx_rl.exception.code, "RATE_LIMITED")
                self.assertEqual(ctx_rl.exception.status, 429)
        finally:
            srv.shutdown()
            srv.server_close()

        # After shutdown, unreachable backend reports clean offline status & SearchError.
        offline_status = ai_search.HostedBackendSearchProvider(
            backend_url=f"http://127.0.0.1:{port}", timeout=1.0
        ).status()
        self.assertFalse(offline_status.available)
        self.assertEqual(offline_status.code, "BACKEND_UNREACHABLE")


if __name__ == "__main__":
    unittest.main()
