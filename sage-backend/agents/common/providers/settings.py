from typing import Literal

from pydantic import BaseModel

ReasoningLevel = Literal["minimal", "low", "medium", "high"]


class ChatModelSettings(BaseModel):
    """System-level chat model settings, resolved by ModelFactory.

    Users never set these directly; they come from Config (env-overridable)
    merged with per-size defaults and call-site overrides. Each provider maps
    the fields it supports onto its SDK's parameter names and must not drop
    a field silently unless documented.
    """

    temperature: float
    timeout: int
    max_retries: int
    reasoning_level: ReasoningLevel | None = None
    max_output_tokens: int | None = None
    # Ollama only: context window to request from the server. Without it
    # Ollama falls back to a small default (2k-4k) and silently truncates
    # long inputs such as thesis content.
    num_ctx: int | None = None
