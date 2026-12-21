# Step 12: multilingual evidence retrieval

Retrieval-Augmented Generation (RAG) first finds relevant information and then uses
it in an answer. This module stops after retrieval. It cannot decide eligibility,
execute conditions, or generate answers. All current passages are fictional.

```mermaid
flowchart LR
  P[Validated pack] --> G[Step 11 graph]
  G --> C[Page and section corpus]
  Q[Query and optional context] --> N[Normalize and scope]
  N --> B[BM25]
  N --> E[CPU E5]
  N --> T[Typed graph paths]
  C --> B
  C --> E
  G --> T
  B --> F[Rank fusion]
  E --> F
  T --> F
  F --> V[Check identity, scope and relevance anchors]
  V --> R[Candidates or abstention]
```

## Running locally

Use Python 3.11 and the backend requirements (CPU PyTorch). From the repository
root in the virtual environment, provision only the [official multilingual E5 small model](https://huggingface.co/intfloat/multilingual-e5-small)
once if needed:

```python
from huggingface_hub import snapshot_download
snapshot_download("intfloat/multilingual-e5-small",
    local_dir="backend/models/multilingual-e5-small",
    allow_patterns=["*.json", "model.safetensors", "sentencepiece.bpe.model"],
    ignore_patterns=["onnx/*", "openvino/*"])
```

Runtime never downloads weights. It uses Sentence Transformers 6.3.0 with
torch 2.16.0+cpu, safetensors, local files only and remote code disabled.
The first semantic call loads the encoder, limiting torch CPU threads to four
(process-wide). Without weights or a working encoder, lexical and graph methods
remain available and warnings identify the missing method. After provisioning,
restart or refresh the semantic index. Run the benchmark with
`python -m evaluation.run_step12_retrieval_benchmark` in bundled demo mode.
Normal pytest runs skip real inference. Set RUN_E5_INTEGRATION=1 to include it.

```python
from backend.retrieval.hybrid import retrieve_evidence
result = retrieve_evidence("आय प्रमाण पत्र कब चाहिए?", service_id="demo-student-support-b")
print(result.retrieval_status, result.source_references)
```

Raw queries and normalized text are transient response fields. Do not log or
serialize responses: they can contain private queries and verbatim evidence.
No public endpoint, citizen chat integration, persistent index or query cache.
The benchmark saves synthetic IDs, status, scores of evaluation metrics and
timings, not question strings or original evidence.

## Corpus and normalization

Eight source records become eight passages, including the unlinked warning
(which is excluded when a service is selected). A source ID plus zero-based
slice ordinal is the fusion key. Longer sections split at whitespace within 900
characters, never crossing the original source, page or section. Slices rejoin
exactly. This character limit does not guarantee the E5 512-token limit;
long multilingual sources need tokenizer-aware review. Only one slice per source
is returned. Search text adds linked labels, fields and document aliases, not
new policy. The original wording remains separate.

Normalize Unicode, case, punctuation, Devanagari digits, Indian number expressions
and English contractions. Match longest token phrases from the pack and a
configurable terminology dictionary, e.g. kamai ka proof and आय प्रमाण पत्र
map to income certificate. Negation remains in the query; retrieval cannot reason
about it. Language support is not general translation.

## Ranking methods

* **Lexical** search rewards matching words. rank-bm25 BM25Plus with delta=0
  uses positive IDF even on this tiny corpus. For each distinct matching term
  add log((N+1)/df) × tf × (k1+1) / (tf + k1 × (1-b+b×length/averageLength)),
  with k1=1.5, b=0.75. df counts passages containing the term and tf counts
  occurrences. Repetition saturates; length normalization limits long-text bias.
  No match means no hit. Scores are not probabilities.
* **Semantic** search represents text by vectors. Prefix every language with
  `query: ` or `passage: ` per the model card. With unit vectors cosine similarity
  x·y/(||x|| ||y||) becomes a NumPy dot product. Batch passages once, never
  cache query vectors. Read-only float32 matrices are keyed by model ID,
  content fingerprint and immutable records (including mode and version).
  Refresh the Step 11 graph on a pack change. Restart after replacing weights.
* **Graph** matching uses linked labels, intent, document states, original IDs
  and extracted marks/income fields. It follows only typed links to rules,
  alternatives, exceptions and citations. Scores use maximum term overlap,
  explicit context weight 5 and a one-point linked-record boost. These are
  ranking heuristics, not confidence. A graph path references the original
  conditional edge, not a determination of applicability.
* **Reciprocal rank fusion** adds 1/(k+rank) per method containing a candidate,
  k=60 by default. Compact unique one-based rankings ignore repeated IDs;
  ties sort by passage ID. Raw per-method scores and ranks remain available.
  Absent hits contribute nothing. No RRF threshold is used.

```mermaid
flowchart TD
  S[Service scope] --> M[Member requirements and documents]
  M --> L[Linked rules and explicit alternatives]
  L --> D[Direct source links]
  D --> A[Canonical passage ID]
  A --> V[Verify against active graph]
  V -->|valid| C[Candidate, not proof]
  V -->|missing or mismatched| X[Withhold]
```

Shared service checks precede ranking and are repeated against graph membership
after fusion. Explicit IDs can narrow scope. Demo and approved modes never
fall back to each other. Check original wording, page, section, document,
language, mode, fictional status, pack and version. A content token match or
graph anchor is required even for semantic-only rankings. This deliberately
limits paraphrase recall and can still admit weak matches. Evidence found means
candidate relevance, not factual entailment. Other statuses: insufficient_evidence,
clarification_required, knowledge_unavailable and unsupported_request.

## Synthetic evaluation

[Cases](../evaluation/retrieval_test_cases.json) were labeled before the first run:
20 development and 26 held-out, 34 answerable and 12 requiring abstention in total.
This is a small, author-designed regression set, not blind independent validation.
The [results](../evaluation/step12_retrieval_results.json) include per-case IDs,
per-language and split breakdowns. Metric triples are numerator, denominator, ratio.
All five pipelines use the same scope, abstention and evidence checks; even
semantic-only is **not** unrestricted nearest-neighbor search.

| Pipeline | Hit@1 | Hit@3 | P@3 | Recall@3 | MRR | Held-out Hit@1 | Mean / median / P95 ms |
|---|---:|---:|---:|---:|---:|---:|---|
| BM25 |31/34|34/34|42/102|34/34|32.5/34|17/18|0.320 / 0.317 / 0.405|
| E5 |32/34|34/34|42/102|34/34|33/34|17/18|8.429 / 8.744 / 12.015|
| Graph |29/34|33/34|37/102|31/34|31/34|16/18|0.488 / 0.465 / 0.840|
| BM25 + graph |31/34|34/34|42/102|34/34|32.333/34|17/18|0.533 / 0.523 / 0.900|
| All three |33/34|34/34|42/102|34/34|33.5/34|18/18|8.801 / 9.723 / 11.577|

Hit counts at least one relevant source by cutoff. Precision divides relevant
top-three results by three slots per answerable question, even when fewer returned.
Only 42 relevant labels exist across 102 slots, limiting attainable precision.
Recall averages the fraction of each question's relevant set recovered. MRR
averages reciprocal first relevant rank over the full filtered ranking, zero for
a miss. All pipelines withheld evidence on 12/12 unanswerable cases (including
clarification and unsupported requests). Out-of-scope citations / scoped citations:
0/60 graph, 0/70 each other method. Intact citations / returned citations:
66/66 graph, 79/79 each other method. These are top-three checks, not entailment.

Full hybrid Hit@1: English 11/12, Hindi 11/11, mixed/Romanized 11/11.
Case 1 ranked src-actions before src-documents for a general document list.
Graph alone missed case 33 (guide overview); E5 ranked the exception above the
document passage on case 37. Additional returned sources can be irrelevant.
Prefer full fusion for first-result quality here, BM25 for latency, BM25 plus
graph for offline fallback with paths. Differences of one or two cases are small.

## Cost

Local CPU, real E5, one fresh process with existing local weights. First graph
4.131 ms, corpus 3.034 ms, BM25 0.184 ms, encoder load including imports
8740.804 ms, passage encoding 347.020 ms. Warm component medians over three
batches of ten calls on “income certificate”: BM25 0.01844 ms, graph 0.09135 ms,
E5 including query inference 9.07749 ms, fusion 0.00438 ms. End-to-end table
times one warmed top-three call per case including early exits; a separate full
ranking checks the top three and supplies MRR. Component samples are not additive.

N passages, D dimensions, Q query tokens, K requested results, T corpus tokens,
V graph nodes and E edges. BM25 build O(T), query O(QN) plus sorting, O(N)
scratch. Full lexical model approximately 39,684 bytes via recursive Python
object sizing (excludes corpus, scoped caches and graph). E5 indexing adds
batched transformer inference and O(ND) storage: 8×384×4 = 12,288 bytes.
Weights alone 470,641,600 bytes on disk; not a RAM estimate. Query encoder
inference depends on sequence length (attention quadratic); cosine O(ND),
masked matrix copy up to O(ND) temporary plus scores. Fingerprinting scans
corpus bytes. Graph matching scans scoped labels and performs bounded lookups;
each permitted BFS can cost O(V+E) time and O(V) scratch, repeated per matched
link. RRF across three complete rankings uses O(N) scores, O(N log N) sorting.
Returned evidence O(K) references plus text and paths; diagnostic rankings O(N).
No production scaling claim.

A future LangGraph workflow could route clarification, retrieve references,
check applicability separately and review citations before any answer generation.
None of that orchestration is implemented here.
