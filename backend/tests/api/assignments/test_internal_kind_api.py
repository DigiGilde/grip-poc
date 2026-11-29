"""An internal assignment has no other organisation, and the contractor's steps.

All names are fictional.
"""

from grip.services import assignments


async def test_an_assignment_with_another_organisation_is_not_internal(
    world, as_person, db_session
):
    client = as_person(world.owner)
    url = f"/api/assignments/{world.assignment.id}"
    refused = await client.patch(url, json={"kind": "internal"})
    assert refused.status_code == 422, refused.text
    assert "intern" in refused.json()["detail"]
    assert (await client.get(url)).json()["kind"] == "external"

    client = as_person(world.planner)
    other = await assignments.upsert_organisation(db_session, name="Voorbeeldbureau")
    created = await client.post(
        "/api/assignments",
        json={
            "name": "Opdracht Delta 2026",
            "kind": "internal",
            "client_organisation_id": str(other.id),
        },
    )
    assert created.status_code == 422, created.text

    # A real internal assignment cannot be given another organisation either.
    internal = await client.post(
        "/api/assignments", json={"name": "Opdracht Epsilon 2026", "kind": "internal"}
    )
    assert internal.status_code == 201, internal.text
    moved = await client.patch(
        f"/api/assignments/{internal.json()['id']}",
        json={"client_organisation_id": str(other.id)},
    )
    assert moved.status_code == 422, moved.text
    # Its own steps stay as they were.
    started = await client.post(
        f"/api/assignments/{internal.json()['id']}/transition",
        json={"target": "accepted"},
    )
    assert started.status_code == 200, started.text


async def test_the_contractor_still_takes_her_steps_by_hand(world, as_person):
    client = as_person(world.owner)
    url = f"/api/assignments/{world.assignment.id}"
    assert set((await client.get(url)).json()["allowed_transitions"]) == {
        "requested",
        "quoted",
        "cancelled",
    }
    for target in ("quoted", "accepted", "in_progress", "completed"):
        moved = await client.post(f"{url}/transition", json={"target": target})
        assert moved.status_code == 200, moved.text
