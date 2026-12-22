from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue

from backend.documents.schemas import Indicator
from backend.policy.schemas import Status

Identifier = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,89}$")]
NodeKey = Annotated[str, Field(pattern=r"^(service|requirement|rule|action|document|exception|source):[a-z0-9_-]{1,90}$")]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Node(Record):
    id: NodeKey
    kind: Literal["service", "requirement", "rule", "document", "exception", "action", "source"]
    label: str


class Link(Record):
    source: NodeKey
    target: NodeKey
    relationship: str


class Graph(Record):
    services: list[Node]
    service: NodeKey
    nodes: list[Node]
    edges: list[Link]


class Reference(Record):
    source_id: Identifier
    section_title: str
    page_number: int
    section_id: str
    document_title: str


class Evidence(Reference):
    knowledge_mode: Literal["demo"]
    document_version: str
    document_id: Identifier
    original_text: str
    services: list[Node]
    linked: list[Node]


class Details(Node):
    description: str
    references: list[Reference]
    paths: list[list[Link]]


class Stage(Record):
    node: Identifier
    title: str
    status: Literal["deterministic", "executed", "unavailable", "failed", "provider", "skipped"]
    inputs: dict[str, JsonValue]
    outputs: dict[str, JsonValue]
    ms: float | None
    explanation: str
    sources: list[Identifier]


class Decision(Record):
    name: str
    requirement: Identifier
    value: JsonValue
    rules: list[dict[str, JsonValue]]
    outcome: Status
    reason: str
    explanation: str
    exceptions: list[Identifier]
    missing: list[str]
    sources: list[Identifier]


class TurnTrace(Record):
    message: str
    language: str
    ms: float
    stages: list[Stage]
    decisions: list[Decision]
    readiness: Indicator | None
    action: str
    response: str


class Scenario(Record):
    id: Identifier
    title: str
    fixture: Literal["canonical", "waiver"]
    recorded: str


class Recording(Scenario):
    synthetic: Literal[True]
    version: str
    turns: list[TurnTrace] = Field(min_length=1)


class Metric(Record):
    group: str
    name: str
    value: float | None
    unit: Literal["%", "ms", "count", "ratio"]
    numerator: float | None = None
    denominator: int | None = Field(None, ge=0)
    dataset: str
    mode: str
    size: int = Field(ge=0)
    timestamp: str | None = None
    definition: str
    limitation: str
    series: str = ""


class Failure(Record):
    scenario: str
    component: str
    category: str
    expected: str
    actual: str
    status: Literal["Unresolved", "Partially resolved", "Not yet evaluated", "Resolved and regression-tested"]
    limitation: str
    cause: str = "Not established"
