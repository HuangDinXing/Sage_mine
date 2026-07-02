"""MinerU2.5 VLM route (research-grade quality ceiling; needs GPU >= 8GB).

Defaults to ``hybrid-engine`` (text-layer extraction fused with the MinerU2.5
VLM, OmniDocBench v1.6 ~95.3 at medium effort). On machines without a big
enough GPU, point ``server_url`` at a remote OpenAI-compatible server and use
``hybrid-http-client`` / ``vlm-http-client`` instead (env-configurable via
``MINERU_VLM_*``, see ``utils.config.Config``).

Two quality presets, exposed as separate conversion modes: ``mineru-vlm``
(effort=medium) and ``mineru-vlm-high`` (effort=high, adds image/chart
analysis; MinerU2.5-Pro level, 35%+ slower).
"""

from __future__ import annotations

from typing import Any

from utils.markdown_parser.backends.mineru_common import MineruMarkdownParser


class MineruVlmMarkdownParser(MineruMarkdownParser):
    mode = "mineru-vlm"

    def __init__(
        self,
        backend: str = "hybrid-engine",
        effort: str = "medium",
        server_url: str | None = None,
    ) -> None:
        self._backend = backend
        self._effort = effort
        self._server_url = server_url

    def _do_parse_options(self) -> dict[str, Any]:
        return {
            "backend": self._backend,
            # hybrid-* honours parse_method for its text-layer half; keep the
            # same text-layer-first choice as the pipeline converter. vlm-*
            # backends ignore it.
            "parse_method": "txt",
            # effort only applies to hybrid-*: medium skips image/chart
            # analysis, high enables it (MinerU2.5-Pro level).
            "effort": self._effort,
            "server_url": self._server_url,
        }


class MineruVlmHighMarkdownParser(MineruVlmMarkdownParser):
    """High preset: pins effort=high. vlm-* backends ignore effort, so this
    only differs from ``mineru-vlm`` on the hybrid-* backends."""

    mode = "mineru-vlm-high"

    def __init__(
        self,
        backend: str = "hybrid-engine",
        server_url: str | None = None,
    ) -> None:
        super().__init__(backend=backend, effort="high", server_url=server_url)
