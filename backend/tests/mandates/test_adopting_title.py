from __future__ import annotations

import pytest

from grip.mandates import service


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
async def test_real_engine_names_the_adopting_titles(db_session, title, adopting):
    assert await service.is_adopting_title(db_session, title) is adopting
