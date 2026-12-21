# Step 11 — offline knowledge graph

This is a map of records, not a decision system. All examples below are fictional.
NetworkX 3.6.1 stores **nodes** (things) and **edges** (relationships) in memory.
A directed edge has a start and an end: accepting an enrollment letter instead of an
admission certificate does not imply the reverse. A MultiDiGraph lets the same pair
have different meanings. The relationship name is the edge key, so repeating a
reference cannot duplicate it. Degree counts incoming plus outgoing edges, including
parallel links. A weak component is a group connected if we ignore arrow direction.

## Projection and safety

[Builder](../backend/knowledge/graph_builder.py) reads the [Step 10 pack](KNOWLEDGE_ARCHITECTURE.md)
via its loader. It checks schemas and references before inserting anything, adds
type-qualified nodes first and checks both endpoints before adding edges.
The validated pack is the only maintained source. Each node carries the original ID,
display data, version, mode, pack ID and fictional flag. No session or citizen facts
enter the graph. The cache key includes mode and path. After replacing files call
`refresh_graph()` or restart. Missing approved knowledge raises a loader error without
fallback. Internal queries read a frozen graph; public results are detached copies
because NetworkX freezing alone does not protect nested attributes.

[Validation](../backend/knowledge/graph_validation.py) compares full node, edge and
metadata sets with a fresh projection, checks ownership and evidence, and tests
acyclicity only for alternatives. Reference reversal is marked derived: rules name
their service and requirement, and documents name their associated requirements.
Other arrows follow direct references. The reference_field attribute records the origin.
No association is inferred from similar wording.

| From → to | Relationship | Count |
|---|---|---:|
| Service → requirement | REQUIRES | 8 |
| Service → document | NEEDS_DOCUMENT | 14 |
| Service → rule | HAS_RULE | 4 |
| Service → exception | HAS_EXCEPTION | 2 |
| Service → action | HAS_ACTION | 6 |
| Requirement → rule | GOVERNED_BY | 4 |
| Requirement → document | VERIFIED_BY | 8 |
| Document → document | HAS_ALTERNATIVE | 2 |
| Exception → requirement | AFFECTS_REQUIREMENT | 2 |
| Exception → document | AFFECTS_DOCUMENT | 2 |
| Exception → document | PERMITS_ALTERNATIVE | 1 |
| Material record → source | SUPPORTED_BY | 29 |

## Observations from the bundled demo

37 nodes = 2 services + 8 requirements + 4 rules + 7 documents + 2 exceptions
+ 6 actions + 8 sources. 82 edges. Average total degree = 2E/V = 164/37 ≈ 4.432;
maximum = max(in-degree + out-degree) = 19. One degree-zero node, src-hindi-warning,
is an uncited warning, not a missing policy link. Hence two weak components.
Evidence coverage = non-source nodes with at least one outgoing SUPPORTED_BY to a
source / all non-source nodes = 29/29 = 100%. This measures references, not truth.
Three documents have applicable_when, two have nonempty alternative lists.

```mermaid
graph LR
  A["demo-student-support-a"] -->|REQUIRES| M["req-a-marks"]
  M -->|GOVERNED_BY| R["rule-a-marks-floor"]
  R -->|SUPPORTED_BY| S["src-rule-a · page 4"]
  M -->|VERIFIED_BY| D["doc-marksheet"]
  A -->|HAS_EXCEPTION| X["exception-minor-bank-proof"]
  X -->|AFFECTS_DOCUMENT| B["doc-bank"]
  B -->|HAS_ALTERNATIVE| G["doc-guardian-bank"]
  X -->|PERMITS_ALTERNATIVE| G
```

## Queries and explanations

From the repository root, run `python -m evaluation.run_step11_graph_demo` in
demo mode with no external pack path. This regenerates the [sanitized snapshot](../evaluation/step11_demo_graph.json).

```python
from backend.knowledge.graph_queries import get_service_documents, trace_evidence, dependency_paths
a = "demo-student-support-a"
docs = get_service_documents(a)
trace = trace_evidence(a, "rule", "rule-a-marks-floor")
paths = dependency_paths("document:doc-income", "service:" + a, max_depth=2, limit=1)
```

[Queries](../backend/knowledge/graph_queries.py) return candidates. Both services
list seven documents, including optional substitutes. Income proof carries an AND
group for presence of income and student status. Admission proof references enrolled
status; guardian proof references minor status. Mandatory applies only within the
stored conditions. Operators, units, expected values and exceptions remain unevaluated.

Breadth-first search (BFS) uses a queue: explore one hop, then two, then three.
Only prefixes of allowed dependency routes and their suffixes are traversed.
Visited states pair a node with the relationship sequence, not just a node.
The first match is shortest among allowed routes; equivalent intermediate states
are merged, not all paths enumerated. Defaults: three hops, ten results. Increasing
depth cannot add routes beyond the grammar. Reverse hops explicitly flag traversal
against VERIFIED_BY then REQUIRES for document-to-service discovery. Service views
use direct members and their sources, not a flood through shared documents.
Unknown lookups return None, empty collections/graphs or evidence_unavailable.

Rule traces deliberately go through the requirement, then attach only the target's
direct citations. Here the source is the fictional guide, page 4, pathway-a-values.
The in-memory trace includes unchanged original_text. Service evidence marks
direct versus related sources. Never substitute related evidence for a missing citation.
[Exports](../backend/knowledge/graph_export.py) sort nodes and keyed edges, omit
passage text and return metadata/nodes/edges for full, service or trace views.
Edge IDs encode the ordered endpoint/key triple. Even without passages, approved
metadata can be restricted: keep all such exports private under graph_exports/.
There is no public endpoint or visualization.

## Cost and limits

Median microseconds per call, five batches of 100 via timeit on the local Python
3.11 environment, warm cache for queries, no disk I/O in timed sections:
build from memory including revalidation 776.56; service lookup 32.10;
document lookup 38.02; rule evidence trace 278.01; A subgraph 825.44;
full export including compact JSON encoding 1470.77. Not a production forecast.

For V nodes, E links, degree d, serialized payload size P, and bounded-size records:

| Operation | Time | Auxiliary space excluding result | Result |
|---|---|---|---|
| Project indexed records | O(V+E+P) | O(V+E+P) including validation copies | graph O(V+E+P) |
| Direct lookup | expected O(1) + copying | copy memo O(record size) | detached record |
| Neighbors | O(d + returned bytes) | O(returned bytes) | matching rows |
| BFS / shortest allowed path | O(V+E) for fixed grammar | O(V) queue and visited | O(limit × depth) |
| Sorted export | O(V log V + E log E + P) | O(V+E+P) sorting and copies | O(V+E+P) |

Storage is separate from traversal workspace. Rechecking the existing Step 10
validator can add O(VE + V²) time due to repeated linear membership scans;
full graph auditing also constructs a second graph. Larger route grammars would
multiply search costs by the number of prefix states. The demo is small.

Future Step 12 retrieval can rank localized labels and passages using BM25, map
hits to qualified IDs and restrict expansion to relevant services and evidence.
Later orchestration could call these queries; a separate rule engine must interpret
conditions against private session facts. No ranking, LangGraph, eligibility
decision, citizen chat integration or approved pack is included here.
