import json
import os
import tomllib
from datetime import date
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft7Validator

from grip.core.config import get_settings
from grip.integrations.regelrecht import evaluate
from grip.mandates import regulations

REGULATION = "mandaatbesluit_bzk_2025"
BACKEND = Path(__file__).resolve().parents[2]
# A day on which each version is the one in force.
IN_FORCE = {date(2025, 7, 1): date(2025, 10, 1), date(2026, 2, 23): date(2026, 3, 1)}

OUTPUTS = [
    "mandaat_uit_besluit",
    "maximum_uit_besluit",
    "keten_toegestaan",
    "maximum_via_keten",
    "bedrag_binnen_mandaat",
    "medeondertekening_vereist",
    "aantal_medeondertekenaars",
    "medeondertekenaar_functies",
    "maximumbedragen_bijlage",
]


def _schema() -> dict | None:
    commit = tomllib.loads((BACKEND / "regelrecht.toml").read_text())["commit"]
    pinned = BACKEND / ".regelrecht" / commit / "src"
    source = os.environ.get("REGELRECHT_SRC") or pinned
    path = Path(source) / "schema/v0.8.24/schema.json"
    return json.loads(path.read_text()) if path.is_file() else None


def _versions():
    found = regulations.versions(REGULATION)
    assert [v.valid_from for v in found] == list(IN_FORCE)
    return found


def _documents():
    return [(v, yaml.safe_load(v.yaml)) for v in _versions()]


def _article(document: dict, number: str) -> dict:
    return next(a for a in document["articles"] if a["number"] == number)


def _definition(document: dict, number: str, name: str):
    found = _article(document, number)["machine_readable"]["definitions"][name]
    return found["value"] if isinstance(found, dict) and "value" in found else found


def _annex(document: dict) -> list[dict]:
    return _definition(document, "B1", "tabel")


def link(position, function, part="odi", **flags):
    return {
        "positie": position,
        "functie": function,
        "organisatieonderdeel": part,
        "maximum_in_besluit": flags.get("maximum"),
        "mag_verder_ondermandateren": flags.get("may_pass_on", True),
        "rechtstreeks_ondergeschikt": flags.get("direct_report", True),
        "instemming_vastgelegd": flags.get("consent", True),
    }


def ask(version, *, functie, organisatieonderdeel, keten, bedrag, soort="overig"):
    params = {
        "handeling": "offerte_aanvaarden",
        "functie": functie,
        "organisatieonderdeel": organisatieonderdeel,
        "soort_verplichting": soort,
        "bedrag": bedrag,
        "keten": keten,
    }
    return evaluate(version.yaml, OUTPUTS, params, IN_FORCE[version.valid_from]).outputs


ODI_TEAMLEIDER = [
    link(0, "directeur"),
    link(1, "manager organisatie-eenheid"),
    link(2, "teamleider"),
]
KERN = "bzk kerndepartement en abd"
SG = [link(0, "secretaris-generaal", KERN)]


def test_both_versions_are_there():
    found = _versions()
    assert {v.layer for v in found} == {"ministeriele_regeling"}
    for version, document in _documents():
        assert document["$id"] == REGULATION
        assert document["valid_from"] == version.valid_from.isoformat()
        assert document["regulatory_layer"] == "MINISTERIELE_REGELING"
        assert document["bwb_id"] == "BWBR0051453"
        laws = {(b["law_id"], b["article"]) for b in document["legal_basis"]}
        assert laws == {
            ("algemene_wet_bestuursrecht", "10:3"),
            ("algemene_wet_bestuursrecht", "10:9"),
            ("algemene_wet_bestuursrecht", "10:12"),
        }


def test_no_dashes_in_the_files():
    for version in _versions():
        assert chr(0x2013) not in version.yaml
        assert chr(0x2014) not in version.yaml


