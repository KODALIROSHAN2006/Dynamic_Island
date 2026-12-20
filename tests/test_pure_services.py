"""Cross-platform unit tests for lyrics, weather, updater, headset matching, and coordinator."""

from __future__ import annotations

import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from island.adapters.win_system import match_headset
from island.core.models import MediaSnapshot, Place, Settings, SystemStatus
from island.services import activities, lyrics, obs, resources_monitor, updater, weather
from island.services.coordinator import IslandCoordinator


class TestLyricsService(unittest.TestCase):
    def test_lrc_parsing_and_offset(self) -> None:
        raw = "[offset:-500]\n[00:01.50]First &amp; Line\n[00:05.00][00:08.00]Chorus"
        parsed = lyrics.parse_lrc(raw)
        self.assertEqual(
            parsed,
            [(2.0, "First & Line"), (5.5, "Chorus"), (8.5, "Chorus")],
        )

    def test_cache_respects_freshness(self) -> None:
        catalog = lyrics.LyricsCatalog(hit_ttl=60.0, miss_ttl=10)
        self.addCleanup(catalog.close)
        with (
            patch.object(lyrics.time, "monotonic", return_value=100) as clock,
            patch.object(lyrics, "lookup_provider", side_effect=[[], [(4.0, "found")]]) as lookup,
        ):
            self.assertEqual(catalog.search("Song", "Artist", 180), [])
            clock.return_value = 105
            self.assertEqual(catalog.search("Song", "Artist", 180), [])
            clock.return_value = 112
            self.assertEqual(catalog.search("Song", "Artist", 180), [(4.0, "found")])
            self.assertEqual(catalog.search("Song", "Artist", 180), [(4.0, "found")])
            self.assertEqual(lookup.call_count, 2)

    def test_signature_and_duration_are_verified(self) -> None:
        record = {
            "trackName": "A",
            "artistName": "B",
            "duration": 184,
            "syncedLyrics": "[00:02]line",
        }
        with patch.object(lyrics, "_fetch_signature", return_value=record) as fetch:
            self.assertEqual(lyrics.lookup_provider("LRCLIB", "A", "B", 181), [])
            self.assertEqual(
                lyrics.lookup_provider("LRCLIB", "A", "B", 182), [(2.0, "line")]
            )
            fetch.assert_called_with(
                {"track_name": "A", "artist_name": "B", "duration": "182.00"}
            )
            self.assertEqual(lyrics.lookup_provider("LRCLIB", "A", "Other", 182), [])
            record["instrumental"] = True
            self.assertEqual(lyrics.lookup_provider("LRCLIB", "A", "B", 182), [])

    def test_no_network_for_disabled_or_retired_sources(self) -> None:
        catalog = lyrics.LyricsCatalog()
        self.addCleanup(catalog.close)
        with patch.object(lyrics, "_fetch_signature") as fetch:
            self.assertEqual(catalog.search("S", "A", 120, sources=("NetEase",)), [])
            self.assertEqual(catalog.search("S", "A", 120, sources=()), [])
            self.assertEqual(lyrics.lookup_provider("Deezer", "S", "A", 120), [])
            fetch.assert_not_called()

    def test_limited_response_pauses_calls_until_retry_after(self) -> None:
        from email.message import Message
        from urllib.error import HTTPError

        headers = Message()
        headers["Retry-After"] = "12"
        limited = HTTPError("https://lrclib.net/api/get", 429, "Limited", headers, None)
        with (
            patch.object(lyrics, "_pause_until", 0.0),
            patch.object(lyrics, "_next_request_at", 0.0),
            patch.object(lyrics.time, "monotonic", return_value=100) as clock,
            patch.object(lyrics.random, "uniform", return_value=0.1),
            patch.object(lyrics, "urlopen", side_effect=[limited, OSError()]) as open_url,
        ):
            self.assertIsNone(lyrics._fetch_signature({"artist_name": "B", "track_name": "A"}))
            request = open_url.call_args.args[0]
            self.assertTrue(request.full_url.startswith("https://lrclib.net/api/get?"))
            self.assertIn("KODALIROSHAN2006", request.get_header("User-agent"))
            clock.return_value = 112.5
            self.assertIsNone(lyrics._fetch_signature({}))
            self.assertEqual(open_url.call_count, 1)
            clock.return_value = 114
            self.assertIsNone(lyrics._fetch_signature({}))
            self.assertEqual(open_url.call_count, 2)


