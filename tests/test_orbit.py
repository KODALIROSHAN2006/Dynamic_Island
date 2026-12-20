import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from island.services import ai_search, orbit


class OrbitTests(unittest.TestCase):
    def test_game(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "frames.csv"
            f.write_text("App,FrameTime\nGame,10\nGame,20\nGame,10\n")
            self.assertEqual(orbit.frame_rate(f), 100)

    def test_skin(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "orbit.json").write_text('{"skin":{"text":"#ffffff","second":"url()"},"shortcuts":{"1":"Quit","2":"Mixer","3":"Weather"}}')
            self.assertEqual(orbit.extensions(p), ({"text":"#ffffff"}, {3:"Weather"}))

    def test_motion(self):
        self.assertEqual(orbit.spring(0), 0)
        self.assertEqual(orbit.spring(1), 1)
        self.assertLess(max(orbit.spring(x / 100) for x in range(101)), 1.05)

    @patch.dict("os.environ", ORBIT_OLLAMA_MODEL="local")
    def test_local(self):
        provider = ai_search.create_search_provider()
        with patch.object(provider, "request", return_value={"message":{"content":"hello"}}) as call:
            self.assertEqual(provider.search("hi").answer, "hello")
            self.assertEqual(call.call_args.args[1]["model"], "local")