def test_the_annex_has_one_normalised_row_per_function():
    for _, document in _documents():
        rows = _annex(document)
        keys = [(r["organisatieonderdeel"], r["functie"]) for r in rows]
        assert len(keys) == len(set(keys))
        for part, function in keys:
            assert part == part.strip().lower()
            assert function == function.strip().lower()
        assert all(isinstance(r["maximum"], int) and r["maximum"] > 0 for r in rows)


def test_the_versions_differ_where_24207_changed_the_annex():
    (_, old), (_, new) = _documents()

    def table(document):
        return {
            (r["organisatieonderdeel"], r["functie"]): r["maximum"]
            for r in _annex(document)
        }

    old_rows, new_rows = table(old), table(new)
    assert old_rows[("ssc-ict", "chief operations officer (coo)")] == 250_000_000
    assert new_rows[("ssc-ict", "chief operations officer (coo)")] == 500_000_000
    added = set(new_rows) - set(old_rows)
    assert added == {
        ("rvig", "afdelingsmanager"),
        ("dienst van de huurcommissie", "directeur"),
        ("dienst van de huurcommissie", "plaatsvervangend directeur"),
        ("dienst van de huurcommissie", "strategisch manager"),
        ("dienst van de huurcommissie", "teammanager"),
        ("dienst van de huurcommissie", "managementondersteuner"),
    }
    assert set(old_rows) <= set(new_rows)
    assert old_rows[("odi", "teamleider")] == new_rows[("odi", "teamleider")]


def test_the_grip_mandaat_block_follows_the_articles():
    for _, document in _documents():
        block = document["grip_mandaat"]
        annex = {
            (r["organisatieonderdeel"], r["functie"]): r["maximum"]
            for r in _annex(document)
        }
        holders = _definition(document, "1.1", "mandaathouders")
        expected = {(None, "secretaris-generaal"): None} | {
            (h["organisatieonderdeel"], h["functie"]): annex[
                (h["organisatieonderdeel"], h["functie"])
            ]
            for h in holders
        }
        stated = {
            (m["mandataris"]["organisation_part"], m["mandataris"]["function"]): m[
                "maximum"
            ]
            for m in block["mandatarissen"]
        }
        assert stated == expected
        assert all(m["submandate_allowed"] for m in block["mandatarissen"])
        assert block["ondermandaat"]["max_schakels"] == 3
        assert block["ondermandaat"]["zelfde_onderdeel_behalve_bij"] == _definition(
            document, "7.7", "ressort_over_onderdelen"
        )
        consent = block["ondermandaat"]["instemming"]
        assert consent["eerste_ondermandaat_boven"] == _definition(
            document, "7.7", "grens_instemming"
        )
        assert consent["verder_ondermandaat_altijd_bij_artikel"] == _definition(
            document, "7.7", "artikelen_instemming_verder"
        )

        assert block["samen_met"] == [
            {
                "functie": "secretaris-generaal",
                "soort_verplichting": "ict",
                "boven": _definition(document, "3.3", "drempel_ict"),
                "aantal": 1,
                "uit": _definition(document, "3.3", "medeondertekenaars_ict"),
            }
        ]


def test_versions_match_the_schema():
    schema = _schema()
    if schema is None:
        message = "the RegelRecht source with the schema is not checked out"
        if get_settings().REGELRECHT_REQUIRED:
            pytest.fail(message, pytrace=False)
        pytest.skip(message)
    validator = Draft7Validator(schema)
    for version, document in _documents():
        errors = [e.message for e in validator.iter_errors(document)]
        assert errors == [], (version.valid_from, errors)


