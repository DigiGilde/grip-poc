import json
import os
import subprocess
import tomllib
from datetime import date
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft7Validator

from grip.core.config import get_settings
from grip.mandates import regulations

EZK = "besluit_mandaat_volmacht_machtiging_ezk"
DG_ED = "ondermandaatbesluit_dg_economie_en_digitalisering_2026"
DIGITAL = "tijdelijk_besluit_digitale_zaken_ezk_2026"
BZK = "mandaatbesluit_bzk_2025"
BACKEND = Path(__file__).resolve().parents[2]

VERSIONS = {
    EZK: [date(2025, 8, 1), date(2026, 2, 2), date(2026, 2, 23), date(2026, 7, 8)],
    DG_ED: [date(2025, 8, 1)],
    DIGITAL: [date(2026, 2, 23)],
}
LAYERS = {
    EZK: "ministeriele_regeling",
    DG_ED: "beleidsregel",
    DIGITAL: "beleidsregel",
}

ED = "dg economie en digitalisering"
DSO = "dg digitale samenleving en overheid"
KERN = "bzk kerndepartement en abd"
IV = "directie informatievoorziening"
PRODUCTIVITY = "secretariaat van de productiviteitsraad"
LEADERSHIP = "algemene leiding"
UNKNOWN = "onbekend onderdeel"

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
# A day on which the version of 23 February 2026 of every decree is in force.
NOW = date(2026, 3, 1)
LATER = date(2026, 8, 1)


class EngineRefusedError(Exception):
    pass


def _schema() -> dict | None:
    commit = tomllib.loads((BACKEND / "regelrecht.toml").read_text())["commit"]
    pinned = BACKEND / ".regelrecht" / commit / "src"
    source = os.environ.get("REGELRECHT_SRC") or pinned
    path = Path(source) / "schema/v0.8.24/schema.json"
    return json.loads(path.read_text()) if path.is_file() else None


def _versions(regulation_id):
    found = regulations.versions(regulation_id)
    assert [v.valid_from for v in found] == VERSIONS[regulation_id]
    return found


def _documents(regulation_id):
    return [(v, yaml.safe_load(v.yaml)) for v in _versions(regulation_id)]


def _in_force(regulation_id, on):
    candidates = [v for v in regulations.versions(regulation_id) if v.valid_from <= on]
    return candidates[-1] if candidates else None


def _article(document: dict, number: str) -> dict:
    return next(a for a in document["articles"] if a["number"] == number)


def _definition(document: dict, number: str, name: str):
    found = _article(document, number)["machine_readable"]["definitions"][name]
    return found["value"] if isinstance(found, dict) and "value" in found else found


def evaluate(law_yaml, outputs, params, on, extra_laws):
    """The engine with the other regulations in force beside the main one, as
    grip passes them in `extra_laws`."""
    request = {
        "law_yaml": law_yaml,
        "output_names": list(outputs),
        "params": params,
        "date": on.isoformat(),
        "extra_laws": list(extra_laws),
    }
    completed = subprocess.run(
        [get_settings().REGELRECHT_EVALUATE],
        input=json.dumps(request).encode(),
        capture_output=True,
        timeout=20,
        check=False,
    )
    body = json.loads(completed.stdout)
    if completed.returncode != 0:
        raise EngineRefusedError(body.get("error"))
    return body["outputs"]


def ask(
    on=NOW,
    *,
    regulation=EZK,
    extra=(DG_ED, DIGITAL, BZK),
    outputs=OUTPUTS,
    functie="directeur",
    organisatieonderdeel=ED,
    keten=(),
    bedrag=1,
    soort="overig",
):
    params = {
        "handeling": "offerte_aanvaarden",
        "functie": functie,
        "organisatieonderdeel": organisatieonderdeel,
        "soort_verplichting": soort,
        "bedrag": bedrag,
        "keten": list(keten),
    }
    laws = [_in_force(r, on) for r in extra]
    return evaluate(
        _in_force(regulation, on).yaml,
        outputs,
        params,
        on,
        [law.yaml for law in laws if law is not None],
    )


def link(position, function, part=ED, **flags):
    return {
        "positie": position,
        "functie": function,
        "organisatieonderdeel": part,
        "maximum_in_besluit": flags.get("maximum"),
        "mag_verder_ondermandateren": flags.get("may_pass_on", False),
        "rechtstreeks_ondergeschikt": flags.get("direct_report", True),
        "instemming_vastgelegd": flags.get("consent", False),
    }


