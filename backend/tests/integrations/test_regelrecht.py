import json
import stat
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from grip.integrations.regelrecht import (
    RuleEngineError,
    RuleEngineUnavailable,
    engine_available,
    evaluate,
)

LAW = "$id: test\n"


def _program(tmp_path: Path, body: str) -> str:
    path = tmp_path / "evaluate"
    path.write_text("#!/bin/sh\n" + body)
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return str(path)


def _receipt(outputs: str) -> str:
    return (
        '{"provenance":{"engine":"regelrecht","engine_version":"0.3.0",'
        '"schema_version":"v0.8.24","regulation_id":"mandaat","regulation_hash":"abc"},'
        '"results":{"outputs":' + outputs + "}}"
    )


def _prints(receipt: str) -> str:
    return "cat > /dev/null\ncat <<'EOF'\n" + receipt + "\nEOF\n"


def test_missing_binary_is_unavailable(tmp_path):
    with pytest.raises(RuleEngineUnavailable):
        evaluate(LAW, ["x"], {}, date(2026, 1, 1), binary=str(tmp_path / "nope"))
    assert not engine_available(str(tmp_path / "nope"))


def test_timeout_is_unavailable(tmp_path):
    binary = _program(tmp_path, "sleep 5\n")
    with pytest.raises(RuleEngineUnavailable):
        evaluate(LAW, ["x"], {}, date(2026, 1, 1), binary=binary, timeout=0.2)


def test_engine_error_is_rule_engine_error(tmp_path):
    binary = _program(tmp_path, 'echo \'{"error":"x"}\'\nexit 1\n')
    with pytest.raises(RuleEngineError, match="x") as excinfo:
        evaluate(LAW, ["x"], {}, date(2026, 1, 1), binary=binary)
    assert not isinstance(excinfo.value, RuleEngineUnavailable)


def test_garbage_output_is_rule_engine_error(tmp_path):
    binary = _program(tmp_path, "echo not json\n")
    with pytest.raises(RuleEngineError):
        evaluate(LAW, ["x"], {}, date(2026, 1, 1), binary=binary)


def test_amounts_are_decimal(tmp_path):
    binary = _program(tmp_path, _prints(_receipt('{"max":1.5,"ok":true}')))
    result = evaluate(LAW, ["max", "ok"], {}, date(2026, 1, 1), binary=binary)
    assert result.outputs["max"] == Decimal("1.5")
    assert isinstance(result.outputs["max"], Decimal)
    assert result.outputs["ok"] is True
    assert result.law_id == "mandaat"
    assert result.article is None
    assert result.engine_version == "0.3.0"
    assert result.regulation_hash == "abc"
    assert result.receipt["provenance"]["schema_version"] == "v0.8.24"


def test_request_is_sent_on_stdin(tmp_path):
    seen = tmp_path / "seen.json"
    binary = _program(
        tmp_path, f"cat > {seen}\ncat <<'EOF'\n" + _receipt("{}") + "\nEOF\n"
    )
    evaluate(LAW, ["a"], {"bedrag": 1500}, date(2026, 3, 4), binary=binary)
    assert json.loads(seen.read_text()) == {
        "law_yaml": LAW,
        "output_names": ["a"],
        "params": {"bedrag": 1500},
        "date": "2026-03-04",
        "extra_laws": [],
    }


def test_extra_laws_are_sent_beside_the_law(tmp_path):
    seen = tmp_path / "seen.json"
    binary = _program(
        tmp_path, f"cat > {seen}\ncat <<'EOF'\n" + _receipt("{}") + "\nEOF\n"
    )
    other = "$id: other\n"
    evaluate(LAW, ["a"], {}, date(2026, 3, 4), extra_laws=(other,), binary=binary)
    assert json.loads(seen.read_text())["extra_laws"] == [other]


@pytest.mark.parametrize(
    "hash_field", ['"regulation_hash":null,', ""], ids=["null", "absent"]
)
def test_missing_regulation_hash_is_none(tmp_path, hash_field):
    receipt = (
        '{"provenance":{"engine_version":"0.3.0",'
        + hash_field
        + '"regulation_id":"mandaat"},"results":{"outputs":{}}}'
    )
    binary = _program(tmp_path, _prints(receipt))
    result = evaluate(LAW, ["x"], {}, date(2026, 1, 1), binary=binary)
    assert result.regulation_hash is None
