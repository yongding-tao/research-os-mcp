from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

Identifier = Annotated[
    str, StringConstraints(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}$")
]
Short = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)
]
Text = Annotated[str, StringConstraints(max_length=16000)]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Occurrence(Model):
    occurred_at: str | None = None

    @field_validator("occurred_at")
    @classmethod
    def valid_time(cls, value):
        if value is None:
            return None
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            raise ValueError(
                "An occurrence time needs a timezone; unknown times must remain null"
            )
        return parsed.isoformat()


class Evidence(Model):
    relation: Literal["supports", "contradicts", "derived_from", "supersedes"]
    record_id: Identifier | None = None
    version: int | None = Field(default=None, ge=1)
    uri: Annotated[str, StringConstraints(max_length=1500)] | None = None
    locator: Annotated[str, StringConstraints(max_length=300)] = ""
    note: Annotated[str, StringConstraints(max_length=2000)] = ""

    @model_validator(mode="after")
    def reference(self):
        if bool(self.record_id) == bool(self.uri):
            raise ValueError(
                "Evidence needs either record_id + version, or an external uri"
            )
        if self.record_id and self.version is None:
            raise ValueError("Internal evidence must pin a version")
        if self.uri and self.version is not None:
            raise ValueError("External evidence uses locator, not version")
        return self


class ResearchNarrativePatch(Model):
    """Discussion-editable narrative; results and execution fields are excluded."""

    story: Annotated[str, StringConstraints(max_length=4000)] = ""
    question: Annotated[str, StringConstraints(max_length=4000)] = ""
    current_focus: Annotated[str, StringConstraints(max_length=4000)] = ""
    next_step: Annotated[str, StringConstraints(max_length=4000)] = ""
    next_step_reason: Annotated[str, StringConstraints(max_length=4000)] = ""
    limitations: list[Short] = Field(default_factory=list, max_length=20)
    evidence: list[Evidence] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def nonempty(self):
        if not self.model_fields_set:
            raise ValueError("A research narrative patch needs at least one field")
        return self


class StageData(Occurrence):
    title: Short
    question: Annotated[str, StringConstraints(max_length=4000)] = ""
    summary: Annotated[str, StringConstraints(max_length=4000)] = ""
    status: Literal["active", "completed", "paused"] = "active"
    order: int = Field(default=0, ge=0, le=100000)
    linked_record_ids: list[Identifier] = Field(default_factory=list, max_length=100)
    evidence: list[Evidence] = Field(default_factory=list, max_length=20)

    @field_validator("linked_record_ids")
    @classmethod
    def unique_records(cls, value):
        return list(dict.fromkeys(value))


class RecordBase(Occurrence):
    title: Short
    body: Text = ""
    tags: list[Annotated[str, StringConstraints(min_length=1, max_length=60)]] = Field(
        default_factory=list, max_length=30
    )
    scope: Annotated[str, StringConstraints(max_length=3000)] = ""
    related_project_ids: list[Identifier] = Field(default_factory=list, max_length=30)
    evidence: list[Evidence] = Field(default_factory=list, max_length=40)


class Claim(RecordBase):
    kind: Literal["hypothesis"]
    claim: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=6000)
    ]
    status: Literal["proposed", "supported", "contested", "refuted", "superseded"] = (
        "proposed"
    )
    open_questions: list[Short] = Field(default_factory=list, max_length=30)

    @model_validator(mode="after")
    def support_required(self):
        if self.status == "supported" and not any(
            e.relation == "supports" for e in self.evidence
        ):
            raise ValueError("A supported claim requires supporting evidence")
        return self


class Decision(RecordBase):
    kind: Literal["decision"]
    status: Literal["proposed", "adopted", "reversed"] = "proposed"
    rationale: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=6000)
    ]


RecordData = Annotated[Claim | Decision, Field(discriminator="kind")]


class UpdateResearchNarrative(Model):
    op: Literal["project.research.update"]
    id: Identifier
    expected_version: int = Field(ge=1)
    data: ResearchNarrativePatch


class CreateRecord(Model):
    op: Literal["record.create"]
    id: Identifier
    project_id: Identifier
    data: RecordData


class UpdateRecord(Model):
    op: Literal["record.update"]
    id: Identifier
    expected_version: int = Field(ge=1)
    data: RecordData


class CreateStage(Model):
    op: Literal["stage.create"]
    id: Identifier
    project_id: Identifier
    data: StageData


class UpdateStage(Model):
    op: Literal["stage.update"]
    id: Identifier
    expected_version: int = Field(ge=1)
    data: StageData


Change = Annotated[
    UpdateResearchNarrative | CreateRecord | UpdateRecord | CreateStage | UpdateStage,
    Field(discriminator="op"),
]


class Commit(Model):
    request_id: Identifier
    changes: list[Change] = Field(min_length=1, max_length=30)


class SearchFilters(Model):
    project_id: Identifier | None = None
    kind: Literal["hypothesis", "finding", "experiment", "decision"] | None = None
    status: Annotated[str, StringConstraints(max_length=30)] | None = None