DG = link(0, "directeur-generaal", may_pass_on=True)
ED_DIRECTEUR = [DG, link(1, "directeur")]
DSO_DG = link(0, "directeur-generaal", DSO, may_pass_on=True)


def _bzk_core_rows(on):
    document = yaml.safe_load(_in_force(BZK, on).yaml)
    return [
        {"organisatieonderdeel": DSO, "functie": r["functie"], "maximum": r["maximum"]}
        for r in _definition(document, "B1", "tabel")
        if r["organisatieonderdeel"] == KERN
    ]


ED_ROWS = [
    {"organisatieonderdeel": ED, "functie": "directeur", "maximum": 200_000_000},
    {
        "organisatieonderdeel": ED,
        "functie": "mt-lid van een directie",
        "maximum": 10_000_000,
    },
    {"organisatieonderdeel": ED, "functie": "hoofd stafbureau", "maximum": 3_000_000},
]


def test_the_versions_are_there():
    for regulation_id in VERSIONS:
        found = _versions(regulation_id)
        assert {v.layer for v in found} == {LAYERS[regulation_id]}
        for version, document in _documents(regulation_id):
            assert document["$id"] == regulation_id
            assert document["valid_from"] == version.valid_from.isoformat()
            assert document["regulatory_layer"] == LAYERS[regulation_id].upper()
            laws = {(b["law_id"], b["article"]) for b in document["legal_basis"]}
            assert ("algemene_wet_bestuursrecht", "10:9") in laws
    for _, document in _documents(EZK):
        assert document["bwb_id"] == "BWBR0052019"
        assert document["stcrt_id"] == "stcrt-2025-40897"
    ((_, ed),) = _documents(DG_ED)
    assert ed["stcrt_id"] == "stcrt-2026-35850"
    assert "bwb_id" not in ed
    ((_, digital),) = _documents(DIGITAL)
    assert digital["stcrt_id"] == "stcrt-2026-24099"
    assert "bwb_id" not in digital


def test_no_dashes_in_the_files():
    for regulation_id in VERSIONS:
        for version in _versions(regulation_id):
            assert chr(0x2013) not in version.yaml
            assert chr(0x2014) not in version.yaml


def test_the_heads_of_service_follow_article_1():
    tables = [
        _definition(document, "1", "hoofden_van_dienst")
        for _, document in _documents(EZK)
    ]
    for rows in tables:
        keys = [(r["organisatieonderdeel"], r["functie"]) for r in rows]
        assert len(keys) == len(set(keys))
        for part, function in keys:
            assert part == part.strip().lower()
            assert function == function.strip().lower()
        assert (ED, "directeur-generaal") in keys
        assert DSO not in {part for part, _ in keys}
    base, february, renamed, july = (
        {(r["organisatieonderdeel"], r["functie"]) for r in t} for t in tables
    )
    assert len(base) == 19
    # Stcrt. 2026, 24094, onderdeel A, retroactive to 2 February 2026.
    assert february - base == {
        (PRODUCTIVITY, "secretaris-directeur"),
        (
            "secretariaat van de wetenschappelijke klimaatraad en de raad voor energie",
            "secretaris-directeur",
        ),
    }
    assert base - february == {
        ("secretariaat van de wetenschappelijke klimaatraad", "secretaris-directeur")
    }
    assert renamed == february
    assert july == february


def test_the_version_of_8_july_2026_changes_text_and_adds_substitution():
    # Stcrt. 2026, 24094, onderdelen C and E, from the day after publication.
    # Artikel 16 is executable from this version on.
    *_, (_, february), (july_version, july) = _documents(EZK)
    assert july_version.valid_from == date(2026, 7, 8)
    lid_6 = "6. Aan de directeur-generaal Bedrijfsleven en Innovatie"
    assert lid_6 in _article(february, "6")["text"]
    assert lid_6 not in _article(july, "6")["text"]
    assert "onderdelen f en g." in _article(february, "13")["text"]
    assert "onderdelen i en j." in _article(july, "13")["text"]
    assert [a["number"] for a in july["articles"]] == [
        a["number"] for a in february["articles"]
    ]
    for old, new in zip(february["articles"], july["articles"], strict=True):
        if old["number"] == "16":
            assert "machine_readable" not in old
            assert "machine_readable" in new
            continue
        assert old.get("machine_readable") == new.get("machine_readable")
    assert july["grip_mandaat"] == february["grip_mandaat"]
    assert july["name"] == february["name"]


