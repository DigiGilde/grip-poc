"""The mandate regulation of the instance, its adoptions and a person's chains."""

from __future__ import annotations

from datetime import date, datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from grip.access import DataClass, in_class, nested

M = in_class(DataClass.MASTER_DATA)
# A chain names persons and their functions: the class of a person's function.
R = in_class(DataClass.STAFFING_ROSTER)


class MandateVersionOut(BaseModel):
    valid_from: Annotated[date, M]
    sha256: Annotated[str, M]


class MandateAdoptionOut(BaseModel):
    id: Annotated[UUID, M]
    version: Annotated[date, M]
    regulation_sha256: Annotated[str, M]
    effective_from: Annotated[date, M]
    function_title: Annotated[str, M]
    adopted_by_id: Annotated[UUID | None, M]
    adopted_at: Annotated[datetime, M]


class MandateSourceOut(BaseModel):
    regulation: Annotated[str, M]
    label: Annotated[str, M]
    title: Annotated[str, M]
    url: Annotated[str, M]


class MandateRegulationOut(BaseModel):
    # The decree; empty when the platform has not set the regulations.
    regulation_id: Annotated[str, M]
    versions: Annotated[list[MandateVersionOut], nested()]
    adoptions: Annotated[list[MandateAdoptionOut], nested()]
    # The name in the newest version of the chosen regulation; empty without one.
    name: Annotated[str, M]
    available: Annotated[list[str], M]
    # The version whose adoption applies today, while its file is unchanged.
    in_force: Annotated[date | None, M]
    organisation_part: Annotated[str, M]
    head_function: Annotated[str, M]
    # The decree first, then the regulations it refers to.
    regulations: Annotated[list[str], M]
    sources: Annotated[list[MandateSourceOut], nested()]


class MandateArticleOut(BaseModel):
    number: Annotated[str, M]
    text: Annotated[str, M]


class MandateFunctionOut(BaseModel):
    function_title: Annotated[str, M]
    # None is no maximum.
    maximum_cents: Annotated[int | None, M]
    # False for a function people hold today that the regulation does not name.
    in_regulation: Annotated[bool, M]


class MandateVersionDetailOut(BaseModel):
    valid_from: Annotated[date, M]
    sha256: Annotated[str, M]
    source: Annotated[str, M]
    articles: Annotated[list[MandateArticleOut], nested()]
    functions: Annotated[list[MandateFunctionOut], nested()]


class MandateTrialIn(BaseModel):
    version: date
    # A function alone, or the chains of a person: one of the two.
    function_title: str | None = None
    person_id: UUID | None = None
    amount_cents: int = Field(gt=0, le=10**13)
    kind: Literal["ict", "overig"] = "overig"

    @model_validator(mode="after")
    def _one_of_the_two(self) -> MandateTrialIn:
        has_title = bool(self.function_title and self.function_title.strip())
        if has_title == (self.person_id is not None):
            raise ValueError("Kies een functie of een persoon.")
        return self


class MandateLinkOut(BaseModel):
    position: Annotated[int, R]
    person_id: Annotated[UUID, R]
    person_name: Annotated[str, R]
    function_title: Annotated[str, R]
    organisation_part: Annotated[str, R]
    # The most the chain reaches down to this link; None is no maximum.
    maximum_cents: Annotated[int | None, R]
    may_pass_on: Annotated[bool, R]
    since: Annotated[date, R]
    # The last day a sub-mandate counts; None when it has no end.
    until: Annotated[date | None, R] = None
    # Empty for the link with mandate from the decree itself.
    sub_mandate_id: Annotated[UUID | None, R]


class MandateTrialOut(BaseModel):
    covers: Annotated[bool, M]
    # None is no maximum.
    maximum_cents: Annotated[int | None, M]
    article: Annotated[str | None, M]
    regulation_id: Annotated[str, M]
    valid_from: Annotated[date, M]
    sha256: Annotated[str, M]
    engine_version: Annotated[str, M]
    receipt: Annotated[dict[str, Any], M]
    # The chain that gave the answer, for a person; empty for a function.
    chain: Annotated[list[MandateLinkOut], nested()]
    joint_required: Annotated[bool, M]
    co_signers: Annotated[int, M]
    co_signer_functions: Annotated[list[str], M]


# Where the approval of a temporary sub-mandate by the giver's manager stands.
ApprovalState = Literal["awaiting", "approved", "refused"]


class PersonMandateLinkOut(MandateLinkOut):
    # Whether the asker may withdraw the sub-mandate of this link.
    may_withdraw: Annotated[bool, R]
    # None when the sub-mandate of this link needed no approval.
    approval: Annotated[ApprovalState | None, R] = None


class MandateChainOut(BaseModel):
    links: Annotated[list[PersonMandateLinkOut], nested()]
    # None is no maximum.
    maximum_cents: Annotated[int | None, R]


class SubMandateOutsideChainOut(BaseModel):
    sub_mandate_id: Annotated[UUID, R]
    giver_name: Annotated[str, R]
    giver_function: Annotated[str, R]
    receiver_function: Annotated[str, R]
    organisation_part: Annotated[str, R]
    # None: the most the decree and the giver's chain allow.
    maximum_cents: Annotated[int | None, R]
    effective_from: Annotated[date, R]
    effective_until: Annotated[date | None, R] = None
    # upcoming: it goes in later; broken: no chain runs through it today.
    reason: Annotated[Literal["upcoming", "broken"], R]
    may_withdraw: Annotated[bool, R]
    # None when it needs no approval; awaiting or refused, it does not count.
    approval: Annotated[ApprovalState | None, R] = None
    # Why the giver's manager refused it; typed text, only with a refusal.
    refusal_reason: Annotated[str | None, R] = None
    # Whether the asker may approve or refuse it now.
    may_approve: Annotated[bool, R] = False


class PersonMandateOut(BaseModel):
    chains: Annotated[list[MandateChainOut], nested()]
    # The person's sub-mandates, not withdrawn, that no chain runs through today.
    outside_chains: Annotated[list[SubMandateOutsideChainOut], nested()]
    # Whether the asker may give this person a sub-mandate.
    may_grant: Annotated[bool, R]
    # Whether the asker may name another giver than himself: the owner.
    may_choose_giver: Annotated[bool, R]


class ConsentIn(BaseModel):
    function: str = Field(min_length=1, max_length=200)
    # Both empty: the giver only names who must consent; the approval of a
    # temporary sub-mandate by his manager gives it.
    on: date | None = None
    reference: str | None = Field(default=None, max_length=500)


class SubMandateIn(BaseModel):
    giver_id: UUID
    giver_function: str = Field(min_length=1, max_length=200)
    receiver_function: str = Field(min_length=1, max_length=200)
    # The instance's part when empty.
    organisation_part: str | None = Field(default=None, max_length=200)
    # None: the most the decree and the giver's chain allow.
    maximum_cents: int | None = Field(default=None, gt=0, le=10**13)
    may_pass_on: bool = False
    effective_from: date
    # The last day the sub-mandate counts; None: it has no end.
    effective_until: date | None = None
    decision_reference: str = Field(min_length=1, max_length=500)
    consent: ConsentIn | None = None

    @model_validator(mode="after")
    def _until_not_before_from(self) -> SubMandateIn:
        if (
            self.effective_until is not None
            and self.effective_until < self.effective_from
        ):
            raise ValueError("De einddatum mag niet vóór de ingangsdatum liggen.")
        return self


class SubMandateWithdrawalIn(BaseModel):
    on: date


class SubMandateRefusalIn(BaseModel):
    reason: str = Field(min_length=1, max_length=1000)