class TestWeatherAndHeadset(unittest.TestCase):
    def test_invalid_weather_cannot_reach_painter(self) -> None:
        place = weather.RANGAMPETA_MBU
        current = dict(temperature_2m=27, apparent_temperature=30, weather_code=1, wind_speed_10m=2)
        with patch.object(weather, "fetch_json", return_value={"current": current, "hourly": {"time": None}}):
            self.assertEqual(weather.fetch_forecast(place), {"current": current, "hourly": {}})
            current["temperature_2m"] = float("nan")
            with self.assertRaises(ValueError):
                weather.fetch_forecast(place)

    def test_stale_forecast_error_does_not_delay_new_location(self) -> None:
        coord = IslandCoordinator(Settings(), live=False)
        self.addCleanup(coord.close)
        with patch.object(coord, "submit_job") as submit:
            coord.refresh_forecast()
        coord.cfg.place = weather.RANGAMPETA_MBU
        submit.call_args.kwargs["fail"]()
        self.assertEqual(coord.next_due["weather"], 0)
        self.assertFalse(coord.forecast)

    def test_audio_capture_stops_on_pause_and_restarts(self) -> None:
        from threading import Event

        coord = IslandCoordinator(Settings(), live=False)
        self.addCleanup(coord.close)
        coord.live = True
        started = Event()

        def capture(stop, emit):
            started.set()
            stop.wait(5)

        with patch("island.adapters.win_audio.capture_loopback_spectrum", side_effect=capture) as worker:
            for stamp in (1.0, 3.0):
                started.clear()
                coord.apply_media(MediaSnapshot(title="Track", source="Player", playing=True, at=stamp))
                self.assertTrue(started.wait(2))
                coord.apply_media(MediaSnapshot(title="Track", source="Player", playing=False, at=stamp+1))
                coord.fft_thread.join(timeout=2)
                self.assertFalse(coord.fft_thread.is_alive())
            self.assertEqual(worker.call_count, 2)

    def test_public_campus_is_selectable_but_not_a_weather_default(self) -> None:
        with patch.object(weather, "city_index", return_value={}):
            for query in ("Rangampeta", "Rangampeta Tirupati", "Mohan Babu University"):
                self.assertEqual(weather.local_places(query), [weather.RANGAMPETA_MBU])
            self.assertEqual(weather.local_places("London"), [])
        namesake = Place("Rangampeta", "Andhra Pradesh, India", 16.80454, 81.02864, 10767105)
        self.assertEqual(
            weather.merge_places([weather.RANGAMPETA_MBU], [namesake]),
            [weather.RANGAMPETA_MBU, namesake],
        )

    def test_exonyms_folding_and_merge_order(self) -> None:
        self.assertEqual(weather.folded("München"), "munchen")
        self.assertEqual(weather.display_name({"id": 524901, "name": "Москва"}), "Moscow")
        self.assertEqual(
            weather.display_name({"name": "Москва", "asciiname": "Moskva"}),
            "Moskva",
        )
        local = [Place("Saint Petersburg", "Russia", 59.93, 30.33, 498817)]
        remote = [Place("Санкт-Петербург", "Russia", 59.93, 30.33, 498817)]
        merged = weather.merge_places(local, remote)
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0].name, "Saint Petersburg")

    def test_match_headset_filters_generic_and_prefers_battery(self) -> None:
        nodes = [
            ("Headphones", "BTH\\1", 50),
            ("WH-1000XM5", "SWD\\MMDEVAPI", None),
            ("WH-1000XM5", "BTH\\001", 80),
        ]
        self.assertEqual(
            match_headset("Headphones (WH-1000XM5)", nodes),
            ("WH-1000XM5", 80),
        )

    def test_stereo_label_matches_bluetooth_hands_free_without_battery(self) -> None:
        nodes = [
            ("My Buds Pro", r"BTH\PRO", 75),
            ("My Buds Hands-Free AG Audio", r"BTH\REGULAR", None),
            ("My Buds", r"USB\WIRED", None),
        ]
        self.assertEqual(
            match_headset("Headphones (My Buds Stereo)", nodes),
            ("My Buds Hands-Free AG Audio", None),
        )
        self.assertIsNone(match_headset("Headphones", nodes))


