"""The ER diagrams of docs/datamodel.md, as Graphviz DOT.

Prints a JSON object {"<name>": "<dot>"} on stdout: one diagram per cluster
and an overview of the clusters. ontwikkelportaal/scripts/datamodel.mjs lays
them out as SVG (``just datamodel``) or compares them with docs/datamodel/
(``just datamodel-check``).

Stops when a table has no cluster or a cluster names a table that does not
exist, so a new table cannot be left out.
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from html import escape

from sqlalchemy import ForeignKeyConstraint, MetaData, Table


@dataclass(frozen=True)
class Cluster:
    name: str
    title: str
    tables: tuple[str, ...]


CLUSTERS: tuple[Cluster, ...] = (
    Cluster("tarieven", "Tarieven", ("rate_card", "rate_band", "scale_band")),
    Cluster(
        "mensen",
        "Mensen",
        (
            "person",
            "person_scale",
            "person_standing",
            "billability_target",
            "hire",
            "colleague_proposal",
            "role",
            "person_role",
            "person_function_title",
            "sub_mandate",
            "absence",
        ),
    ),
    Cluster(
        "organisaties",
        "Organisaties en rollencatalogus",
        (
            "organisation",
            "organisation_sync_run",
            "catalogue_role",
            "person_catalogue_role",
            "catalogue_role_sync_run",
            "function_family",
            "function_group",
        ),
    ),
    Cluster(
        "opdracht",
        "Opdracht en begroting",
        ("assignment", "assignment_role", "budget_line", "allocation"),
    ),
    Cluster(
        "offerte",
        "Offerte",
        (
            "quote",
            "quote_draft",
            "quote_invitation",
            "quote_offer",
            "quote_approval",
            "quote_acceptance",
            "quote_rejection",
            "signing_intent",
            "decision_evidence",
            "quote_reference_counter",
        ),
    ),
    Cluster(
        "afrekenen",
        "Afrekenen",
        (
            "month_close",
            "month_close_line",
            "billing_terms",
            "client_billing_details",
            "billing_delivery",
            "billing_export",
            "billing_export_line",
            "outgoing_invoice",
            "outgoing_invoice_delivery",
            "billing_correction",
        ),
    ),
    Cluster(
        "kosten",
        "Kosten",
        ("cost_item", "invoice_line", "cost_coverage", "purchase_invoice"),
    ),
    Cluster(
        "vacatures",
        "Vacatures",
        (
            "vacancy",
            "vacancy_step",
            "vacancy_decision",
            "vacancy_hire",
            "vacancy_publication",
            "vacancy_recruitment_ref",
            "form_template",
        ),
    ),
    Cluster(
        "vacatureteksten",
        "Vacatureteksten",
        (
            "vacancy_text",
            "vacancy_text_remark",
            "vacancy_text_review",
            "vacancy_text_verdict",
            "vacancy_text_shared_section",
            "vacancy_text_template",
        ),
    ),
    Cluster(
        "federatie",
        "Federatie",
        ("peer", "federation_outbox", "federation_inbox", "delivery_trouble"),
    ),
    Cluster("kroniek", "Kroniek en stroom", ("stream_event",)),
    Cluster(
        "taken",
        "Taken en meldingen",
        (
            "task",
            "task_case",
            "task_note",
            "task_engine_run",
            "push_subscription",
            "push_outbox",
            "push_notice",
            "push_cursor",
            "mail_outbox",
            "notification_preference",
            "update_feed_marker",
        ),
    ),
    Cluster(
        "platform",
        "Platform",
        (
            "http_session",
            "passkey_credential",
            "instance_setting",
            "mandate_adoption",
            "stored_document",
            "grist_import_ref",
        ),
    ),
)

# A reference to person that records who did something, not what a row is about.
ACTOR_COLUMNS = frozenset({"author_id", "reviewer_id", "requester_id"})

FONT = "Courier"
TITLE_FONT = "Helvetica"
# Light colours. The SVG step overrides each one for dark mode by its exact
# value, so every role needs a colour of its own.
INK = "#1d2530"
MUTED = "#5c6674"
LINE = "#8a94a3"
EDGE = "#4a5361"
PAPER = "#ffffff"
HEADER = "#dce7f2"
REFERENCE = "#f1f3f5"


def load_metadata() -> MetaData:
    # Importing the models loads the settings, which refuse to load without
    # auth; this process only reads the table definitions.
    os.environ.setdefault("DEV_NO_AUTH", "1")
    import grip.models  # noqa: F401  (registers every table, as alembic does)
    from grip.core.database import Base

    return Base.metadata


def cluster_of(metadata: MetaData) -> dict[str, Cluster]:
    owner: dict[str, Cluster] = {}
    problems: list[str] = []
    for cluster in CLUSTERS:
        for table in cluster.tables:
            if table in owner:
                problems.append(
                    f"{table} staat in {owner[table].name} en {cluster.name}"
                )
            owner[table] = cluster
            if table not in metadata.tables:
                problems.append(f"{cluster.name} noemt {table}, dat geen tabel is")
    for table in sorted(metadata.tables):
        if table not in owner:
            problems.append(f"{table} heeft geen cluster in grip.dev.datamodel")
    if problems:
        sys.exit("\n".join(problems))
    return owner


def is_actor(fk: ForeignKeyConstraint) -> bool:
    if fk.referred_table.name != "person" or len(fk.columns) != 1:
        return False
    name = fk.columns.keys()[0]
    return name.endswith("_by_id") or name in ACTOR_COLUMNS


def foreign_keys(table: Table) -> list[ForeignKeyConstraint]:
    return sorted(
        table.foreign_key_constraints,
        key=lambda fk: (
            list(table.columns).index(fk.elements[0].parent),
            fk.name or "",
        ),
    )


def quoted(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def font(text: str, color: str, *, bold: bool = False) -> str:
    body = f"<B>{escape(text)}</B>" if bold else escape(text)
    return f'<FONT COLOR="{color}">{body}</FONT>'


def table_label(table: Table) -> str:
    pk = {c.name for c in table.primary_key.columns}
    fk_cols: dict[str, bool] = {}
    for fk in table.foreign_key_constraints:
        for name in fk.columns.keys():  # noqa: SIM118 - iterating a ColumnCollection gives columns
            fk_cols[name] = fk_cols.get(name, False) or not is_actor(fk)
    rows = [
        (
            f'<TR><TD BGCOLOR="{HEADER}" ALIGN="LEFT" CELLPADDING="6">'
            f"{font(table.name, INK, bold=True)}</TD></TR>"
        )
    ]
    shown = [c.name for c in table.columns if c.name in pk or c.name in fk_cols]
    marks = {
        name: " ".join(
            mark for mark, on in (("PK", name in pk), ("FK", name in fk_cols)) if on
        )
        for name in shown
    }
    width = max((len(m) for m in marks.values()), default=0)
    for name in shown:
        color = INK if name in pk or fk_cols[name] else MUTED
        # One cell per row, the marks padded in the monospace font: a second
        # cell would take part of any extra width and push the names apart.
        pad = "&#160;" * (width - len(marks[name]) + 1)
        rows.append(
            f'<TR><TD PORT="{name}" ALIGN="LEFT">'
            f'<FONT COLOR="{MUTED}">{escape(marks[name])}{pad}</FONT>'
            f"{font(name, color)}</TD></TR>"
        )
    rest = len(table.columns) - len(shown)
    if rest:
        word = "kolom" if rest == 1 else "kolommen"
        more = font(f"+ {rest} {word}", MUTED)
        rows.append(f'<TR><TD ALIGN="LEFT">{more}</TD></TR>')
    return (
        f'<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="3" '
        f'COLOR="{LINE}" BGCOLOR="{PAPER}">{"".join(rows)}</TABLE>>'
    )


def reference_label(table: str, cluster: Cluster) -> str:
    return (
        f'<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" CELLPADDING="3">'
        f'<TR><TD ALIGN="LEFT">{font(table, INK, bold=True)}</TD></TR>'
        f'<TR><TD ALIGN="LEFT">{font(cluster.title, MUTED)}</TD></TR></TABLE>>'
    )


def header(kind: str) -> list[str]:
    return [
        f"digraph {kind} {{",
        (
            f'  graph [rankdir=LR, bgcolor="transparent", nodesep=0.3, ranksep=0.6, '
            f'fontname="{FONT}", pad=0.1];'
        ),
        f'  node [shape=plain, fontname="{FONT}", fontsize=11, fontcolor="{INK}"];',
        f'  edge [color="{EDGE}", arrowsize=0.7, penwidth=1, dir=both];',
    ]


def cluster_dot(cluster: Cluster, metadata: MetaData, owner: dict[str, Cluster]) -> str:
    lines = header(quoted(cluster.name))
    references: set[str] = set()
    edges: list[str] = []
    for name in cluster.tables:
        table = metadata.tables[name]
        lines.append(f"  {quoted(name)} [label={table_label(table)}];")
        for fk in foreign_keys(table):
            if is_actor(fk):
                continue
            target = fk.referred_table.name
            if owner[target] is not cluster:
                references.add(target)
            source_cols = [table.columns[c] for c in fk.columns.keys()]  # noqa: SIM118 - iterating a ColumnCollection gives columns
            unique = all(c.primary_key for c in source_cols) or any(
                c.unique for c in source_cols
            )
            optional = any(c.nullable for c in source_cols)
            tail = "tee" if unique else "crow"
            head = "teeodot" if optional else "teetee"
            port = quoted(source_cols[0].name)
            edges.append(
                f"  {quoted(name)}:{port}:e -> {quoted(target)}:w "
                f"[arrowtail={tail}, arrowhead={head}];"
            )
    for target in sorted(references):
        lines.append(
            f'  {quoted(target)} [shape=box, style="rounded,dashed,filled", '
            f'color="{LINE}", fillcolor="{REFERENCE}", margin="0.08,0.04", '
            f"label={reference_label(target, owner[target])}];"
        )
    lines += edges
    lines.append("}")
    return "\n".join(lines) + "\n"


def overview_dot(metadata: MetaData, owner: dict[str, Cluster]) -> str:
    lines = header("overzicht")
    lines[1] = lines[1].replace("rankdir=LR", "rankdir=TB")
    for cluster in CLUSTERS:
        count = len(cluster.tables)
        word = "tabel" if count == 1 else "tabellen"
        label = (
            f'<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" CELLPADDING="2">'
            f'<TR><TD><FONT FACE="{TITLE_FONT}" POINT-SIZE="13" COLOR="{INK}">'
            f"<B>{escape(cluster.title)}</B></FONT></TD></TR>"
            f'<TR><TD><FONT FACE="{TITLE_FONT}" COLOR="{MUTED}">{count} {word}</FONT>'
            f"</TD></TR></TABLE>>"
        )
        lines.append(
            f'  {quoted(cluster.name)} [shape=box, style="rounded,filled", '
            f'color="{LINE}", fillcolor="{PAPER}", margin="0.15,0.08", label={label}];'
        )
    links: set[tuple[str, str]] = set()
    for name, table in metadata.tables.items():
        for fk in table.foreign_key_constraints:
            here, there = owner[name], owner[fk.referred_table.name]
            if here is not there and not is_actor(fk):
                links.add((here.name, there.name))
    order = {c.name: i for i, c in enumerate(CLUSTERS)}
    for source, target in sorted(links, key=lambda p: (order[p[0]], order[p[1]])):
        lines.append(f"  {quoted(source)} -> {quoted(target)} [dir=forward];")
    lines.append("}")
    return "\n".join(lines) + "\n"


def diagrams(metadata: MetaData) -> dict[str, str]:
    owner = cluster_of(metadata)
    out = {"overzicht": overview_dot(metadata, owner)}
    for cluster in CLUSTERS:
        out[cluster.name] = cluster_dot(cluster, metadata, owner)
    return out


def main() -> None:
    json.dump(diagrams(load_metadata()), sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