@pytest.mark.needs_regelrecht
def test_bzk_decree_validates_and_answers():
    for version in _versions():
        team = ask(
            version,
            functie="teamleider",
            organisatieonderdeel="odi",
            keten=ODI_TEAMLEIDER,
            bedrag=1_500_000,
        )
        assert team["keten_toegestaan"] is True
        assert team["maximum_via_keten"] == 1_500_000
        assert team["bedrag_binnen_mandaat"] is True
        over = ask(
            version,
            functie="teamleider",
            organisatieonderdeel="odi",
            keten=ODI_TEAMLEIDER,
            bedrag=1_500_001,
        )
        assert over["bedrag_binnen_mandaat"] is False

        sg = {"functie": "secretaris-generaal", "keten": SG, "soort": "ict"}
        part = "bzk kerndepartement en abd"
        above = ask(version, organisatieonderdeel=part, bedrag=1_000_000_001, **sg)
        assert above["medeondertekening_vereist"] is True
        assert above["aantal_medeondertekenaars"] == 1
        assert sorted(above["medeondertekenaar_functies"]) == [
            "directeur-generaal",
            "plaatsvervangend secretaris-generaal",
        ]
        assert above["mandaat_uit_besluit"] is True
        assert above["maximum_uit_besluit"] is None
        assert above["maximum_via_keten"] is None
        assert above["bedrag_binnen_mandaat"] is True
        at = ask(version, organisatieonderdeel=part, bedrag=1_000_000_000, **sg)
        assert at["medeondertekening_vereist"] is False
        assert at["aantal_medeondertekenaars"] == 0
        assert at["medeondertekenaar_functies"] == []


@pytest.mark.needs_regelrecht
def test_the_annex_comes_out_as_the_table():
    for version, document in _documents():
        out = ask(
            version,
            functie="directeur",
            organisatieonderdeel="odi",
            keten=[link(0, "directeur")],
            bedrag=1,
        )
        assert out["maximumbedragen_bijlage"] == _annex(document)
        assert out["mandaat_uit_besluit"] is True
        assert out["maximum_uit_besluit"] == 500_000_000


@pytest.mark.needs_regelrecht
@pytest.mark.parametrize(
    ("keten", "allowed", "maximum"),
    [
        # A fourth link: 7.7 lid 3 allows one further link only.
        ([*ODI_TEAMLEIDER, link(3, "teamleider")], False, 0),
        # The first sub-mandate did not allow passing it on.
        (
            [
                link(0, "directeur"),
                link(1, "manager organisatie-eenheid", may_pass_on=False),
                link(2, "afdelingshoofd"),
            ],
            False,
            0,
        ),
        # The second sub-mandate goes to someone who is not a direct report.
        (
            [
                link(0, "directeur"),
                link(1, "manager organisatie-eenheid"),
                link(2, "afdelingshoofd", direct_report=False),
            ],
            False,
            0,
        ),
        # A function that Bijlage 1 does not name for ODI.
        ([link(0, "directeur"), link(1, "productmanager")], False, 0),
        # Position 0 needs mandate from the decree itself.
        ([link(0, "manager organisatie-eenheid")], False, 0),
        # A sub-mandate never reaches above its giver: the lowest wins.
        (
            [
                link(0, "directeur"),
                link(1, "manager organisatie-eenheid", maximum=2_000_000),
                link(2, "afdelingshoofd"),
            ],
            True,
            2_000_000,
        ),
        # Above EUR 50.000 the grant needs consent (7.8 lid 1 and 3).
        (
            [link(0, "directeur"), link(1, "afdelingshoofd", consent=False)],
            True,
            3_000_000,
        ),
        (
            [
                link(0, "directeur"),
                link(1, "manager organisatie-eenheid", consent=False),
            ],
            False,
            0,
        ),
        (
            [
                link(0, "directeur"),
                link(
                    1, "manager organisatie-eenheid", maximum=5_000_000, consent=False
                ),
            ],
            True,
            5_000_000,
        ),
        ([], False, 0),
        # 3.5: the secretaris-generaal grants after advice, without overeenstemming.
        (
            [
                link(0, "secretaris-generaal", KERN),
                link(1, "directeur-generaal", KERN, consent=False),
            ],
            True,
            1_000_000_000,
        ),
        # 7.8 lid 2: under a directeur the second sub-mandate always needs consent.
        (
            [
                link(0, "directeur"),
                link(1, "manager organisatie-eenheid"),
                link(2, "afdelingshoofd", consent=False),
            ],
            False,
            0,
        ),
        # Under a directeur-generaal the decree sets no such rule.
        (
            [
                link(0, "directeur-generaal", KERN),
                link(1, "directeur", KERN),
                link(2, "afdelingshoofd", KERN, consent=False),
            ],
            True,
            5_000_000,
        ),
        # 7.7 lid 1: a directeur grants only within his own part.
        ([link(0, "directeur"), link(1, "afdelingshoofd", KERN)], False, 0),
        # The ressort of a directeur-generaal spans parts.
        (
            [
                link(0, "directeur-generaal", KERN),
                link(1, "manager organisatie-eenheid"),
            ],
            True,
            50_000_000,
        ),
    ],
)
def test_chains(keten, allowed, maximum):
    for version in _versions():
        out = ask(
            version,
            functie=keten[-1]["functie"] if keten else "teamleider",
            organisatieonderdeel="odi",
            keten=keten,
            bedrag=1,
        )
        assert out["keten_toegestaan"] is allowed
        assert out["maximum_via_keten"] == maximum
        assert out["bedrag_binnen_mandaat"] is allowed