class TestUpdaterVerification(unittest.TestCase):
    def test_check_latest_and_digest_requirements(self) -> None:
        with (
            patch.object(updater, "__version__", "1.0"),
            patch.dict(os.environ, {"ISLAND_RELEASE_REPO": "owner/project"}),
            patch.object(updater, "fetch_json") as fetch,
        ):
            fetch.return_value = [{"tag_name": "v1.0"}]
            self.assertTrue(updater.check_latest()["current"])

            fetch.return_value = [{
                "tag_name": "v1.1",
                "assets": [{"name": updater.ASSET, "digest": "sha256:" + "a" * 64}],
            }]
            self.assertEqual(updater.check_latest()["tag_name"], "1.1")

            fetch.return_value = [{
                "tag_name": "v1.1",
                "assets": [{"name": updater.ASSET}],
            }]
            with self.assertRaises(ValueError):
                updater.check_latest()

    def test_official_feed_skips_legacy_preview_and_detects_first_update(self) -> None:
        asset = {"name": updater.ASSET, "digest": "sha256:" + "a" * 64}
        old = {"tag_name": "v2.1", "assets": [asset]}
        with (
            patch.dict(os.environ, {"ISLAND_RELEASE_REPO": updater.LEGACY_REPO}),
            patch.object(updater, "__version__", "1.0"),
            patch.object(updater, "fetch_json", return_value=[old]) as fetch,
        ):
            self.assertTrue(updater.check_latest()["current"])
            fetch.return_value = [
                old, {"tag_name": "v1.2", "draft": True, "assets": [asset]},
                {"tag_name": "v1.3", "prerelease": True, "assets": [asset]},
                {"tag_name": "v1.1", "assets": [asset]}, {"tag_name": "v1.0", "assets": [asset]},
            ]
            self.assertEqual(updater.check_latest()["tag_name"], "1.1")

    def test_install_update_validates_url_size_and_sha256(self) -> None:
        payload = b"binary-installer-content"
        digest = "sha256:" + hashlib.sha256(payload).hexdigest()

        class FakeReply:
            def __init__(self, data: bytes) -> None:
                self.data = data
                self.offset = 0

            def __enter__(self) -> FakeReply:
                return self

            def __exit__(self, *_: object) -> None:
                return None

            def read(self, n: int) -> bytes:
                chunk = self.data[self.offset : self.offset + n]
                self.offset += len(chunk)
                return chunk

        def valid_info() -> dict[str, object]:
            return {
                "tag_name": "2.2.0",
                "release_tag": "v2.2.0",
                "repo": "owner/project",
                "asset": {
                    "name": updater.ASSET,
                    "size": len(payload),
                    "digest": digest,
                    "browser_download_url": (
                        f"https://github.com/owner/project/releases/download/v2.2.0/{updater.ASSET}"
                    ),
                },
            }

        with (
            patch.object(updater.sys, "frozen", True, create=True),
            patch.object(updater.sys, "executable", f"/App/{updater.ASSET}"),
            patch.object(updater, "urlopen", return_value=FakeReply(payload)),
            patch("island.services.updater.subprocess.Popen") as popen,
        ):
            seen: list[int] = []
            updater.install_update(valid_info(), seen.append)
            self.assertEqual(seen[-1], 100)
            popen.assert_called_once()

        bad_info = valid_info()
        bad_info["asset"]["digest"] = "sha256:" + "0" * 64  # type: ignore[index]
        with (
            patch.object(updater.sys, "frozen", True, create=True),
            patch.object(updater.sys, "executable", f"/App/{updater.ASSET}"),
            patch.object(updater, "urlopen", return_value=FakeReply(payload)),
            self.assertRaises(ValueError),
        ):
            updater.install_update(bad_info, lambda _: None)


