from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from urllib.request import Request, urlopen

from metrics_fixture import pin_revenue, shop_runtime

from oparel.retrieval.search_application import search_workspace_use_case
from oparel.ui.backend import OparelUIBackend
from oparel.ui.contracts import UIConfig
from oparel.ui.server import _Server

_TOKEN = "fixture-token"


class MetricUIApiTests(TestCase):
    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        previous = Path.cwd()
        self.addCleanup(os.chdir, previous)
        os.chdir(temporary.name)
        self.runtime = shop_runtime(Path(temporary.name) / ".oparel")

    def _serve(self) -> None:
        config = UIConfig(workspace="shop")
        self.server = _Server(
            ("127.0.0.1", 0), OparelUIBackend(config, runtime=self.runtime), _TOKEN
        )
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()

        def stop() -> None:
            self.server.shutdown()
            self.server.server_close()
            thread.join(timeout=3)

        self.addCleanup(stop)

    def _request(self, route: str, payload: dict[str, object] | None = None) -> dict[str, object]:
        request = Request(
            f"http://127.0.0.1:{self.server.server_port}{route}",
            data=None if payload is None else json.dumps(payload).encode(),
            headers={"Content-Type": "application/json", "X-Oparel-Token": _TOKEN},
        )
        with urlopen(request, timeout=5) as response:
            return json.load(response)

    def test_search_over_http_carries_the_same_metric_anchors(self) -> None:
        self._serve()
        self.assertNotIn(
            "scoped_metrics", self._request("/api/search", {"query": "revenue"})["results"],
        )
        pin_revenue(self.runtime)
        found = self._request("/api/search", {"query": "revenue"})
        expected = search_workspace_use_case("shop", "revenue", runtime=self.runtime)
        self.assertEqual(found["results"]["scoped_metrics"], list(expected.scoped_metrics))
        self.assertGreaterEqual(len(expected.scoped_metrics), 2)