def test_the_grip_mandaat_blocks_follow_the_articles():
    for version, document in _documents(EZK):
        block = document["grip_mandaat"]
        heads = _definition(document, "1", "hoofden_van_dienst")
        expected = {
            (LEADERSHIP, "secretaris-generaal"),
            (LEADERSHIP, "plaatsvervangend secretaris-generaal"),
        } | {(h["organisatieonderdeel"], h["functie"]) for h in heads}
        stated = {
            (m["mandataris"]["organisation_part"], m["mandataris"]["function"])
            for m in block["mandatarissen"]
        }
        assert stated == expected
        assert all(m["maximum"] is None for m in block["mandatarissen"])
        assert block["ondermandaat"]["max_schakels"] == 2
        assert block["ondermandaat"]["verder_ondermandaat"] is False
        sources = {
            i["source"]["regulation"]
            for i in _article(document, "14")["machine_readable"]["execution"]["input"]
            if "regulation" in i.get("source", {})
        }
        assert set(block["ondermandaat"]["ondermandaatbesluiten"]) <= sources
        assert block["samen_met"] == []
        if version.valid_from >= date(2026, 2, 23):
            assert block["tijdelijk"] == [
                {"organisation_part": DSO, "regeling": DIGITAL}
            ]
            assert DIGITAL in sources
        else:
            assert "tijdelijk" not in block
            assert DIGITAL not in sources

    ((_, ed),) = _documents(DG_ED)
    block = ed["grip_mandaat"]
    assert block["grondslag"] == {"regeling": EZK, "artikel": "14"}
    assert [
        {
            "organisatieonderdeel": m["mandataris"]["organisation_part"],
            "functie": m["mandataris"]["function"],
            "maximum": m["maximum"],
        }
        for m in block["mandatarissen"]
    ] == ED_ROWS
    assert not any(m["submandate_allowed"] for m in block["mandatarissen"])

    ((_, digital),) = _documents(DIGITAL)
    block = digital["grip_mandaat"]
    assert block["mandatarissen"] == [
        {
            "mandataris": {
                "function": _definition(digital, "1", "directeur_generaal"),
                "organisation_part": _definition(
                    digital, "1", "onderdeel_digitale_zaken"
                ),
            },
            "artikel": "1",
            "maximum_uit": {
                "regeling": BZK,
                "organisation_part": _definition(
                    digital, "1", "organisatieonderdeel_bij_bzk"
                ),
            },
            "submandate_allowed": True,
        }
    ]
    assert block["ondermandaat"] == {"volgens": BZK}
    assert block["samen_met"] == []


def test_versions_match_the_schema():
    schema = _schema()
    if schema is None:
        message = "the RegelRecht source with the schema is not checked out"
        if get_settings().REGELRECHT_REQUIRED:
            pytest.fail(message, pytrace=False)
        pytest.skip(message)
    validator = Draft7Validator(schema)
    for regulation_id in VERSIONS:
        for version, document in _documents(regulation_id):
            errors = [e.message for e in validator.iter_errors(document)]
            assert errors == [], (regulation_id, version.valid_from, errors)


@pytest.mark.needs_regelrecht
def test_ezk_decrees_answer():
    sg = ask(
        functie="secretaris-generaal",
        organisatieonderdeel=LEADERSHIP,
        keten=[link(0, "secretaris-generaal", LEADERSHIP)],
        bedrag=1_000_000_000_000,
    )
    assert sg["mandaat_uit_besluit"] is True
    assert sg["maximum_uit_besluit"] is None
    assert sg["keten_toegestaan"] is True
    assert sg["maximum_via_keten"] is None
    assert sg["bedrag_binnen_mandaat"] is True

    at = ask(keten=ED_DIRECTEUR, bedrag=200_000_000)
    assert at["mandaat_uit_besluit"] is False
    assert at["maximum_uit_besluit"] == 0
    assert at["keten_toegestaan"] is True
    assert at["maximum_via_keten"] == 200_000_000
    assert at["bedrag_binnen_mandaat"] is True
    above = ask(keten=ED_DIRECTEUR, bedrag=200_000_001)
    assert above["keten_toegestaan"] is True
    assert above["bedrag_binnen_mandaat"] is False

    third = ask(
        functie="mt-lid van een directie",
        keten=[*ED_DIRECTEUR, link(2, "mt-lid van een directie")],
    )
    assert third["keten_toegestaan"] is False
    assert third["maximum_via_keten"] == 0
    assert third["bedrag_binnen_mandaat"] is False

    dso = ask(
        organisatieonderdeel=DSO,
        keten=[DSO_DG, link(1, "directeur", DSO, consent=True)],
        bedrag=200_000_000,
    )
    assert dso["keten_toegestaan"] is True
    assert dso["maximum_via_keten"] == 200_000_000
    assert dso["bedrag_binnen_mandaat"] is True
    for out in (sg, at, third, dso):
        assert out["medeondertekening_vereist"] is False
        assert out["aantal_medeondertekenaars"] == 0
        assert out["medeondertekenaar_functies"] == []