class TestCoordinatorLogic(unittest.TestCase):
    def test_lyrics_jobs_respect_existing_provider_choice_and_off_switch(self) -> None:
        for enabled, sources, should_request in (
            (False, ("LRCLIB",), False),
            (True, (), False),
            (True, ("LRCLIB",), True),
        ):
            with self.subTest(enabled=enabled, sources=sources):
                cfg = Settings(lyrics_enabled=enabled, lyric_sources=sources)
                coord = IslandCoordinator(cfg, live=False)
                self.addCleanup(coord.close)
                coord.live = True  # Skip the platform worker during setup.
                with patch.object(coord, "submit_job") as submit:
                    coord.apply_media(
                        MediaSnapshot(
                            title="Track", artist="Artist", length=120, at=1
                        )
                    )
                if should_request:
                    submit.assert_called_once()
                    _, query, complete = submit.call_args.args
                    with patch.object(coord.catalog, "search") as search:
                        query()
                        search.assert_called_once_with(
                            "Track", "Artist", 120, sources=("LRCLIB",)
                        )
                    complete([(1.0, "matched")])
                    self.assertEqual(coord.lines, [(1.0, "matched")])
                else:
                    submit.assert_not_called()

    def test_stale_city_search_and_status_alerts(self) -> None:
        coord = IslandCoordinator(Settings(), live=False)
        self.addCleanup(coord.close)
        callbacks: list[object] = []

        def fake_submit(key: str, work: object, done: object, **_: object) -> None:
            callbacks.append(done)

        city = Place("Moscow", "Russia", 55.75, 37.62, 524901)
        with patch.object(coord, "submit_job", side_effect=fake_submit):
            coord.search_city("M")
            coord.search_city("Mos")

        first_done, last_done = callbacks[0], callbacks[1]
        last_done([city])  # type: ignore[operator]
        first_done([])  # type: ignore[operator]
        self.assertEqual(coord.results, [city])

        coord.apply_status(SystemStatus(charge=(False, 21)))
        self.assertIsNone(coord.notice)
        coord.apply_status(SystemStatus(charge=(False, 20)))
        self.assertIsNotNone(coord.notice)

        coord.apply_media(
            MediaSnapshot(
                title="Track",
                artist="Artist",
                playing=True,
                length=120.0,
                position=10.0,
                at=1.0,
            )
        )
        self.assertEqual(coord.media.title, "Track")


class TestActivitiesAndObs(unittest.TestCase):
    def test_caption_parser_and_download_stall_detection(self) -> None:
        t1 = activities.parse_operation_caption("explorer.exe", "Copying 12 items (42% complete)")
        assert t1 is not None
        self.assertEqual(t1.name, "Files")
        self.assertEqual(t1.percent, 42)
        self.assertFalse(t1.is_download)

        t2 = activities.parse_operation_caption("7zG", "78% Extracting archive.7z")
        assert t2 is not None
        self.assertEqual(t2.name, "7-Zip")
        self.assertEqual(t2.percent, 78)

        self.assertIsNone(activities.parse_operation_caption("notepad.exe", "50% done"))

        with tempfile.TemporaryDirectory() as tmp:
            dl = Path(tmp) / "installer.exe.crdownload"
            dl.write_bytes(b"a" * 2048)
            mon = activities.ActivityMonitor(downloads_dir=Path(tmp))
            first = mon.scan_downloads(now=100.0)
            self.assertEqual(len(first), 1)
            self.assertFalse(first[0].waiting)
            self.assertEqual(first[0].value, "2 KB")

            # Unchanged for >5s -> waiting stall indicator
            stalled = mon.scan_downloads(now=106.5)
            self.assertEqual(len(stalled), 1)
            self.assertTrue(stalled[0].waiting)
            self.assertEqual(stalled[0].subtitle, "Waiting for data")

            # Grows -> resumes active state
            dl.write_bytes(b"a" * (2 * 1048576))
            resumed = mon.scan_downloads(now=108.0)
            self.assertFalse(resumed[0].waiting)
            self.assertEqual(resumed[0].value, "2.0 MB")

    def test_obs_auth_proof_and_formatting(self) -> None:
        proof = obs.prove_obs_auth("secret", "salt123", "challenge456")
        self.assertEqual(len(proof), 44)
        self.assertNotEqual(proof, obs.prove_obs_auth("wrong", "salt123", "challenge456"))
        self.assertEqual(obs.format_bytes(0), "")
        self.assertEqual(obs.format_bytes(5 * 1048576), "5 MB")
        self.assertEqual(obs.format_bytes(2 * (1 << 30)), "2.0 GB")


