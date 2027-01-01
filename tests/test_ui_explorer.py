"""The default browser: how it is served, what search may do, and its map and flow layout."""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import threading
from contextlib import redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase, skipUnless
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import urlopen

from oparel.retrieval.contracts import RetrievalFailure
from oparel.retrieval.settings import ModelChoice, RetrievalSettings, load_settings
from oparel.runtime import OparelRuntime
from oparel.sdk import Oparel
from oparel.ui import query_tools
from oparel.ui.backend import OparelUIBackend
from oparel.ui.contracts import UIConfig
from oparel.ui.server import _ASSETS, _Server
from tests.test_ui import _graph

EXPLORER = Path(__file__).parents[1] / "src/oparel/ui/static/explorer"


class ExplorerPageTests(TestCase):
    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temporary.name)
        Oparel(Path(temporary.name) / ".oparel").runtime.graph_store().save(_graph())
        self.server = _Server(
            ("127.0.0.1", 0), OparelUIBackend(UIConfig(graph="sales")), "page-token",
        )
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 3)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def _get(self, path: str):
        return urlopen(f"http://127.0.0.1:{self.server.server_port}{path}", timeout=5)

    def test_the_root_is_the_browser_with_its_session_token(self) -> None:
        with self._get("/") as response:
            page = response.read().decode()
            self.assertIn("/explorer/main.js", page)
            self.assertIn('content="page-token"', page)
            self.assertIn("default-src 'self'", response.headers["Content-Security-Policy"])

    def test_every_file_is_listed_and_served_with_its_type(self) -> None:
        shipped = {f"explorer/{item.name}" for item in EXPLORER.iterdir() if item.suffix != ".txt"}
        self.assertEqual(shipped, _ASSETS)
        types = {".js": "text/javascript", ".css": "text/css", ".woff2": "font/woff2",
                 ".html": "text/html"}
        for name in sorted(shipped):
            with self.subTest(name=name), self._get(f"/{name}") as response:
                self.assertTrue(
                    response.headers["Content-Type"].startswith(types[Path(name).suffix])
                )

    def test_paths_outside_the_list_are_not_served(self) -> None:
        for path in ("/classic", "/pulse", "/explorer/", "/explorer/INTER_LICENSE.txt",
                     "/explorer/../server.py", "/explorer/%2e%2e/index.html"):
            with self.subTest(path=path), self.assertRaises(HTTPError) as raised:
                self._get(path)
            self.assertEqual(raised.exception.code, 404)
            raised.exception.close()

    def test_a_tab_that_closes_early_leaves_no_traceback_in_the_terminal(self) -> None:
        for error, reported in ((BrokenPipeError(), False), (ConnectionResetError(), False),
                                (ValueError("a real defect"), True)):
            output = io.StringIO()
            with self.subTest(error=error), redirect_stderr(output):
                try:
                    raise error
                except Exception:
                    self.server.handle_error(None, ("127.0.0.1", 1))
                self.assertEqual("Traceback" in output.getvalue(), reported)

    def test_the_page_loads_nothing_from_elsewhere_and_carries_no_inline_code(self) -> None:
        page = (EXPLORER / "index.html").read_text()
        self.assertNotRegex(page, r"<style|\sstyle=|\son[a-z]+=|<script(?![^>]*src=)")
        for item in EXPLORER.iterdir():
            if item.suffix in {".js", ".css", ".html"}:
                text = item.read_text().replace("http://www.w3.org/2000/svg", "")
                self.assertNotRegex(text, r"https?://", item.name)

    def test_red_is_the_only_colour_of_the_palette(self) -> None:
        css = (EXPLORER / "explorer.css").read_text()
        for name, value in re.findall(r"--([\w-]+):\s*#([0-9a-fA-F]{6})\b", css):
            red, green, blue = (int(value[at:at + 2], 16) for at in (0, 2, 4))
            if max(red, green, blue) - min(red, green, blue) > 6:
                self.assertTrue(name.startswith("alert"), f"--{name}: #{value}")


