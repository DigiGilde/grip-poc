"""Adapter for the RegelRecht ``evaluate`` program (receipt envelope, RFC-013)."""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from grip.core.config import get_settings


class RuleEngineError(Exception):
    """The engine ran but refused the request or answered unreadably."""


class RuleEngineUnavailable(RuleEngineError):  # noqa: N818
    """The engine could not be run, or did not answer in time."""


@dataclass(frozen=True)
class Evaluation:
    outputs: Mapping[str, Any]
    law_id: str
    article: str | None
    engine_version: str
    regulation_hash: str | None
    receipt: Mapping[str, Any]


def _resolve(binary: str | None) -> str:
    return binary if binary is not None else get_settings().REGELRECHT_EVALUATE


def engine_available(binary: str | None = None) -> bool:
    path = _resolve(binary)
    return bool(path) and Path(path).is_file() and os.access(path, os.X_OK)


def evaluate(
    law_yaml: str,
    outputs: Sequence[str],
    params: Mapping[str, Any],
    on: date,
    *,
    extra_laws: Sequence[str] = (),
    binary: str | None = None,
    timeout: float = 5.0,
) -> Evaluation:
    path = _resolve(binary)
    if not path:
        raise RuleEngineUnavailable("REGELRECHT_EVALUATE is not set")
    request = json.dumps(
        {
            "law_yaml": law_yaml,
            "output_names": list(outputs),
            "params": dict(params),
            "date": on.isoformat(),
            "extra_laws": list(extra_laws),
        }
    )
    try:
        completed = subprocess.run(  # noqa: S603 - the configured engine, no shell
            [path, "--receipt"],
            input=request.encode(),
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuleEngineUnavailable(f"the rule engine could not run: {exc}") from exc

    try:
        body = json.loads(completed.stdout, parse_float=Decimal)
    except ValueError as exc:
        raise RuleEngineError(
            f"the rule engine gave unreadable output (exit {completed.returncode})"
        ) from exc
    if completed.returncode != 0:
        message = body.get("error") if isinstance(body, dict) else None
        raise RuleEngineError(
            message or f"the rule engine failed (exit {completed.returncode})"
        )
    try:
        provenance = body["provenance"]
        return Evaluation(
            outputs=body["results"]["outputs"],
            law_id=provenance["regulation_id"],
            article=None,
            engine_version=provenance["engine_version"],
            regulation_hash=provenance.get("regulation_hash"),
            receipt=body,
        )
    except (KeyError, TypeError) as exc:
        raise RuleEngineError(
            "the rule engine receipt has an unexpected shape"
        ) from exc