@pytest.mark.needs_regelrecht
@pytest.mark.parametrize(
    ("on", "functie", "part", "mandate", "maximum"),
    [
        (date(2025, 10, 1), "secretaris-generaal", LEADERSHIP, True, None),
        (LATER, "plaatsvervangend secretaris-generaal", LEADERSHIP, True, None),
        # Artikel 4, eerste lid, onder e, and 6, eerste lid: not in the part of a
        # hoofd van dienst.
        (date(2025, 10, 1), "secretaris-generaal", ED, False, 0),
        (NOW, "secretaris-generaal", ED, False, 0),
        (NOW, "plaatsvervangend secretaris-generaal", ED, False, 0),
        (date(2025, 10, 1), "plaatsvervangend secretaris-generaal", IV, False, 0),
        # The tijdelijke besluit names the SG and pSG of BZK, not those of EZK.
        (NOW, "secretaris-generaal", DSO, False, 0),
        (NOW, "plaatsvervangend secretaris-generaal", DSO, False, 0),
        # A part the decree does not know gives no mandate.
        (NOW, "secretaris-generaal", UNKNOWN, False, 0),
        (date(2025, 10, 1), "secretaris-generaal", UNKNOWN, False, 0),
        (NOW, "directeur-generaal", UNKNOWN, False, 0),
        (date(2025, 10, 1), "directeur-generaal", ED, True, None),
        (date(2025, 10, 1), "directeur", IV, True, None),
        # Sub-mandate from the DG, not mandate from the decree.
        (date(2025, 10, 1), "directeur", ED, False, 0),
        (date(2025, 10, 1), "directeur-generaal", IV, False, 0),
        (date(2026, 1, 15), "secretaris-directeur", PRODUCTIVITY, False, 0),
        (date(2026, 2, 10), "secretaris-directeur", PRODUCTIVITY, True, None),
        # The tijdelijke besluit is in force from 23 February 2026.
        (date(2026, 2, 10), "directeur-generaal", DSO, False, 0),
        (NOW, "directeur-generaal", DSO, True, 1_000_000_000),
        (NOW, "directeur", DSO, False, 0),
        (NOW, "directeur-generaal", "dg bedrijfsleven en innovatie", True, None),
        (NOW, "secretaris-directeur", PRODUCTIVITY, True, None),
        (LATER, "directeur-generaal", DSO, True, 1_000_000_000),
        (LATER, "directeur-generaal", ED, True, None),
    ],
)
def test_mandate_from_the_decree(on, functie, part, mandate, maximum):
    out = ask(
        on,
        outputs=["mandaat_uit_besluit", "maximum_uit_besluit"],
        functie=functie,
        organisatieonderdeel=part,
    )
    assert out["mandaat_uit_besluit"] is mandate
    assert out["maximum_uit_besluit"] == maximum


