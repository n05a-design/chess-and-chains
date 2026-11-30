"""Loopback-only LM Studio adapter using stdlib http.client (zero external dependencies)."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import http.client
import json
import threading
import time
from threading import Event
from urllib.parse import quote, urlparse

from .models import AIConfig, AIResponse, AIStatus

LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


class LMStudioSecurityError(ValueError):
    """Raised when a non-loopback or unsafe URL is passed to LMStudioProvider."""


def _validate_loopback_url(base_url: str) -> tuple[str, int, str]:
    parsed = urlparse(base_url.strip())
    if parsed.scheme not in {"http"}:
        raise LMStudioSecurityError(f"Only local http:// URLs are allowed for LM Studio (got {parsed.scheme!r}).")
    if parsed.username is not None or parsed.password is not None:
        raise LMStudioSecurityError("Credentials in LM Studio URL are forbidden.")
    host = (parsed.hostname or "").lower()
    if host not in LOOPBACK_HOSTS:
        raise LMStudioSecurityError(
            f"Refusing non-loopback LM Studio host {host!r}; only {sorted(LOOPBACK_HOSTS)} are permitted."
        )
    try:
        port = parsed.port or 1234
    except ValueError as exc:
        raise LMStudioSecurityError(f"Invalid LM Studio port: {exc}") from exc
    if not 1 <= port <= 65535:
        raise LMStudioSecurityError(f"Port out of range: {port}")
    base_path = parsed.path.rstrip("/")
    return host, port, base_path


class LMStudioProvider:
    """Local-only LM Studio client supporting /api/v1/* and OpenAI-compatible /v1/*."""

    def __init__(self, config: AIConfig | None = None) -> None:
        self.config = config or AIConfig()
        self._host, self._port, self._base_path = _validate_loopback_url(self.config.base_url)
        self._semaphore = threading.Semaphore(1)

    def _request_json(
        self,
        method: str,
        path: str,
        payload: dict | None = None,
        *,
        timeout: float | None = None,
    ) -> tuple[int, dict]:
        full_path = f"{self._base_path}{path}"
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        _conn_t, read_t = self.config.effective_timeouts()
        conn = http.client.HTTPConnection(
            self._host, self._port, timeout=timeout if timeout is not None else read_t
        )
        try:
            conn.request(method, full_path, body=body, headers=headers)
            resp = conn.getresponse()
            if 300 <= resp.status < 400:
                raise LMStudioSecurityError(f"Refusing HTTP redirect ({resp.status}) from LM Studio endpoint.")
            limit = self.config.max_response_bytes
            raw = resp.read(limit + 1)
            if len(raw) > limit:
                raise ValueError(f"LM Studio response exceeded {limit} bytes.")
            if not raw:
                return resp.status, {}
            try:
                data = json.loads(raw.decode("utf-8"))
                return resp.status, data if isinstance(data, dict) else {"data": data}
            except (UnicodeDecodeError, json.JSONDecodeError):
                return resp.status, {"raw": raw.decode("utf-8", errors="replace")}
        finally:
            conn.close()

    def list_models(self) -> tuple[str, ...]:
        status, data = self._request_json("GET", "/api/v1/models", timeout=5.0)
        if status == 200 and isinstance(data.get("models"), list):
            return tuple(str(m.get("key") or m.get("id") or "") for m in data["models"] if m.get("key") or m.get("id"))
        status_v1, data_v1 = self._request_json("GET", "/v1/models", timeout=5.0)
        if status_v1 == 200 and isinstance(data_v1.get("data"), list):
            return tuple(str(m.get("id") or "") for m in data_v1["data"] if m.get("id"))
        return ()

    def health_check(self) -> AIStatus:
        if not self.config.enabled:
            return AIStatus.DISABLED
        conn_t, _ = self.config.effective_timeouts()
        try:
            status, data = self._request_json("GET", "/api/v1/models", timeout=conn_t)
        except OSError:
            return AIStatus.UNREACHABLE
        if status == 200 and isinstance(data.get("models"), list):
            for entry in data["models"]:
                if entry.get("key") == self.config.model:
                    if entry.get("loaded_instances"):
                        return AIStatus.AVAILABLE
                    return AIStatus.MODEL_NOT_LOADED
            return AIStatus.MODEL_NOT_LOADED
        try:
            status_v1, data_v1 = self._request_json("GET", "/v1/models", timeout=conn_t)
        except OSError:
            return AIStatus.UNREACHABLE
        if status_v1 == 200 and isinstance(data_v1.get("data"), list):
            ids = {entry.get("id") for entry in data_v1["data"]}
            return AIStatus.AVAILABLE if self.config.model in ids else AIStatus.MODEL_NOT_LOADED
        return AIStatus.ERROR

    def load_model(self, model_id: str | None = None) -> tuple[bool, dict]:
        """Explicitly request LM Studio to load a local model via POST /api/v1/models/load."""
        target = model_id or self.config.model
        status, data = self._request_json("POST", "/api/v1/models/load", {"model": target}, timeout=60.0)
        return 200 <= status < 300, data

    def download_status(self, job_id: str) -> tuple[int, dict]:
        """Read-only status check via GET /api/v1/models/download/status/:job_id."""
        safe_id = quote(job_id.strip(), safe="")
        return self._request_json("GET", f"/api/v1/models/download/status/{safe_id}", timeout=5.0)

    def _parse_openai_response(self, data: dict, elapsed: int) -> AIResponse:
        choice = data["choices"][0]
        msg_obj = choice.get("message") or {}
        content = str(msg_obj.get("content") or "").strip()
        reasoning_content = str(msg_obj.get("reasoning_content") or "").strip()
        usage = data.get("usage") or {}
        if not content and reasoning_content:
            return AIResponse(
                status=AIStatus.ERROR,
                model=str(data.get("model") or self.config.model),
                raw_text="",
                latency_ms=elapsed,
                prompt_tokens=usage.get("prompt_tokens"),
                completion_tokens=usage.get("completion_tokens"),
                error="Model exhausted max_tokens in reasoning without emitting content.",
            )
        return AIResponse(
            status=AIStatus.AVAILABLE,
            model=str(data.get("model") or self.config.model),
            raw_text=content,
            latency_ms=elapsed,
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
        )

    def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        max_tokens: int | None = None,
        temperature: float | None = None,
        cancel_event: Event | None = None,
    ) -> AIResponse:
        if not self.config.enabled:
            return AIResponse(status=AIStatus.DISABLED, model=self.config.model, error="AI is disabled.")
        if cancel_event is not None and cancel_event.is_set():
            return AIResponse(status=AIStatus.ERROR, model=self.config.model, error="Cancelled before start.")
        if not self._semaphore.acquire(blocking=False):
            return AIResponse(status=AIStatus.BUSY, model=self.config.model, error="Another AI request is running.")

        started = time.monotonic()
        try:
            openai_payload: dict = {
                "model": self.config.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "max_tokens": max_tokens or self.config.max_tokens,
                "temperature": self.config.temperature if temperature is None else temperature,
            }
            if self.config.reasoning is not None:
                openai_payload["reasoning_effort"] = self.config.reasoning

            status, data = self._request_json("POST", "/v1/chat/completions", openai_payload)
            elapsed = int((time.monotonic() - started) * 1000)

            if status == 200 and isinstance(data.get("choices"), list) and data["choices"]:
                return self._parse_openai_response(data, elapsed)

            if status in {404, 405}:
                v1_payload: dict = {
                    "model": self.config.model,
                    "system_prompt": system_prompt,
                    "input": user_prompt,
                    "max_output_tokens": max_tokens or self.config.max_tokens,
                    "temperature": self.config.temperature if temperature is None else temperature,
                }
                if self.config.reasoning is not None:
                    v1_payload["reasoning"] = self.config.reasoning
                status2, data2 = self._request_json("POST", "/api/v1/chat", v1_payload)
                elapsed = int((time.monotonic() - started) * 1000)
                if 200 <= status2 < 300:
                    text = data2.get("output") or data2.get("response") or data2.get("content") or ""
                    return AIResponse(
                        status=AIStatus.AVAILABLE,
                        model=self.config.model,
                        raw_text=str(text),
                        latency_ms=elapsed,
                    )
                return AIResponse(
                    status=AIStatus.ERROR,
                    model=self.config.model,
                    latency_ms=elapsed,
                    error=f"LM Studio /api/v1/chat returned HTTP {status2}: {data2}",
                )

            return AIResponse(
                status=AIStatus.ERROR,
                model=self.config.model,
                latency_ms=elapsed,
                error=f"LM Studio returned HTTP {status}: {data}",
            )
        except LMStudioSecurityError as exc:
            elapsed = int((time.monotonic() - started) * 1000)
            return AIResponse(status=AIStatus.ERROR, model=self.config.model, latency_ms=elapsed, error=str(exc))
        except (TimeoutError, ValueError) as exc:
            elapsed = int((time.monotonic() - started) * 1000)
            st = AIStatus.UNREACHABLE if isinstance(exc, TimeoutError) else AIStatus.ERROR
            return AIResponse(status=st, model=self.config.model, latency_ms=elapsed, error=str(exc) or "Timeout")
        except OSError as exc:
            elapsed = int((time.monotonic() - started) * 1000)
            return AIResponse(status=AIStatus.UNREACHABLE, model=self.config.model, latency_ms=elapsed, error=str(exc))
        finally:
            self._semaphore.release()
