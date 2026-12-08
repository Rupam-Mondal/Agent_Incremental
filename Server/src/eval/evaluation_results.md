# Retrieval evaluation results

Generated: 2026-12-09T00:08:19+05:30
Golden questions: 8
K: 5

| Retriever | Recall@5 | MRR | Context precision@5 |
| --- | ---: | ---: | ---: |
| similarity | 1.000 | 1.000 | 0.625 |
| keyword | 1.000 | 0.844 | 0.500 |
| hybrid | 1.000 | 1.000 | 0.625 |

## Per-question first relevant rank

| Question ID | Similarity | Keyword | Hybrid |
| --- | ---: | ---: | ---: |
| claim-reporting-window | 1 | 4 | 1 |
| theft-reporting-window | 1 | 1 | 1 |
| cashless-eligibility | 1 | 1 | 1 |
| theft-settlement-sla | 1 | 2 | 1 |
| comprehensive-coverage | 1 | 1 | 1 |
| break-in-inspection | 1 | 1 | 1 |
| ncb-maximum | 1 | 1 | 1 |
| renewal-documents | 1 | 1 | 1 |

A relevant chunk has the expected `document_id` and original PDF `page`. The evaluator deliberately does not use an LLM so the results measure retrieval only.