@pytest.mark.needs_regelrecht
@pytest.mark.parametrize(
    ("keten", "allowed", "maximum"),
    [
        ([DG], True, None),
        (ED_DIRECTEUR, True, 200_000_000),
        ([DG, link(1, "mt-lid van een directie")], True, 10_000_000),
        ([DG, link(1, "hoofd stafbureau")], True, 3_000_000),
        # A lower amount in the grant wins; a higher one does not.
        ([DG, link(1, "directeur", maximum=1_000_000)], True, 1_000_000),
        ([DG, link(1, "directeur", maximum=900_000_000)], True, 200_000_000),
        # Awb 10:9: the decree does not allow a further sub-mandate.
        ([*ED_DIRECTEUR, link(2, "mt-lid van een directie")], False, 0),
        ([DG, link(2, "directeur")], False, 0),
        # Only the functions of the published decision.
        ([DG, link(1, "afdelingshoofd")], False, 0),
        # In the part of position 0 only.
        ([DG, link(1, "directeur", "dg klimaat en energie")], False, 0),
        # No published decision of this head of service is modelled.
        (
            [
                link(0, "directeur-generaal", "dg klimaat en energie"),
                link(1, "directeur", "dg klimaat en energie"),
            ],
            False,
            0,
        ),
        ([link(0, "directeur", IV), link(1, "directeur", ED)], False, 0),
        # The decision is the DG's, not the secretaris-generaal's.
        ([link(0, "secretaris-generaal"), link(1, "directeur")], False, 0),
        # Position 0 needs mandate from the decree itself.
        ([link(0, "directeur")], False, 0),
        ([DG, DG], False, 0),
        ([], False, 0),
        ([link(0, "directeur", IV)], True, None),
        ([link(0, "secretaris-generaal", LEADERSHIP)], True, None),
        ([link(0, "plaatsvervangend secretaris-generaal", LEADERSHIP)], True, None),
        # Not in the part of a hoofd van dienst, not in a part the decree does not know.
        ([link(0, "secretaris-generaal", "directie communicatie")], False, 0),
        ([link(0, "secretaris-generaal", DSO)], False, 0),
        ([link(0, "secretaris-generaal", UNKNOWN)], False, 0),
        ([link(0, "directeur-generaal", UNKNOWN)], False, 0),
    ],
)
def test_chains_under_the_ezk_decree(keten, allowed, maximum):
    for on in (date(2025, 10, 1), NOW, LATER):
        out = ask(
            on, functie=keten[-1]["functie"] if keten else "directeur", keten=keten
        )
        assert out["keten_toegestaan"] is allowed, on
        assert out["maximum_via_keten"] == maximum, on
        assert out["bedrag_binnen_mandaat"] is allowed, on


@pytest.mark.needs_regelrecht
@pytest.mark.parametrize(
    ("keten", "allowed", "maximum"),
    [
        ([DSO_DG], True, 1_000_000_000),
        ([DSO_DG, link(1, "directeur", DSO, consent=True)], True, 200_000_000),
        # Above EUR 50.000 the grant of a directeur-generaal needs consent (BZK 5.9).
        ([DSO_DG, link(1, "directeur", DSO)], False, 0),
        ([DSO_DG, link(1, "afdelingshoofd", DSO)], True, 5_000_000),
        (
            [
                DSO_DG,
                link(1, "directeur", DSO, consent=True, may_pass_on=True),
                link(2, "afdelingshoofd", DSO),
            ],
            True,
            5_000_000,
        ),
        (
            [
                DSO_DG,
                link(1, "directeur", DSO, consent=True, may_pass_on=True),
                link(2, "afdelingshoofd", DSO, may_pass_on=True),
                link(3, "bureauhoofd", DSO),
            ],
            False,
            0,
        ),
        # Only within the DG DSO, and only from its directeur-generaal (art. 1, c).
        ([DSO_DG, link(1, "manager organisatie-eenheid", "odi")], False, 0),
        ([DSO_DG, link(1, "afdelingshoofd", KERN)], False, 0),
        ([link(0, "directeur", DSO)], False, 0),
        ([link(0, "directeur-generaal", KERN)], False, 0),
        # Bijlage 1 of BZK, the rows of the kerndepartement.
        ([DSO_DG, link(1, "manager organisatie-eenheid", DSO)], False, 0),
    ],
)
def test_chains_under_the_temporary_decree(keten, allowed, maximum):
    via_ezk = ask(organisatieonderdeel=DSO, functie=keten[-1]["functie"], keten=keten)
    direct = ask(
        regulation=DIGITAL,
        extra=(BZK,),
        outputs=["keten_toegestaan", "maximum_via_keten", "bedrag_binnen_mandaat"],
        organisatieonderdeel=DSO,
        functie=keten[-1]["functie"],
        keten=keten,
    )
    for out in (via_ezk, direct):
        assert out["keten_toegestaan"] is allowed
        assert out["maximum_via_keten"] == maximum
        assert out["bedrag_binnen_mandaat"] is allowed


@pytest.mark.needs_regelrecht
def test_no_digital_affairs_before_the_temporary_decree():
    out = ask(
        date(2026, 2, 10),
        organisatieonderdeel=DSO,
        keten=[DSO_DG, link(1, "directeur", DSO, consent=True)],
    )
    assert out["mandaat_uit_besluit"] is False
    assert out["keten_toegestaan"] is False
    assert out["maximum_via_keten"] == 0


