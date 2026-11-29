from __future__ import annotations

import pytest

from grip.mandates import regulations, service


@pytest.mark.needs_regelrecht
@pytest.mark.parametrize(
    ("title", "adopting"),
    [
        ("directeur-generaal", True),
        ("directeur agentschap", True),
        ("jurist", False),
        ("afdelingshoofd", False),
    ],
)
async def test_real_engine_names_the_adopting_titles(
    db_session, monkeypatch, title, adopting
):
    # The Mandaatbesluit BZK 2025 has no mag_vaststellen.
    monkeypatch.setattr(regulations, "available", lambda: ["mandaatregeling_voorbeeld"])
    assert await service.is_adopting_title(db_session, title) is adopting
