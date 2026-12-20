"""Modular conversational AI assistant service for Windows Dynamic Island powered by Gemini API."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Literal, Protocol
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

from ..core.models import (
    OPENROUTER_AUTO_MODEL,
    is_openrouter_free_model,
    valid_relay_url,
)

DEFAULT_AI_BACKEND_URL = "https://ais-pre-k7c7enxugvwrjtlumanewa-700643346519.asia-east1.run.app"
DEFAULT_HOSTED_MODEL = "gemini-3.5-flash-lite"
OPENROUTER_PROVIDER_ID = "openrouter:"
OPENROUTER_MODEL = OPENROUTER_AUTO_MODEL

MAX_QUERY_LENGTH = 1000
MAX_HISTORY_TURNS = 12
MAX_HISTORY_TURN_CHARS = 2500

ASSISTANT_EMPTY_HEIGHT = 214
ASSISTANT_MIN_HEIGHT = 348
ASSISTANT_MID_HEIGHT = 392
ASSISTANT_MAX_HEIGHT = 428


@dataclass(frozen=True)
class ConversationTurn:
    role: Literal["user", "assistant"]
    content: str


@dataclass(frozen=True)
class AssistantMessage:
    id: str
    role: Literal["user", "assistant"]
    content: str
    created_at: float
    model: str = ""


@dataclass(frozen=True)
class SearchCitation:
    url: str
    title: str = ""


@dataclass(frozen=True)
class SearchHistoryEntry:
    id: str
    query: str
    preview: str
    updated_at: float
    messages: tuple[AssistantMessage, ...]


@dataclass(frozen=True)
class FormattedBlock:
    kind: Literal["heading", "paragraph", "bullet_list", "ordered_list", "code_block"]
    text: str = ""
    level: int = 1
    items: tuple[str, ...] = ()
    language: str = ""
    code: str = ""


@dataclass(frozen=True)
class SearchResult:
    answer: str
    model: str
    provider: str
    web_search: bool = False
    sources: tuple[SearchCitation, ...] = ()


@dataclass(frozen=True)
class GeminiStatus:
    available: bool
    model: str
    web_search_supported: bool = True
    error: str = ""
    code: str = ""


class SearchError(RuntimeError):
    """Structured error raised when AI search validation or Gemini transport fails."""

    def __init__(self, message: str, code: str = "UPSTREAM_ERROR", status: int = 502) -> None:
        super().__init__(message)
        self.code = code
        self.status = status


class SearchProvider(Protocol):
    name: str

    def status(self) -> GeminiStatus:
        ...

    def search(
        self,
        query: str,
        context: str = "",
        history: Sequence[ConversationTurn] = (),
        model: str | None = None,
        web_search: bool = True,
        on_chunk: Callable[[str, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> SearchResult:
        ...


def validate_query(raw: str) -> str:
    cleaned = raw.strip()
    if not cleaned:
        raise SearchError("Please enter a question before searching.", "EMPTY_QUERY", 400)
    if len(cleaned) > MAX_QUERY_LENGTH:
        raise SearchError(
            f"Query exceeds the {MAX_QUERY_LENGTH}-character limit.",
            "QUERY_TOO_LONG",
            400,
        )
    return cleaned


def resolve_backend_url(explicit: str | None = None) -> str:
    env_url = os.environ.get("DYNAMIC_ISLAND_BACKEND_URL", "").strip()
    candidate = (explicit or "").strip() or env_url or DEFAULT_AI_BACKEND_URL
    candidate = candidate.rstrip("/")
    return candidate if valid_relay_url(candidate) else DEFAULT_AI_BACKEND_URL


def normalize_history(history: Sequence[ConversationTurn] | None) -> tuple[ConversationTurn, ...]:
    if not history:
        return ()
    cleaned: list[ConversationTurn] = []
    for turn in history:
        if turn.role not in ("user", "assistant"):
            continue
        text = turn.content.strip()
        if not text:
            continue
        cleaned.append(ConversationTurn(role=turn.role, content=text[:MAX_HISTORY_TURN_CHARS]))
    return tuple(cleaned[-MAX_HISTORY_TURNS:])


_HEADING_RE = re.compile(r"^(#{1,3})\s+(.+)$")
_BULLET_RE = re.compile(r"^([-*•])\s+")
_ORDERED_RE = re.compile(r"^\d+[.)]\s+")


def parse_answer_blocks(raw_answer: str) -> list[FormattedBlock]:
    normalized = raw_answer.replace("\r\n", "\n").strip()
    if not normalized:
        return []

    lines = normalized.split("\n")
    blocks: list[FormattedBlock] = []
    i = 0

    while i < len(lines):
        trimmed = lines[i].strip()
        if not trimmed:
            i += 1
            continue

        if trimmed.startswith("```"):
            language = trimmed[3:].strip()
            code_lines: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < len(lines) and lines[i].strip().startswith("```"):
                i += 1
            blocks.append(
                FormattedBlock(
                    kind="code_block",
                    language=language,
                    code="\n".join(code_lines).rstrip("\n"),
                )
            )
            continue

        h_match = _HEADING_RE.match(trimmed)
        if h_match:
            blocks.append(
                FormattedBlock(
                    kind="heading",
                    level=len(h_match.group(1)),
                    text=h_match.group(2).strip(),
                )
            )
            i += 1
            continue

        if _BULLET_RE.match(trimmed):
            items: list[str] = []
            while i < len(lines) and _BULLET_RE.match(lines[i].strip()):
                items.append(_BULLET_RE.sub("", lines[i].strip(), count=1).strip())
                i += 1
            blocks.append(FormattedBlock(kind="bullet_list", items=tuple(items)))
            continue

        if _ORDERED_RE.match(trimmed):
            items = []
            while i < len(lines) and _ORDERED_RE.match(lines[i].strip()):
                items.append(_ORDERED_RE.sub("", lines[i].strip(), count=1).strip())
                i += 1
            blocks.append(FormattedBlock(kind="ordered_list", items=tuple(items)))
            continue

        para_lines: list[str] = []
        while i < len(lines):
            candidate = lines[i].strip()
            if (
                not candidate
                or candidate.startswith("```")
                or _HEADING_RE.match(candidate)
                or _BULLET_RE.match(candidate)
                or _ORDERED_RE.match(candidate)
            ):
                break
            para_lines.append(candidate)
            i += 1
        if para_lines:
            blocks.append(FormattedBlock(kind="paragraph", text=" ".join(para_lines)))

    return blocks


def upsert_history(
    history: Sequence[SearchHistoryEntry],
    entry: SearchHistoryEntry,
    max_entries: int = 12,
) -> list[SearchHistoryEntry]:
    clean_query = entry.query.strip()
    if not clean_query:
        return list(history)
    filtered = [
        item
        for item in history
        if item.id != entry.id and item.query.strip().lower() != clean_query.lower()
    ]
    updated = SearchHistoryEntry(
        id=entry.id,
        query=clean_query,
        preview=entry.preview,
        updated_at=entry.updated_at,
        messages=entry.messages,
    )
    return [updated, *filtered][:max_entries]


def summarize_preview(answer: str) -> str:
    no_code = re.sub(r"```[\s\S]*?```", " ", answer)
    no_bold = re.sub(r"\*\*([^*]+)\*\*", r"\1", no_code)
    no_inline_code = re.sub(r"`([^`]+)`", r"\1", no_bold)
    no_marks = re.sub(r"^[#>*\-\d.\s]+", "", no_inline_code, flags=re.MULTILINE)
    collapsed = re.sub(r"\s+", " ", no_marks).strip()
    return collapsed[:96] or "Answer ready"


def compute_assistant_height(
    *,
    messages: Sequence[AssistantMessage],
    loading: bool,
    error: str,
    show_history: bool,
    history_count: int,
    streaming_content: str = "",
    smart_match_count: int = 0,
    has_submitted_query: bool = False,
) -> int:
    if not (show_history or history_count or messages or streaming_content or loading or error
            or smart_match_count or has_submitted_query):
        return ASSISTANT_EMPTY_HEIGHT
    if show_history:
        return ASSISTANT_MID_HEIGHT if history_count >= 4 else ASSISTANT_MIN_HEIGHT
    if not messages and not streaming_content:
        return ASSISTANT_MID_HEIGHT if history_count >= 3 else ASSISTANT_MIN_HEIGHT
    total_chars = sum(len(m.content) for m in messages) + len(streaming_content)
    has_code_or_multi = (
        len(messages) > 2
        or "```" in streaming_content
        or "\n" in streaming_content
        or any("```" in m.content or "\n" in m.content for m in messages)
    )
    if total_chars >= 420 or len(messages) >= 4 or (has_code_or_multi and total_chars >= 220):
        return ASSISTANT_MAX_HEIGHT
    if total_chars >= 160 or len(messages) >= 2 or len(streaming_content) >= 60 or loading or bool(error):
        return ASSISTANT_MID_HEIGHT
    return ASSISTANT_MIN_HEIGHT


class HostedBackendSearchProvider:
    """Zero-configuration AI assistant communicating with the hosted Gemini backend."""

    name = "gemini"

    def __init__(
        self,
        *,
        backend_url: str | None = None,
        model: str | None = None,
        timeout: float = 45.0,
    ) -> None:
        self._explicit_backend_url = backend_url
        self._model = (model or "").strip()
        self._timeout = timeout

    @property
    def backend_url(self) -> str:
        return resolve_backend_url(self._explicit_backend_url)

    def status(self) -> GeminiStatus:
        url = f"{self.backend_url}/api/ai/status"
        req = Request(
            url,
            headers={
                "Accept": "application/json",
                "User-Agent": "WindowsDynamicIsland/2.1",
            },
            method="GET",
        )
        fallback_model = self._model or DEFAULT_HOSTED_MODEL
        try:
            with urlopen(req, timeout=min(self._timeout, 6.0)) as resp:
                raw = resp.read().decode("utf-8", errors="replace").strip()
                parsed = json.loads(raw) if raw else {}
                if not isinstance(parsed, dict):
                    raise ValueError("Invalid status payload")
                available = bool(parsed.get("available"))
                model = str(parsed.get("model") or fallback_model)
                web_supported = bool(parsed.get("webSearchSupported", True))
                reason = str(parsed.get("reason") or "").strip()
                if not available:
                    return GeminiStatus(
                        available=False,
                        model=model,
                        web_search_supported=web_supported,
                        code="AI_UNAVAILABLE",
                        error=reason or "Hosted AI service is temporarily unavailable.",
                    )
                return GeminiStatus(
                    available=True,
                    model=model,
                    web_search_supported=web_supported,
                )
        except HTTPError as exc:
            code = int(getattr(exc, "code", 502) or 502)
            msg = (
                "Hosted AI backend is not published yet or endpoint was not found."
                if code == 404
                else f"Hosted AI status check failed (HTTP {code})."
            )
            return GeminiStatus(
                available=False,
                model=fallback_model,
                web_search_supported=True,
                code="BACKEND_UNREACHABLE",
                error=msg,
            )
        except (URLError, OSError, TimeoutError, ValueError):
            return GeminiStatus(
                available=False,
                model=fallback_model,
                web_search_supported=True,
                code="BACKEND_UNREACHABLE",
                error="Hosted AI service is unreachable right now. Local smart search works offline.",
            )

    def search(
        self,
        query: str,
        context: str = "",
        history: Sequence[ConversationTurn] = (),
        model: str | None = None,
        web_search: bool = True,
        on_chunk: Callable[[str, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> SearchResult:
        clean_query = validate_query(query)
        if is_cancelled and is_cancelled():
            raise SearchError("Response stopped.", "CANCELLED", 499)

        turns = normalize_history(history)
        requested_model = (model or self._model or "").strip()
        body: dict[str, Any] = {
            "query": clean_query,
            "context": context.strip()[:1200],
            "history": [{"role": t.role, "content": t.content} for t in turns],
            "webSearch": bool(web_search),
            "stream": True,
        }
        if requested_model:
            body["model"] = requested_model

        url = f"{self.backend_url}/api/ai/chat"
        payload = json.dumps(body).encode("utf-8")
        req = Request(
            url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Accept": "text/event-stream, application/json",
                "User-Agent": "WindowsDynamicIsland/2.1",
            },
            method="POST",
        )

        assembled = ""
        resolved_model = requested_model or DEFAULT_HOSTED_MODEL
        citations: list[SearchCitation] = []

        def apply_sources(raw_sources: Any) -> None:
            if not isinstance(raw_sources, list):
                return
            for item in raw_sources[:6]:
                if not isinstance(item, dict):
                    continue
                src_url = item.get("url")
                if isinstance(src_url, str) and src_url.startswith("http"):
                    citations.append(
                        SearchCitation(
                            url=src_url,
                            title=str(item.get("title") or "").strip(),
                        )
                    )

        try:
            with urlopen(req, timeout=self._timeout) as resp:
                content_type = (resp.headers.get("Content-Type") or "").lower()
                if "text/event-stream" in content_type:
                    for raw_line in resp:
                        if is_cancelled and is_cancelled():
                            raise SearchError("Response stopped.", "CANCELLED", 499)
                        line = raw_line.decode("utf-8", errors="replace").strip()
                        if not line or line.startswith(":"):
                            continue
                        if line.startswith("data:"):
                            line = line[5:].strip()
                        if not line or line == "[DONE]":
                            continue
                        try:
                            event = json.loads(line)
                        except ValueError:
                            continue
                        if not isinstance(event, dict):
                            continue
                        etype = event.get("type")
                        if etype == "delta":
                            full_text = event.get("text")
                            delta_txt = event.get("delta")
                            if isinstance(full_text, str) and len(full_text) >= len(assembled):
                                chunk = full_text[len(assembled) :]
                                assembled = full_text
                                if chunk and on_chunk is not None:
                                    on_chunk(chunk, assembled)
                            elif isinstance(delta_txt, str) and delta_txt:
                                assembled += delta_txt
                                if on_chunk is not None:
                                    on_chunk(delta_txt, assembled)
                        elif etype == "done":
                            done_answer = event.get("answer")
                            if isinstance(done_answer, str) and done_answer.strip():
                                if not assembled:
                                    assembled = done_answer.strip()
                                    if on_chunk is not None:
                                        on_chunk(assembled, assembled)
                                else:
                                    assembled = done_answer.strip()
                            if isinstance(event.get("model"), str) and event["model"].strip():
                                resolved_model = event["model"].strip()
                            apply_sources(event.get("sources"))
                        elif etype == "error":
                            err_code = str(event.get("code") or "UPSTREAM_ERROR")
                            err_msg = str(
                                event.get("error") or "Unable to complete the AI request right now."
                            )
                            raise SearchError(err_msg, err_code, 502)
                else:
                    raw_body = resp.read().decode("utf-8", errors="replace").strip()
                    parsed = json.loads(raw_body) if raw_body else {}
                    if isinstance(parsed, dict):
                        ans = parsed.get("answer")
                        if isinstance(ans, str) and ans.strip():
                            assembled = ans.strip()
                            if on_chunk is not None:
                                on_chunk(assembled, assembled)
                        if isinstance(parsed.get("model"), str) and parsed["model"].strip():
                            resolved_model = parsed["model"].strip()
                        apply_sources(parsed.get("sources"))
        except SearchError:
            raise
        except HTTPError as exc:
            status_code = int(getattr(exc, "code", 502) or 502)
            err_code = "UPSTREAM_ERROR"
            detail = ""
            try:
                raw_err = exc.read().decode("utf-8", errors="replace")
                parsed_err = json.loads(raw_err)
                if isinstance(parsed_err, dict):
                    err_code = str(parsed_err.get("code") or err_code)
                    detail = str(parsed_err.get("error") or "")
            except Exception:
                detail = ""
            if status_code == 404:
                raise SearchError(
                    "Hosted AI backend endpoint was not found. Make sure the backend service is deployed.",
                    "BACKEND_UNREACHABLE",
                    404,
                ) from exc
            if status_code == 429:
                raise SearchError(
                    detail or "Too many requests right now. Please wait a moment and try again.",
                    err_code if err_code != "UPSTREAM_ERROR" else "RATE_LIMITED",
                    429,
                ) from exc
            if status_code == 503:
                raise SearchError(
                    detail or "Hosted AI service is temporarily unavailable.",
                    "AI_UNAVAILABLE",
                    503,
                ) from exc
            raise SearchError(
                detail or f"AI service returned HTTP {status_code}.",
                err_code,
                status_code,
            ) from exc
        except (URLError, OSError, TimeoutError, ValueError) as exc:
            raise SearchError(
                "Unable to reach the hosted AI service. Check internet connectivity and try again.",
                "AI_NETWORK_ERROR",
                503,
            ) from exc

        answer = assembled.strip()
        if not answer:
            raise SearchError(
                "AI returned an empty answer. Try rephrasing your question.",
                "EMPTY_RESPONSE",
                502,
            )
        deduped_sources = tuple({c.url: c for c in citations}.values())
        return SearchResult(
            answer=answer,
            model=resolved_model,
            provider=self.name,
            web_search=web_search,
            sources=deduped_sources,
        )


class OllamaProvider:
    """Use a local model only. Never route failures to the hosted provider."""
    name = "Ollama"

    def __init__(self, model: str) -> None:
        self.model = model

    def request(
        self, path: str, payload: dict[str, Any] | None = None,
        on_chunk: Callable[[str, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> dict[str, Any]:
        from urllib.request import HTTPRedirectHandler, ProxyHandler, build_opener

        class NoRedirect(HTTPRedirectHandler):
            def redirect_request(self, *args: Any, **kwargs: Any) -> None:
                return None

        req = Request("http://127.0.0.1:11434/api/" + path,
                      data=json.dumps(payload).encode() if payload else None,
                      headers={"Content-Type": "application/json"})
        try:
            with build_opener(ProxyHandler({}), NoRedirect()).open(
                req, timeout=90 if payload else 3
            ) as response:
                if not payload:
                    return dict(json.load(response))
                answer = ""
                for line in response:
                    if is_cancelled and is_cancelled():
                        raise SearchError("Cancelled", "CANCELLED")
                    event = json.loads(line)
                    if event.get("error"):
                        raise SearchError(str(event["error"]), "LOCAL_ERROR")
                    delta = event.get("message", {}).get("content", "")
                    answer += delta
                    if delta and on_chunk:
                        on_chunk(delta, answer)
                    if event.get("done"):
                        return {"message": {"content": answer}}
                raise SearchError("Ollama stopped before finishing.", "LOCAL_ERROR")
        except (OSError, ValueError) as exc:
            raise SearchError("Check Ollama and your local model.", "LOCAL_OFFLINE") from exc

    def status(self) -> GeminiStatus:
        try:
            models = self.request("tags")["models"]
            available = any(m["name"] in (self.model, self.model + ":latest") for m in models)
            return GeminiStatus(available, self.model, False, "" if available else "Model missing")
        except (SearchError, KeyError, TypeError):
            return GeminiStatus(False, self.model, False, "Check Ollama")

    def search(
        self,
        query: str,
        context: str = "",
        history: Sequence[ConversationTurn] = (),
        model: str | None = None,
        web_search: bool = True,
        on_chunk: Callable[[str, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> SearchResult:
        messages = [{"role": t.role, "content": t.content} for t in normalize_history(history)]
        messages.append({"role": "user", "content": validate_query(query)})
        if is_cancelled and is_cancelled():
            raise SearchError("Cancelled", "CANCELLED")
        result = self.request("chat", {
            "model": self.model, "messages": messages, "stream": True,
            "options": {"num_ctx": 4096},
        }, on_chunk, is_cancelled)
        answer = result.get("message", {}).get("content", "").strip()
        if not answer:
            raise SearchError("Empty Ollama response.")
        return SearchResult(answer, self.model, self.name)



class _NoGeminiRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        # Never forward the credential header to another destination.
        return None


class DirectGeminiProvider:
    """Use Google's official HTTPS endpoint without an app-operated relay."""
    name = "gemini"

    def __init__(self, key: str) -> None:
        self._key = key

    def _request(self, model: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        if not self._key:
            raise SearchError("Add your Gemini API key in AI Provider settings.", "AI_KEY_REQUIRED")
        if not re.fullmatch(r"gemini-[a-z0-9.-]{1,79}", model):
            raise SearchError("Choose a supported Gemini model.", "AI_MODEL")
        method = ":generateContent" if body is not None else ""
        req = Request(
            "https://generativelanguage.googleapis.com/v1beta/models/" + model + method,
            data=json.dumps(body).encode("utf-8") if body is not None else None,
            headers={"x-goog-api-key": self._key, "Content-Type": "application/json"},
        )
        try:
            with build_opener(_NoGeminiRedirect()).open(req, timeout=45 if body else 8) as reply:
                raw = reply.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("Response too large")
            result = json.loads(raw)
            if not isinstance(result, dict):
                raise ValueError("Invalid response")
            return result
        except HTTPError as exc:
            if exc.code in (400, 401, 403):
                if exc.code == 400 and body and body.get("tools"):
                    reason = exc.read(4096).lower()
                    if any(term in reason for term in (b"google_search", b"google search", b"grounding", b"tool use")):
                        raise SearchError("Search is unavailable for this model.", "AI_WEB_SEARCH") from None
                raise SearchError("Google rejected the request. Check your key and Gemini access.", "AI_KEY_OR_ACCESS") from None
            if exc.code == 429:
                raise SearchError("Gemini quota reached. Check your Google AI Studio usage.", "AI_QUOTA") from None
            if exc.code == 404:
                raise SearchError("This Gemini model is unavailable for your account.", "AI_MODEL") from None
            raise SearchError("Google Gemini is temporarily unavailable.", "AI_UNAVAILABLE") from None
        except (OSError, ValueError):
            raise SearchError("Could not connect to Google Gemini. Check your connection.", "AI_NETWORK_ERROR") from None

    def status(self) -> GeminiStatus:
        try:
            self._request(DEFAULT_HOSTED_MODEL)
        except SearchError as exc:
            return GeminiStatus(False, DEFAULT_HOSTED_MODEL, False, str(exc), exc.code)
        return GeminiStatus(True, DEFAULT_HOSTED_MODEL, False)

    def search(
        self,
        query: str,
        context: str = "",
        history: Sequence[ConversationTurn] = (),
        model: str | None = None,
        web_search: bool = True,
        on_chunk: Callable[[str, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> SearchResult:
        if is_cancelled and is_cancelled():
            raise SearchError("Cancelled", "CANCELLED")
        model = model or DEFAULT_HOSTED_MODEL
        contents = [
            {"role": "model" if t.role == "assistant" else "user", "parts": [{"text": t.content}]}
            for t in normalize_history(history)
        ]
        contents.append({"role": "user", "parts": [{"text": validate_query(query)}]})
        body: dict[str, Any] = {"contents": contents}
        if web_search:
            body["tools"] = [{"google_search": {}}]
        try:
            result = self._request(model, body)
        except SearchError as exc:
            if exc.code != "AI_WEB_SEARCH" or not web_search or (is_cancelled and is_cancelled()):
                raise
            # Retry only an explicit tool rejection, on the same account and model.
            result = self._request(model, {"contents": contents})
        if is_cancelled and is_cancelled():
            raise SearchError("Cancelled", "CANCELLED")
        candidate: dict[str, Any] = next(iter(result.get("candidates") or []), {})
        parts = candidate.get("content", {}).get("parts", [])
        answer = "".join(
            part["text"] for part in parts
            if isinstance(part.get("text"), str) and not part.get("thought")
        ).strip()
        if not answer:
            raise SearchError("Google Gemini returned no answer for that question.", "AI_EMPTY")
        sources: dict[str, SearchCitation] = {}
        metadata = candidate.get("groundingMetadata") or {}
        for chunk in metadata.get("groundingChunks", []):
            web = chunk.get("web") or {}
            uri = web.get("uri") or ""
            if isinstance(uri, str) and len(uri) <= 4096 and uri.startswith("https://"):
                sources[uri] = SearchCitation(uri, str(web.get("title") or "")[:180])
        if on_chunk:
            on_chunk(answer, answer)
        return SearchResult(answer, model, self.name, bool(web_search and metadata), tuple(sources.values())[:4])


def openrouter_free_catalog() -> list[tuple[str, str]]:
    """List public text models with a free variant and zero token prices."""
    req = Request("https://openrouter.ai/api/v1/models", headers={"Accept": "application/json"})
    with build_opener(_NoGeminiRedirect()).open(req, timeout=8) as reply:
        raw = reply.read(4_000_001)
    if len(raw) > 4_000_000:
        raise ValueError("Catalog response too large")
    result = json.loads(raw)
    entries: dict[str, str] = {}
    for row in result.get("data", []):
        ident = row.get("id")
        if not isinstance(ident, str) or not is_openrouter_free_model(ident):
            continue
        pricing = row.get("pricing") or {}
        try:
            if float(pricing["prompt"]) != 0 or float(pricing["completion"]) != 0:
                continue
        except (KeyError, ValueError, TypeError, OverflowError):
            continue
        arch = row.get("architecture") or {}
        if "text" not in (arch.get("input_modalities") or []) or "text" not in (arch.get("output_modalities") or []):
            continue
        name = " ".join(str(row.get("name") or ident).split())[:100]
        entries[ident] = name
    return sorted(entries.items(), key=lambda item: (item[1].casefold(), item[0]))


class OpenRouterProvider:
    """Direct BYOK chat using the free-model router, without local inference."""
    name = "OpenRouter"

    def __init__(self, key: str) -> None:
        self._key = key

    def _request(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        if not self._key:
            raise SearchError("Set your OpenRouter key in AI Provider settings.", "AI_KEY_REQUIRED")
        req = Request(
            "https://openrouter.ai/api/v1/" + ("chat/completions" if payload is not None else "key"),
            data=json.dumps(payload).encode("utf-8") if payload is not None else None,
            headers={"Authorization": "Bearer " + self._key, "Content-Type": "application/json"},
        )
        try:
            with build_opener(_NoGeminiRedirect()).open(req, timeout=45 if payload is not None else 8) as reply:
                raw = reply.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("Response too large")
            result = json.loads(raw)
            if not isinstance(result, dict):
                raise ValueError("Invalid response")
            return result
        except HTTPError as exc:
            if exc.code in (401, 403):
                raise SearchError("OpenRouter rejected this key. Check your key and account access.", "AI_KEY_OR_ACCESS") from None
            if exc.code in (402, 429):
                raise SearchError("OpenRouter account or free-model limit reached.", "AI_QUOTA") from None
            raise SearchError("OpenRouter cannot answer right now. Try again later or switch to Gemini.", "AI_UNAVAILABLE") from None
        except (OSError, ValueError):
            raise SearchError("Could not connect to OpenRouter. Check your connection.", "AI_NETWORK_ERROR") from None

    def status(self) -> GeminiStatus:
        try:
            result = self._request()
            if not isinstance(result.get("data"), dict):
                raise SearchError("OpenRouter returned an unexpected status.", "AI_UNAVAILABLE")
        except SearchError as exc:
            return GeminiStatus(False, OPENROUTER_MODEL, False, str(exc), exc.code)
        return GeminiStatus(True, OPENROUTER_MODEL, False)

    def search(
        self,
        query: str,
        context: str = "",
        history: Sequence[ConversationTurn] = (),
        model: str | None = None,
        web_search: bool = True,
        on_chunk: Callable[[str, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> SearchResult:
        if is_cancelled and is_cancelled():
            raise SearchError("Cancelled", "CANCELLED")
        messages = [{"role": t.role, "content": t.content} for t in normalize_history(history)]
        messages.append({"role": "user", "content": validate_query(query)})
        selected = model if model and is_openrouter_free_model(model) else OPENROUTER_MODEL
        result = self._request({"model": selected, "messages": messages})
        if is_cancelled and is_cancelled():
            raise SearchError("Cancelled", "CANCELLED")
        choice: dict[str, Any] = next(iter(result.get("choices") or []), {})
        answer = (choice.get("message") or {}).get("content")
        if not isinstance(answer, str) or not answer.strip():
            raise SearchError("OpenRouter returned no answer. Free models can be busy; try again later.", "AI_EMPTY")
        answer = answer.strip()
        if on_chunk:
            on_chunk(answer, answer)
        reported_model = " ".join(str(result.get("model") or "").split())[:160]
        return SearchResult(answer, reported_model, self.name)


def create_search_provider(
    backend_url: str | None = None,
    *,
    gemini_key: str = "",
    openrouter_key: str = "",
    allow_public_relay: bool = True,
) -> SearchProvider:
    explicit = (backend_url or "").strip()
    if explicit == OPENROUTER_PROVIDER_ID:
        return OpenRouterProvider(openrouter_key)
    local = explicit[7:].strip() if explicit.startswith("ollama:") else ""
    if local:
        return OllamaProvider(local)
    if explicit and resolve_backend_url(explicit) == explicit:
        return HostedBackendSearchProvider(backend_url=explicit)
    if gemini_key:
        return DirectGeminiProvider(gemini_key)
    local = os.getenv("ORBIT_OLLAMA_MODEL", "").strip()
    if local:
        return OllamaProvider(local)
    configured_relay = os.getenv("DYNAMIC_ISLAND_BACKEND_URL", "").strip().rstrip("/")
    if allow_public_relay or (configured_relay and resolve_backend_url(configured_relay) == configured_relay):
        return HostedBackendSearchProvider()
    return DirectGeminiProvider("")