class TestResourceMonitor(unittest.TestCase):
    def test_gauge_thresholds_and_rolling_history(self) -> None:
        from island.core import theme as t

        self.assertEqual(resources_monitor.gauge_color(42.0, t.BLUE), t.BLUE)
        self.assertEqual(resources_monitor.gauge_color(75.0, t.BLUE), t.AMBER)
        self.assertEqual(resources_monitor.gauge_color(92.5, t.BLUE), t.DANGER)

        mon = resources_monitor.ResourceMonitor(max_points=4)
        for i in range(6):
            snap = mon.push_sample(
                cpu_percent=10.0 * i + 20.0,
                ram_percent=50.0 + i,
                ram_used_gb=16.0 + i * 0.2,
                ram_total_gb=32.0,
                cpu_cores=16,
            )
        self.assertEqual(snap.cpu_cores, 16)
        self.assertEqual(snap.history_cpu, (40.0, 50.0, 60.0, 70.0))
        self.assertEqual(snap.history_ram, (52.0, 53.0, 54.0, 55.0))


class TestAiSearchService(unittest.TestCase):
    def test_query_validation_and_unavailable_backend_resilience(self) -> None:
        from island.services import ai_search

        self.assertEqual(ai_search.validate_query("  What is light? "), "What is light?")
        with self.assertRaises(ai_search.SearchError) as ctx_empty:
            ai_search.validate_query("   ")
        self.assertEqual(ctx_empty.exception.code, "EMPTY_QUERY")

        with self.assertRaises(ai_search.SearchError) as ctx_long:
            ai_search.validate_query("x" * 1001)
        self.assertEqual(ctx_long.exception.code, "QUERY_TOO_LONG")

        self.assertFalse(hasattr(ai_search, "GeminiSearchProvider"))

        # Check closed-port resilience without depending on any user API key
        with patch.dict(
            os.environ,
            {k: v for k, v in os.environ.items() if k.lower() == "no_proxy"},
            clear=True,
        ):
            provider = ai_search.HostedBackendSearchProvider(
                backend_url="http://127.0.0.1:9", timeout=0.5
            )
            status = provider.status()
            self.assertFalse(status.available)
            self.assertEqual(status.code, "BACKEND_UNREACHABLE")

    def test_hosted_backend_json_fallback_cancellation_formatting_and_height(self) -> None:
        import json as json_mod
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        from island.services import ai_search

        seen_requests: list[tuple[str, dict[str, object]]] = []

        class FakeJsonBackendHandler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: object) -> None:
                return None

            def do_GET(self) -> None:
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(
                    json_mod.dumps(
                        {
                            "available": False,
                            "model": "gemini-3.5-flash-lite",
                            "reason": "Maintenance window",
                        }
                    ).encode("utf-8")
                )

            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length).decode("utf-8")
                parsed = json_mod.loads(raw) if raw else {}
                seen_requests.append((self.path, parsed))

                if parsed.get("query") == "trigger-503":
                    self.send_response(503)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(
                        json_mod.dumps(
                            {"code": "AI_UNAVAILABLE", "error": "Service temporarily busy"}
                        ).encode("utf-8")
                    )
                    return

                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(
                    json_mod.dumps(
                        {
                            "answer": "Step 1 installs dependencies.",
                            "model": "gemini-3.5-flash-lite",
                            "sources": [
                                {"url": "https://vitejs.dev/guide/", "title": "Vite Guide"}
                            ],
                        }
                    ).encode("utf-8")
                )

        srv = ThreadingHTTPServer(("127.0.0.1", 0), FakeJsonBackendHandler)
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()

        try:
            provider = ai_search.create_search_provider(
                backend_url=f"http://127.0.0.1:{port}"
            )
            status = provider.status()
            self.assertFalse(status.available)
            self.assertEqual(status.code, "AI_UNAVAILABLE")

            streamed: list[str] = []
            res = provider.search(
                "Summarize step 1",
                context="City: Tokyo",
                history=(
                    ai_search.ConversationTurn("user", "How to start Vite?"),
                    ai_search.ConversationTurn("assistant", "1. Run npm install\n2. Run npm run dev"),
                ),
                web_search=True,
                on_chunk=lambda delta, _full: streamed.append(delta),
            )
            self.assertEqual(streamed, ["Step 1 installs dependencies."])
            self.assertEqual(res.answer, "Step 1 installs dependencies.")
            self.assertEqual(res.model, "gemini-3.5-flash-lite")
            self.assertEqual(res.provider, "gemini")
            self.assertTrue(res.web_search)
            self.assertEqual(len(res.sources), 1)
            self.assertEqual(res.sources[0].url, "https://vitejs.dev/guide/")

            req_path, req_body = seen_requests[0]
            self.assertEqual(req_path, "/api/ai/chat")
            self.assertEqual(req_body["query"], "Summarize step 1")
            self.assertEqual(req_body["webSearch"], True)
            self.assertEqual(len(req_body["history"]), 2)  # type: ignore[arg-type]

            with self.assertRaises(ai_search.SearchError) as ctx_503:
                provider.search("trigger-503")
            self.assertEqual(ctx_503.exception.code, "AI_UNAVAILABLE")

            with self.assertRaises(ai_search.SearchError) as ctx_cancel:
                provider.search("Cancel immediately", is_cancelled=lambda: True)
            self.assertEqual(ctx_cancel.exception.code, "CANCELLED")
        finally:
            srv.shutdown()
            srv.server_close()

        blocks = ai_search.parse_answer_blocks(
            "## Steps\n- Install Node\n- Run dev\n\n1. Open terminal\n\n```python\nprint('ok')\n```"
        )
        self.assertEqual([b.kind for b in blocks], ["heading", "bullet_list", "ordered_list", "code_block"])


        empty = dict(messages=(), loading=False, error="", show_history=False, history_count=0)
        self.assertEqual(ai_search.compute_assistant_height(
            messages=(), loading=False, error="", show_history=False, history_count=0,
        ), ai_search.ASSISTANT_EMPTY_HEIGHT)
        for overrides in (
            {"loading": True}, {"error": "offline"}, {"show_history": True},
            {"history_count": 1}, {"smart_match_count": 4}, {"has_submitted_query": True},
        ):
            self.assertGreaterEqual(ai_search.compute_assistant_height(
                **(empty | overrides)  # type: ignore[arg-type]
            ), ai_search.ASSISTANT_MIN_HEIGHT)

        msg_long = ai_search.AssistantMessage("1", "assistant", "x" * 450, 1.0)
        self.assertEqual(
            ai_search.compute_assistant_height(
                messages=(msg_long,),
                loading=False,
                error="",
                show_history=False,
                history_count=0,
            ),
            ai_search.ASSISTANT_MAX_HEIGHT,
        )


class TestHardeningAndDefaults(unittest.TestCase):
    def test_activity_monitor_caches_downloads_folder_resolution(self) -> None:
        mon = activities.ActivityMonitor()
        with patch.object(activities, "ct", object()), patch("pathlib.Path.is_dir", return_value=True) as mock_isdir:
            mon._resolve_downloads_dir()
            mon._resolve_downloads_dir()
            mon._resolve_downloads_dir()
            self.assertEqual(mock_isdir.call_count, 1)

    def test_model_alignment_and_advanced_settings_labels(self) -> None:
        from island.core import models, strings, theme

        self.assertIn(models.DEFAULT_GEMINI_MODEL, models.SUPPORTED_GEMINI_MODELS)
        self.assertIn("gemini-3.5-flash-lite", models.SUPPORTED_GEMINI_MODELS)
        for key in ("autostart",):
            self.assertIn(key, strings.LABELS)
            self.assertIn(key, theme.BADGE_COLORS)


if __name__ == "__main__":
    unittest.main()