SUBSTITUTION = ["vervangende_functies", "vervangingsartikel"]


def test_the_substitution_articles_are_there():
    _, newest = _documents()[-1]
    for number in ("3.6", "4.7", "5.10", "6.7", "7.10"):
        article = _article(newest, number)
        assert "afwezigheid" in article["text"]
        assert article["url"].endswith(f"#Artikel{number}")
        assert "machine_readable" in article


@pytest.mark.needs_regelrecht
@pytest.mark.parametrize(
    ("functie", "part", "functions", "article"),
    [
        ("directeur", "odi", ["plaatsvervangend directeur", "leidinggevende"], "7.10"),
        (
            "secretaris-generaal",
            KERN,
            ["plaatsvervangend secretaris-generaal"],
            "3.6",
        ),
        (
            "plaatsvervangend secretaris-generaal",
            KERN,
            [
                "clusterdirecteur mensen & middelen",
                "clusterdirecteur bestuursondersteuning",
            ],
            "4.7",
        ),
        (
            "directeur-generaal",
            "aivd",
            ["plaatsvervangend directeur-generaal", "secretaris-generaal"],
            "5.10",
        ),
        (
            "algemeen directeur",
            "logius",
            ["plaatsvervangend algemeen directeur", "secretaris-generaal"],
            "6.7",
        ),
        ("algemeen directeur", "ncg", ["plaatsvervangend algemeen directeur"], "6.7"),
        ("teamleider", "odi", [], None),
    ],
)
def test_substitution_from_the_decree(functie, part, functions, article):
    newest = _versions()[-1]
    out = evaluate(
        newest.yaml,
        SUBSTITUTION,
        {"functie": functie, "organisatieonderdeel": part},
        IN_FORCE[newest.valid_from],
    ).outputs
    assert out["vervangende_functies"] == functions
    assert out["vervangingsartikel"] == article


@pytest.mark.needs_regelrecht
def test_every_substitute_title_is_listed():
    newest = _versions()[-1]
    day = IN_FORCE[newest.valid_from]
    named = set()
    for functie, part in [
        ("secretaris-generaal", KERN),
        ("plaatsvervangend secretaris-generaal", KERN),
        ("directeur-generaal", KERN),
        ("algemeen directeur", "logius"),
        ("directeur", "odi"),
    ]:
        out = evaluate(
            newest.yaml,
            SUBSTITUTION,
            {"functie": functie, "organisatieonderdeel": part},
            day,
        ).outputs
        named |= set(out["vervangende_functies"]) - {"leidinggevende"}
    listed = evaluate(
        newest.yaml,
        ["vervangende_functies_in_besluit"],
        {"functie": "", "organisatieonderdeel": "odi"},
        day,
    ).outputs["vervangende_functies_in_besluit"]
    assert set(listed) == named
    assert len(listed) == len(named)
