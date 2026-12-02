"""Loopback-only LM Studio adapter using stdlib http.client (zero external dependencies)."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import http.client
import ipaddress
import json
import socket
import threading
import time
from threading import Event
from urllib.parse import quote, urlparse

from .models import AIConfig, AIResponse, AIStatus

LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
_CHAT_REQUEST_SEMAPHORE = threading.Semaphore(1)


class LMStudioSecurityError(ValueError):
    """Raised when a non-loopback or unsafe URL is passed to LMStudioProvider."""


def _validate_loopback_url(base_url: str) -> tuple[str, int, str]:
    if not isinstance(base_url, str) or len(base_url) > 2048:
        raise LMStudioSecurityError("Invalid local LM Studio URL.")
    parsed = urlparse(base_url.strip())
    if parsed.scheme not in {"http"}:
        raise LMStudioSecurityError(f"Only local http:// URLs are allowed for LM Studio (got {parsed.scheme!r}).")
    if not parsed.netloc or parsed.query or parsed.fragment:
        raise LMStudioSecurityError("LM Studio URL must not contain query or fragment data.")
    if parsed.username is not None or parsed.password is not None:
        raise LMStudioSecurityError("Credentials in LM Studio URL are forbidden.")
    host = (parsed.hostname or "").lower()
    if "%" in host or any(ord(char) < 32 for char in parsed.path):
        raise LMStudioSecurityError("Invalid characters in LM Studio URL.")
    if host != "localhost":
        try:
            is_loopback = ipaddress.ip_address(host).is_loopback
        except ValueError:
            is_loopback = False
    else:
        is_loopback = True
    if not is_loopback:
        raise LMStudioSecurityError(
            f"Refusing non-loopback LM Studio host {host!r}; only loopback addresses are permitted."
        )
    try:
        port = parsed.port or 1234
    except ValueError as exc:
        raise LMStudioSecurityError(f"Invalid LM Studio port: {exc}") from exc
    if not 1 <= port <= 65535:
        raise LMStudioSecurityError(f"Port out of range: {port}")
    base_path = parsed.path.rstrip("/")
    if "\\" in base_path:
        raise LMStudioSecurityError("Backslashes are not allowed in the LM Studio path.")
    return host, port, base_path


class _PinnedLoopbackConnection(http.client.HTTPConnection):
    def __init__(self, host: str, port: int, connect_host: str, *, timeout: float) -> None:
        super().__init__(host, port, timeout=timeout)
        self._connect_host = connect_host

    def connect(self) -> None:
        self.sock = socket.create_connection(
            (self._connect_host, self.port), self.timeout, self.source_address,
        )


class LMStudioProvider:
    """Local-only LM Studio client supporting /api/v1/* and OpenAI-compatible /v1/*."""

    def __init__(self, config: AIConfig | None = None) -> None:
        self.config = config or AIConfig()
        self._host, self._port, self._base_path = _validate_loopback_url(self.config.base_url)
        self._semaphore = _CHAT_REQUEST_SEMAPHORE

    def _resolved_loopback(self) -> str:
        try:
            address = ipaddress.ip_address(self._host)
        except ValueError:
            if self._host != "localhost":
                raise LMStudioSecurityError("LM Studio host is not a loopback address.")
            try:
                results = socket.getaddrinfo(
                    self._host, self._port, type=socket.SOCK_STREAM,
                )
            except OSError as exc:
                raise OSError("Could not resolve localhost for LM Studio.") from exc
            addresses = tuple(dict.fromkeys(item[4][0] for item in results))
            if not addresses:
                raise OSError("Localhost did not resolve to an address.")
            for candidate in addresses:
                try:
                    if not ipaddress.ip_address(candidate.split("%", 1)[0]).is_loopback:
                        raise LMStudioSecurityError(
                            "Localhost resolved to a non-loopback address; refusing the connection."
                        )
                except ValueError as exc:
                    raise LMStudioSecurityError("Localhost returned an invalid address.") from exc
            return addresses[0]
        if not address.is_loopback:
            raise LMStudioSecurityError("LM Studio host is not a loopback address.")
        return str(address)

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
        configured_connect, configured_read = self.config.effective_timeouts()
        connect_timeout = timeout if timeout is not None else configured_connect
        read_timeout = timeout if timeout is not None else configured_read
        deadline = time.monotonic() + max(connect_timeout, read_timeout)
        conn = _PinnedLoopbackConnection(
            self._host, self._port, self._resolved_loopback(), timeout=connect_timeout,
        )
        try:
            conn.request(method, full_path, body=body, headers=headers)
            if conn.sock is not None:
                conn.sock.settimeout(read_timeout)
            resp = conn.getresponse()
            if 300 <= resp.status < 400:
                raise LMStudioSecurityError(f"Refusing HTTP redirect ({resp.status}) from LM Studio endpoint.")
            limit = self.config.max_response_bytes
            chunks: list[bytes] = []
            total = 0
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("LM Studio request exceeded its time limit.")
                if conn.sock is not None:
                    conn.sock.settimeout(min(read_timeout, remaining))
                chunk = resp.read1(min(64 * 1024, limit + 1 - total))
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
                if total > limit:
                    raise ValueError(f"LM Studio response exceeded {limit} bytes.")
            raw = b"".join(chunks)
            if total > limit:
                raise ValueError(f"LM Studio response exceeded {limit} bytes.")
            if not raw:
                return resp.status, {}
            try:
                data = json.loads(raw.decode("utf-8"))
                return resp.status, data if isinstance(data, dict) else {"data": data}
            except (UnicodeDecodeError, json.JSONDecodeError):
                return resp.status, {"invalid_json": True}
        finally:
            conn.close()

    def list_models(self) -> tuple[str, ...]:
        status, data = self._request_json("GET", "/api/v1/models", timeout=5.0)
        if status == 200 and isinstance(data.get("models"), list):
            return tuple(
                dict.fromkeys(
                    model_id for entry in data["models"][:128]
                    if isinstance(entry, dict)
                    and isinstance((model_id := entry.get("key") or entry.get("id")), str)
                    and 0 < len(model_id) <= 256
                )
            )
        if status not in {404, 405}:
            raise ValueError("LM Studio did not return a valid local model list.")
        status_v1, data_v1 = self._request_json("GET", "/v1/models", timeout=5.0)
        if status_v1 == 200 and isinstance(data_v1.get("data"), list):
            return tuple(
                dict.fromkeys(
                    model_id for entry in data_v1["data"][:128]
                    if isinstance(entry, dict)
                    and isinstance((model_id := entry.get("id")), str)
                    and 0 < len(model_id) <= 256
                )
            )
        raise ValueError("LM Studio model-list endpoints are unavailable.")

    def health_check(self) -> AIStatus:
        if not self.config.enabled:
            return AIStatus.DISABLED
        conn_t, _ = self.config.effective_timeouts()
        try:
            status, data = self._request_json("GET", "/api/v1/models", timeout=conn_t)
        except (OSError, TimeoutError):
            return AIStatus.UNREACHABLE
        except (LMStudioSecurityError, ValueError):
            return AIStatus.ERROR
        if status == 200 and isinstance(data.get("models"), list):
            if not self.config.model:
                return (
                    AIStatus.AVAILABLE
                    if any(isinstance(entry, dict) and entry.get("loaded_instances") for entry in data["models"])
                    else AIStatus.MODEL_NOT_LOADED
                )
            for entry in data["models"]:
                if isinstance(entry, dict) and entry.get("key") == self.config.model:
                    if entry.get("loaded_instances"):
                        return AIStatus.AVAILABLE
                    return AIStatus.MODEL_NOT_LOADED
            return AIStatus.MODEL_NOT_LOADED
        try:
            status_v1, data_v1 = self._request_json("GET", "/v1/models", timeout=conn_t)
        except (OSError, TimeoutError):
            return AIStatus.UNREACHABLE
        if status_v1 == 200 and isinstance(data_v1.get("data"), list):
            ids = {entry.get("id") for entry in data_v1["data"] if isinstance(entry, dict)}
            if not self.config.model:
                return AIStatus.AVAILABLE if ids else AIStatus.MODEL_NOT_LOADED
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
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            return AIResponse(
                status=AIStatus.ERROR,
                model=self.config.model,
                latency_ms=elapsed,
                error="LM Studio returned an invalid OpenAI-compatible response.",
            )
        msg_obj = choices[0].get("message")
        if not isinstance(msg_obj, dict):
            return AIResponse(
                status=AIStatus.ERROR,
                model=self.config.model,
                latency_ms=elapsed,
                error="LM Studio returned an invalid OpenAI-compatible response.",
            )
        content_value = msg_obj.get("content", "")
        reasoning_value = msg_obj.get("reasoning_content", "")
        if not isinstance(content_value, str) or not isinstance(reasoning_value, str):
            return AIResponse(
                status=AIStatus.ERROR,
                model=self.config.model,
                latency_ms=elapsed,
                error="LM Studio returned an invalid OpenAI-compatible response.",
            )
        content = content_value.strip()
        reasoning_content = reasoning_value.strip()
        usage = data.get("usage") or {}
        if not isinstance(usage, dict):
            usage = {}
        response_model = data.get("model")
        if not isinstance(response_model, str) or not response_model:
            response_model = self.config.model
        prompt_tokens = usage.get("prompt_tokens")
        completion_tokens = usage.get("completion_tokens")
        if type(prompt_tokens) is not int:
            prompt_tokens = None
        if type(completion_tokens) is not int:
            completion_tokens = None
        if not content and reasoning_content:
            return AIResponse(
                status=AIStatus.ERROR,
                model=response_model,
                raw_text="",
                latency_ms=elapsed,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                error="Model exhausted max_tokens in reasoning without emitting content.",
            )
        return AIResponse(
            status=AIStatus.AVAILABLE,
            model=response_model,
            raw_text=content,
            latency_ms=elapsed,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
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
        if not self.config.model:
            return AIResponse(
                status=AIStatus.MODEL_NOT_LOADED, model="",
                error="Select an installed local model before requesting an explanation.",
            )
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
        except TimeoutError as exc:
            elapsed = int((time.monotonic() - started) * 1000)
            return AIResponse(status=AIStatus.UNREACHABLE, model=self.config.model, latency_ms=elapsed, error=str(exc))
        except (ValueError, LMStudioSecurityError) as exc:
            elapsed = int((time.monotonic() - started) * 1000)
            return AIResponse(status=AIStatus.ERROR, model=self.config.model, latency_ms=elapsed, error=str(exc))
        except OSError:
            elapsed = int((time.monotonic() - started) * 1000)
            return AIResponse(status=AIStatus.UNREACHABLE, model=self.config.model, latency_ms=elapsed, error="LM Studio could not be reached.")
        finally:
            self._semaphore.release()
