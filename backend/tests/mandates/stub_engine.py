"""A stand-in for the engine that answers the output contract of a mandate decree.

`maxima` maps a function to its maximum from the decree (None: no maximum);
a function in it has mandate from the decree in every part. A link from
position 1 counts with its own maximum, or else the one in `maxima`.
`substitutes` maps a function to who replaces it during an absence, in
order, and the article that says so.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from grip.integrations import regelrecht


def _chain(maxima: Mapping[str, int | None], keten: list[dict[str, Any]]):
    allowed = (
        bool(keten)
        and [link["positie"] for link in keten] == list(range(len(keten)))
        and keten[0]["functie"] in maxima
        and len(keten) <= 3
    )
    if not allowed:
        return False, 0
    limits = [
        link["maximum_in_besluit"]
        if link["maximum_in_besluit"] is not None
        else maxima.get(link["functie"])
        for link in keten
    ]
    found = [limit for limit in limits if limit is not None]
    return True, (min(found) if found else None)


def contract_engine(
    maxima: Mapping[str, int | None],
    *,
    seen: list[tuple[str, dict[str, Any]]] | None = None,
    engine_version: str = "test-engine",
    substitutes: Mapping[str, tuple[list[str], str]] | None = None,
):
    def evaluate(law_yaml, outputs, params, on, **_):
        if seen is not None:
            seen.append((tuple(outputs), dict(params)))
        functie = params.get("functie")
        answers: dict[str, Any] = {
            "mandaat_uit_besluit": functie in maxima,
            "maximum_uit_besluit": maxima.get(functie, 0),
            "medeondertekening_vereist": False,
            "aantal_medeondertekenaars": 0,
            "medeondertekenaar_functies": [],
            "maximumbedragen_bijlage": [],
        }
        functions, article = (substitutes or {}).get(functie, ([], None))
        answers["vervangende_functies"] = list(functions)
        answers["vervangingsartikel"] = article
        answers["vervangende_functies_in_besluit"] = sorted(
            {
                function
                for names, _ in (substitutes or {}).values()
                for function in names
                if function != "leidinggevende"
            }
        )
        if "keten" in params:
            allowed, maximum = _chain(maxima, params["keten"])
            answers["keten_toegestaan"] = allowed
            answers["maximum_via_keten"] = maximum
            answers["bedrag_binnen_mandaat"] = allowed and (
                maximum is None or params["bedrag"] <= maximum
            )
        return regelrecht.Evaluation(
            outputs={name: answers[name] for name in outputs},
            law_id="stub",
            article=None,
            engine_version=engine_version,
            regulation_hash=None,
            receipt={"results": {"outputs": {n: answers[n] for n in outputs}}},
        )

    return evaluate