class SmartSearchTests(TestCase):
    """Meaning is a fallback for words, and no provider is asked before a person agrees."""

    def _search(self, *, provider="local", reranker=None, mode="lexical", indexed=True,
                word_hits=(), failure=None, **payload):
        modes: list[str] = []
        self.rerankers = []

        def search(_graph, _query, *, mode, runtime, **_options):
            modes.append(mode)
            choice = load_settings(runtime).reranker
            self.rerankers.append(choice and choice.provider)
            if mode == "vector" and failure:
                raise failure
            hits = word_hits if mode != "vector" else ("by meaning",)
            return SimpleNamespace(hits=hits, to_dict=lambda: {"mode": mode, "hits": list(hits)})

        index = SimpleNamespace(
            path=lambda _name: SimpleNamespace(is_file=lambda: indexed))
        snapshot = {"scope": {"graphs": ["sales"]}, "revisions": {}, "scope_identity": "one"}
        scope = query_tools.UIQueryScope(graph="sales", search_mode=mode)
        settings = RetrievalSettings(
            embedding=ModelChoice() if provider == "local" else ModelChoice(provider, "small"),
            reranker=ModelChoice(reranker, "ranker") if reranker else None,
        )
        runtime = OparelRuntime(Path("unused"), retrieval_settings=settings)
        with (
            patch.object(query_tools, "search_graph_use_case", search),
            patch.object(query_tools, "query_scope_snapshot", lambda *_a, **_k: snapshot),
            patch.object(OparelRuntime, "retrieval_index", lambda _runtime: index),
        ):
            request = {"query": "Umsatz", "smart": True, **payload}
            return query_tools.search_metadata(scope, request, runtime=runtime), modes

    def test_meaning_is_tried_only_when_words_find_nothing(self) -> None:
        found, modes = self._search()
        self.assertEqual(modes, ["lexical", "vector"])
        self.assertEqual(found["fallback_from"], "lexical")
        self.assertEqual(found["results"]["hits"], ["by meaning"])
        found, modes = self._search(word_hits=("by name",))
        self.assertEqual(modes, ["lexical"])
        self.assertNotIn("fallback_from", found)

    def test_without_an_index_or_with_another_mode_there_is_no_fallback(self) -> None:
        for options in ({"indexed": False}, {"mode": "hybrid"}, {"smart": False}):
            with self.subTest(**options):
                found, modes = self._search(**options)
                self.assertEqual(len(modes), 1)
                self.assertFalse({"fallback_from", "withheld"} & set(found))

    def test_a_question_never_leaves_the_machine_on_its_own(self) -> None:
        for options, providers, descriptions in (
            ({"provider": "openai"}, ["openai"], False),
            ({"provider": "openai", "mode": "vector"}, ["openai"], False),
            ({"provider": "openai", "mode": "hybrid"}, ["openai"], False),
            ({"reranker": "cohere", "word_hits": ("by name",)}, ["cohere"], True),
            ({"reranker": "cohere", "mode": "vector"}, ["cohere"], True),
            ({"provider": "openai", "reranker": "cohere", "mode": "hybrid"},
             ["cohere", "openai"], True),
        ):
            with self.subTest(**options):
                found, modes = self._search(**options)
                self.assertEqual(
                    found["withheld"], {"providers": providers, "descriptions": descriptions})
                self.assertEqual(set(self.rerankers), {None})
                if "provider" in options:
                    self.assertEqual(modes, ["lexical"])

    def test_a_person_can_agree_to_ask_the_provider(self) -> None:
        found, modes = self._search(provider="openai", reranker="cohere", ask_provider=True)
        self.assertEqual((modes, self.rerankers), (["lexical", "vector"], ["cohere", "cohere"]))
        self.assertNotIn("withheld", found)
        found, modes = self._search(provider="openai", mode="hybrid", ask_provider=True)
        self.assertEqual(modes, ["hybrid"])

    def test_a_stale_index_leaves_the_empty_answer(self) -> None:
        found, _modes = self._search(failure=RetrievalFailure("stale", "The index is stale."))
        self.assertEqual(found["results"], {"mode": "lexical", "hits": []})
        self.assertNotIn("fallback_from", found)


@skipUnless(shutil.which("node"), "Node.js is only needed for the layout tests")
class ExplorerLayoutTests(TestCase):
    def test_map_flow_and_wording_follow_from_the_payload_alone(self) -> None:
        with TemporaryDirectory() as folder:
            for path in EXPLORER.glob("*.js"):
                shutil.copy(path, folder)
            shutil.copy(Path(__file__).with_name("ui_explorer_layout.js"), folder)
            Path(folder, "package.json").write_text(json.dumps({"type": "module"}))
            result = subprocess.run(
                [shutil.which("node"), "ui_explorer_layout.js"], cwd=folder, capture_output=True,
                text=True, timeout=60, check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
