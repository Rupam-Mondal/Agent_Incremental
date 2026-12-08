# Retrieval evaluation

This folder is intentionally independent from FastAPI. It evaluates the three
existing retrieval modes against a small hand-written golden set based on the
PDFs in `data/`.

Run it from the project root after indexing the PDFs:

```powershell
python -m src.eval.run_evaluation
```

The command writes `src/eval/evaluation_results.md`. Each golden example names
the expected source document and page. Retrieval is filtered to the expected
document type, just as the application filters retrieval after classification.

Metrics:

- **Recall@K**: whether an expected source page appears in the first K chunks.
- **MRR**: reciprocal rank of the first expected source page.
- **Context precision@K**: fraction of the first K chunks that come from an
  expected source page.

`GEMINI_MODEL` is used by the answer-generation code. The evaluator itself does
not call a chat model; it evaluates retrieval only. Embeddings continue to use
the embedding-specific `gemini-embedding-001` model.
