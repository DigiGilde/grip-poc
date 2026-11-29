"""The platform adopts a version of a mandate regulation, outside the application:
``python -m grip.mandates.adopt_cli <regeling> <geldig-vanaf> <ingangsdatum>``.
"""

from __future__ import annotations

import asyncio
import sys
from datetime import date

from grip.mandates.service import adopt
from grip.services.errors import DomainValidationError

__all__ = ["adopt", "main"]


async def _main(regulation_id: str, version: date, effective_from: date) -> int:
    from grip.core.database import async_session

    try:
        async with async_session() as session, session.begin():
            row = await adopt(session, regulation_id, version, effective_from)
    except DomainValidationError as error:
        print(f"Geweigerd: {error}")
        return 1
    print(
        f"{row.regulation_id} versie {row.version.isoformat()} is vastgesteld "
        f"door het platform, met ingang van {row.effective_from.isoformat()}."
    )
    return 0


def main(argv: list[str]) -> int:
    usage = (
        "Gebruik: python -m grip.mandates.adopt_cli "
        "<regeling> <geldig-vanaf> <ingangsdatum>"
    )
    if len(argv) != 3:
        print(usage)
        return 2
    try:
        version = date.fromisoformat(argv[1])
        effective_from = date.fromisoformat(argv[2])
    except ValueError:
        print(f"Een datum is JJJJ-MM-DD. {usage}")
        return 2
    return asyncio.run(_main(argv[0], version, effective_from))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
