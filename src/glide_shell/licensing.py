# SPDX-License-Identifier: MPL-2.0
"""Shell-Paket 30: offline licence and entitlement contract for Glide applications (Shell 0.17.0, D114 G3).

Tk-free. The shell defines *what* a licence is and *how* entitlements are
decided; it never contains cryptography of its own and never a private key.

- `Tier`: ``free``, ``premium``, ``ecosystem_premium``, ``development``.
- `License`: signed payload fields (licence id, tier, products, features,
  issue/expiry time, licensee label, key id). Canonical bytes via
  `canonical_payload` (UTF-8 JSON, sorted keys, no whitespace).
- `SignatureVerifier`: protocol ``verify(payload: bytes, signature: bytes) -> bool``.
  The **host** supplies a verifier built on an established library (for
  example Ed25519 from a maintained package) with an embedded *public* key.
  The shell ships only `RejectingVerifier` (accepts nothing).
- `LicenseDocument` format ``glide-license`` v1: ``{"format", "version",
  "payload": {...}, "signature": "<base64>"}``. `parse_document` checks shape,
  `verify_document` checks signature, product, key id, time window and clock skew.
- `Entitlements`: the only decision point. ``is_entitled(feature_id)`` is true
  for every feature not listed as premium (free features stay free) and for
  premium features covered by a valid licence. Protected actions call
  ``require(feature_id)`` themselves; UI state is never the check.
- Development licences are accepted only by an `Entitlements` created with
  ``allow_development=True`` (tests, local builds); release hosts leave it off.

Limits (documented, not hidden): an offline check cannot prevent tampering
with the installed program, cannot revoke a licence before its expiry, does not
bind to a device and trusts the local clock within ``clock_skew`` seconds plus
a monotonic "last seen" guard supplied by the host. No DRM is claimed.
"""
from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass, field
import json
import re
from typing import Callable, Iterable, Mapping, Protocol

FORMAT = "glide-license"
VERSION = 1
TIERS = ("free", "premium", "ecosystem_premium", "development")
PAID_TIERS = ("premium", "ecosystem_premium")
DEFAULT_CLOCK_SKEW = 24 * 3600
_FEATURE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$")
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_PRODUCT = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
MAX_DOCUMENT_BYTES = 64 * 1024


class LicenseError(ValueError):
    """Raised for malformed licence documents (shape, not trust)."""


class NotEntitled(PermissionError):
    """Raised by `Entitlements.require` when a premium feature is not covered."""

    def __init__(self, feature_id: str, reason: str):
        super().__init__(f"feature {feature_id!r} not entitled: {reason}")
        self.feature_id = feature_id
        self.reason = reason


class SignatureVerifier(Protocol):
    key_id: str

    def verify(self, payload: bytes, signature: bytes) -> bool:
        ...


class RejectingVerifier:
    """Default verifier: trusts nothing. Premium stays inactive until a host injects a real one."""

    key_id = ""

    def verify(self, payload: bytes, signature: bytes) -> bool:
        return False


@dataclass(frozen=True)
class License:
    license_id: str
    tier: str
    products: tuple = ()
    features: tuple = ()
    issued_at: int = 0
    expires_at: int | None = None
    licensee: str = ""
    key_id: str = ""

    def payload(self) -> dict:
        data = {"license_id": self.license_id, "tier": self.tier, "products": list(self.products),
                "features": list(self.features), "issued_at": self.issued_at, "licensee": self.licensee,
                "key_id": self.key_id}
        if self.expires_at is not None:
            data["expires_at"] = self.expires_at
        return data

    def covers_product(self, product_id: str) -> bool:
        if self.tier == "ecosystem_premium" and not self.products:
            return True
        return product_id in self.products


def canonical_payload(payload: Mapping) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _license_from_payload(data) -> License:
    if not isinstance(data, Mapping):
        raise LicenseError("payload must be an object")
    allowed = {"license_id", "tier", "products", "features", "issued_at", "expires_at", "licensee", "key_id"}
    unknown = set(data) - allowed
    if unknown:
        raise LicenseError(f"unknown payload fields: {sorted(unknown)}")
    lid, tier = data.get("license_id"), data.get("tier")
    if not isinstance(lid, str) or not _ID.match(lid):
        raise LicenseError("license_id invalid")
    if tier not in TIERS or tier == "free":
        raise LicenseError(f"tier invalid: {tier!r}")
    products, features = data.get("products", []), data.get("features", [])
    if not isinstance(products, list) or not all(isinstance(p, str) and _PRODUCT.match(p) for p in products):
        raise LicenseError("products invalid")
    if not isinstance(features, list) or not all(isinstance(f, str) and _FEATURE.match(f) for f in features):
        raise LicenseError("features invalid")
    issued, expires = data.get("issued_at", 0), data.get("expires_at")
    if not isinstance(issued, int) or isinstance(issued, bool) or issued < 0:
        raise LicenseError("issued_at invalid")
    if expires is not None and (not isinstance(expires, int) or isinstance(expires, bool) or expires <= issued):
        raise LicenseError("expires_at invalid")
    licensee, key_id = data.get("licensee", ""), data.get("key_id", "")
    if not isinstance(licensee, str) or len(licensee) > 200 or not isinstance(key_id, str) or len(key_id) > 64:
        raise LicenseError("licensee or key_id invalid")
    return License(lid, tier, tuple(products), tuple(features), issued, expires, licensee, key_id)


@dataclass(frozen=True)
class LicenseDocument:
    license: License
    payload_bytes: bytes
    signature: bytes