@pytest.mark.needs_regelrecht
def test_the_amounts_come_from_the_other_decisions():
    before = ask(date(2025, 10, 1), keten=[DG])
    assert before["maximumbedragen_bijlage"] == ED_ROWS
    now = ask(keten=[DG])
    assert now["maximumbedragen_bijlage"] == ED_ROWS + _bzk_core_rows(NOW)
    assert ("directeur", 200_000_000) in {
        (r["functie"], r["maximum"]) for r in _bzk_core_rows(NOW)
    }
    alone = ask(regulation=DG_ED, extra=(), outputs=["maximumbedragen_bijlage"])
    assert alone["maximumbedragen_bijlage"] == ED_ROWS
    digital = ask(regulation=DIGITAL, extra=(BZK,), outputs=["maximumbedragen_bijlage"])
    assert digital["maximumbedragen_bijlage"] == _bzk_core_rows(NOW)


@pytest.mark.needs_regelrecht
@pytest.mark.parametrize("part", [ED, DSO, IV])
def test_no_joint_authority(part):
    for functie in ("secretaris-generaal", "directeur-generaal"):
        out = ask(
            functie=functie,
            organisatieonderdeel=part,
            soort="ict",
            bedrag=1_000_000_001,
            outputs=[
                "medeondertekening_vereist",
                "aantal_medeondertekenaars",
                "medeondertekenaar_functies",
            ],
        )
        assert out == {
            "medeondertekening_vereist": False,
            "aantal_medeondertekenaars": 0,
            "medeondertekenaar_functies": [],
        }


@pytest.mark.needs_regelrecht
def test_without_the_other_regulations_the_engine_refuses():
    with pytest.raises(EngineRefusedError):
        ask(extra=(), keten=ED_DIRECTEUR)
    with pytest.raises(EngineRefusedError):
        ask(
            extra=(DG_ED,),
            organisatieonderdeel=DSO,
            keten=[DSO_DG, link(1, "directeur", DSO, consent=True)],
        )


def test_every_substitute_title_of_article_16_is_listed():
    *_, (_, july) = _documents(EZK)
    listed = _definition(july, "16", "functies_die_vervangen")
    deputies = {
        r["plaatsvervanger"] for r in _definition(july, "16", "plaatsvervangers")
    }
    assert (
        set(listed)
        == {
            "secretaris-generaal",
            "plaatsvervangend secretaris-generaal",
        }
        | deputies
    )
    assert len(listed) == len(set(listed))


@pytest.mark.needs_regelrecht
@pytest.mark.parametrize(
    ("functie", "part", "functions", "article", "sub_mandate"),
    [
        (
            "secretaris-generaal",
            LEADERSHIP,
            ["plaatsvervangend secretaris-generaal"],
            "16",
            True,
        ),
        (
            "plaatsvervangend secretaris-generaal",
            LEADERSHIP,
            ["secretaris-generaal"],
            "16",
            True,
        ),
        (
            "directeur-generaal",
            ED,
            ["plaatsvervangend directeur-generaal"],
            "16",
            False,
        ),
        ("directeur", IV, ["plaatsvervangend directeur"], "16", False),
        # Lid 4: the directeur FEZ is replaced outside this ministry, or per matter.
        ("directeur", "directie financieel-economische zaken", [], None, False),
        # A directeur within a directoraat-generaal is no hoofd van dienst.
        ("directeur", ED, [], None, False),
        ("directeur-generaal", DSO, [], None, False),
    ],
)
def test_substitution_from_article_16(functie, part, functions, article, sub_mandate):
    names = [
        "vervangende_functies",
        "vervangingsartikel",
        "vervanger_mag_ondermandaat_verlenen",
    ]
    out = ask(LATER, functie=functie, organisatieonderdeel=part, outputs=names)
    if functions:
        listed = ask(
            LATER,
            functie="",
            organisatieonderdeel=part,
            outputs=["vervangende_functies_in_besluit"],
        )["vervangende_functies_in_besluit"]
        assert set(functions) <= set(listed)
    assert {name: out[name] for name in names} == {
        "vervangende_functies": functions,
        "vervangingsartikel": article,
        "vervanger_mag_ondermandaat_verlenen": sub_mandate,
    }
