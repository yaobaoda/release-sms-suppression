"""Opt-out aware SMS decisions for developer tooling."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Mapping


class InfraiError(RuntimeError):
    def __init__(self, error: Mapping[str, Any], status: int) -> None:
        self.error = dict(error)
        self.status = status
        super().__init__(str(self.error))


@dataclass(frozen=True)
class ReleaseEvent:
    release_id: str
    project: str
    phone: str
    text: str


@dataclass(frozen=True)
class SuppressionPolicy:
    opted_out_numbers: frozenset[str]
    suppressed_numbers: frozenset[str]

    def allows(self, phone: str) -> bool:
        return phone not in self.opted_out_numbers and phone not in self.suppressed_numbers


@dataclass(frozen=True)
class SendDecision:
    release_id: str
    phone: str
    status: str
    reason: str


def decide_release(event: ReleaseEvent, policy: SuppressionPolicy) -> SendDecision:
    if event.phone in policy.opted_out_numbers:
        return SendDecision(event.release_id, event.phone, "skipped", "developer opted out")
    if event.phone in policy.suppressed_numbers:
        return SendDecision(event.release_id, event.phone, "skipped", "number is suppressed")
    return SendDecision(event.release_id, event.phone, "ready", "eligible for delivery")


class InfraiSmsClient:
    """Small standard-library client for the one send boundary used here."""

    def __init__(self, api_key: str | None = None, opener: Any = urllib.request.urlopen) -> None:
        self.api_key = api_key or os.environ.get("INFRAI_API_KEY", "")
        self.opener = opener

    def send_batch(self, payload: Mapping[str, Any]) -> Mapping[str, Any]:
        if not self.api_key:
            raise ValueError("INFRAI_API_KEY is required")
        request = urllib.request.Request(
            "https://api.infrai.cc/v1/sms/batch/send",
            data=json.dumps(dict(payload)).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        for attempt in range(3):
            try:
                response = self.opener(request)
                status = getattr(response, "status", 200)
                envelope = json.loads(response.read().decode("utf-8"))
                if not envelope.get("ok"):
                    raise InfraiError(envelope.get("error", {}), status)
                return envelope.get("data", {})
            except urllib.error.HTTPError as error:
                body = json.loads(error.read().decode("utf-8"))
                if error.code != 429 or attempt == 2:
                    if not body.get("ok"):
                        raise InfraiError(body.get("error", {}), error.code) from error
                    raise
                retry_after = error.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
        raise RuntimeError("send attempt did not complete")


def infrai_sms_batch_send(client: InfraiSmsClient, payload: Mapping[str, Any]) -> Mapping[str, Any]:
    """Keep the call site named after the public capability."""
    return client.send_batch(payload)


def build_release_event(release_id: str, project: str, phone: str) -> ReleaseEvent:
    return ReleaseEvent(
        release_id=release_id,
        project=project,
        phone=phone,
        text=f"{project} release {release_id} is ready",
    )