def parse_document(raw) -> LicenseDocument:
    """Parse text/bytes of a ``glide-license`` document. Raises `LicenseError`."""
    if isinstance(raw, str):
        raw = raw.encode("utf-8")
    if not isinstance(raw, (bytes, bytearray)) or len(raw) > MAX_DOCUMENT_BYTES:
        raise LicenseError("document missing or too large")
    try:
        data = json.loads(bytes(raw).decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise LicenseError("document is not JSON") from exc
    if not isinstance(data, dict) or data.get("format") != FORMAT or data.get("version") != VERSION:
        raise LicenseError("unsupported document format")
    if set(data) - {"format", "version", "payload", "signature"}:
        raise LicenseError("unknown document fields")
    lic = _license_from_payload(data.get("payload"))
    sig = data.get("signature")
    if not isinstance(sig, str):
        raise LicenseError("signature missing")
    try:
        signature = base64.b64decode(sig.encode("ascii"), validate=True)
    except (binascii.Error, UnicodeEncodeError) as exc:
        raise LicenseError("signature is not base64") from exc
    return LicenseDocument(lic, canonical_payload(data["payload"]), signature)


@dataclass(frozen=True)
class Verdict:
    valid: bool
    reason: str
    license: License | None = None


def verify_document(doc: LicenseDocument, verifier: SignatureVerifier, *, product_id: str, now: int,
                    last_seen: int | None = None, clock_skew: int = DEFAULT_CLOCK_SKEW,
                    allow_development: bool = False) -> Verdict:
    """Decide trust for one parsed document. Never raises for untrusted input."""
    lic = doc.license
    if lic.tier == "development" and not allow_development:
        return Verdict(False, "development_not_allowed", lic)
    if lic.key_id and getattr(verifier, "key_id", "") and lic.key_id != verifier.key_id:
        return Verdict(False, "unknown_key", lic)
    try:
        ok = bool(verifier.verify(doc.payload_bytes, doc.signature))
    except Exception:  # a verifier failing on hostile input is a rejection, not a crash
        ok = False
    if not ok:
        return Verdict(False, "bad_signature", lic)
    if not lic.covers_product(product_id):
        return Verdict(False, "other_product", lic)
    effective_now = max(now, last_seen or 0)
    if lic.issued_at > now + clock_skew:
        return Verdict(False, "not_yet_valid", lic)
    if lic.expires_at is not None and effective_now > lic.expires_at + clock_skew:
        return Verdict(False, "expired", lic)
    return Verdict(True, "valid", lic)


@dataclass
class Entitlements:
    """Single decision point for premium features of one product.

    ``premium_features`` lists feature ids that need a licence. Everything not
    listed is free and stays free. ``tier`` is ``free`` without a valid licence.
    """

    product_id: str
    premium_features: frozenset = frozenset()
    verdict: Verdict = field(default_factory=lambda: Verdict(False, "no_license"))
    allow_development: bool = False
    _listeners: list = field(default_factory=list, repr=False)

    def __post_init__(self):
        self.premium_features = frozenset(self.premium_features)
        bad = [f for f in self.premium_features if not _FEATURE.match(f)]
        if bad:
            raise ValueError(f"invalid feature ids: {bad}")

    @property
    def tier(self) -> str:
        return self.verdict.license.tier if self.verdict.valid and self.verdict.license else "free"

    def is_premium(self, feature_id: str) -> bool:
        return feature_id in self.premium_features

    def is_entitled(self, feature_id: str) -> bool:
        if feature_id not in self.premium_features:
            return True
        lic = self.verdict.license if self.verdict.valid else None
        if lic is None:
            return False
        return not lic.features or feature_id in lic.features

    def require(self, feature_id: str) -> None:
        if not self.is_entitled(feature_id):
            raise NotEntitled(feature_id, self.verdict.reason if not self.verdict.valid else "feature_not_in_license")

    def subscribe(self, callback: Callable[["Entitlements"], None]) -> Callable[[], None]:
        self._listeners.append(callback)
        return lambda: self._listeners.remove(callback) if callback in self._listeners else None

    def apply(self, verdict: Verdict) -> None:
        self.verdict = verdict
        for callback in list(self._listeners):
            callback(self)

    def load(self, raw, verifier: SignatureVerifier, *, now: int, last_seen: int | None = None,
             clock_skew: int = DEFAULT_CLOCK_SKEW) -> Verdict:
        """Parse and verify a document, apply the result and return it. Bad input gives a rejecting verdict."""
        try:
            doc = parse_document(raw)
        except LicenseError as exc:
            verdict = Verdict(False, f"malformed: {exc}")
        else:
            verdict = verify_document(doc, verifier, product_id=self.product_id, now=now, last_seen=last_seen,
                                      clock_skew=clock_skew, allow_development=self.allow_development)
        self.apply(verdict)
        return verdict

    def clear(self) -> None:
        self.apply(Verdict(False, "no_license"))


def feature_ids(values: Iterable[str]) -> frozenset:
    values = frozenset(values)
    bad = [v for v in values if not _FEATURE.match(v)]
    if bad:
        raise ValueError(f"invalid feature ids: {bad}")
    return values


__all__ = ["FORMAT", "VERSION", "TIERS", "PAID_TIERS", "DEFAULT_CLOCK_SKEW", "LicenseError", "NotEntitled",
           "SignatureVerifier", "RejectingVerifier", "License", "canonical_payload", "LicenseDocument",
           "parse_document", "Verdict", "verify_document", "Entitlements", "feature_ids"]
