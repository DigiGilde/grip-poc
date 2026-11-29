"""The platform sets the mandate of the organisation, outside the application:
``python -m grip.mandates.setup_cli <onderdeel> <functie-hoofd> <regeling>...``.

The first regulation is the decree, the others are regulations it refers to.
"""

from __future__ import annotations

import asyncio
import sys

from grip.mandates.service import configure
from grip.services.errors import DomainValidationError

__all__ = ["configure", "main"]


async def _main(part: str, head: str, regulation_ids: list[str]) -> int:
    from grip.core.database import async_session

    try:
        async with async_session() as session, session.begin():
            await configure(
                session,
                organisation_part=part,
                head_function=head,
                regulation_ids=regulation_ids,
            )
    except DomainValidationError as error:
        print(f"Geweigerd: {error}")
        return 1
    print(
        f"Ingericht door het platform: onderdeel {part.strip()}, hoofd "
        f"{head.strip()}, regelingen {', '.join(regulation_ids)}."
    )
    return 0


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        print(
            "Gebruik: python -m grip.mandates.setup_cli "
            "<onderdeel> <functie-hoofd> <regeling> [<regeling> ...]"
        )
        return 2
    return asyncio.run(_main(argv[0], argv[1], argv[2:]))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
