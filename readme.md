# Motor Insurance Claims Assistant

A motor insurance assistant with policy document Q&A, indicative repair estimates, claim intake, automated claim assessment, and an admin decision step. The project has a Streamlit frontend and a FastAPI backend. Retrieval augmented generation (RAG) answers policy questions from project documents; a LangGraph workflow assesses submitted claims.

- [Frontend application](https://agentincremental-d4iwmqtbaqfwkxh5lwdbee.streamlit.app/user)
- [Backend](https://agent-incremental.onrender.com)

## Features

- Policyholder chat with similarity, keyword, and hybrid document retrieval.
- Gemini based question classification and answer generation.
- Tool based indicative repair estimates and claim process guidance. Tool execution retries up to three times after the initial attempt and returns a fallback message if it still fails.
- Claim submission and status lookup.
- Backend-generated UUID claim IDs and repair estimates calculated from the selected vehicle, damage type, and severity.
- Policy number validation against the policies in `Server/data/rules/policies.json` during claim submission.
- A claim officer inbox with estimate details, direct rejection of new requests, assessment controls, and customer-facing officer messages.
- A supervised assessment workflow with coverage and risk worker agents, followed by a supervisor recommendation and explanation.
- An admin review step where a human records the final approve or reject decision and a customer-facing reviewer message.
- SQLite persistence for users, claims, reviews, and LangGraph checkpoints; ChromaDB persistence for document chunks.

## Architecture

```text
Streamlit frontend
  ├── Policyholder: user ID, policy chat, claim registration, claim lookup
  ├── Claim officer: claim inbox, registration, assessment start
  └── Admin: pending review inbox, assessment, final decision
          │ HTTP / JSON
          ▼
FastAPI backend
  ├── RAG chat: classify → retrieve → answer and/or call tools
  ├── Claims API and SQLite records
  └── LangGraph: load → validate → fetch policy → coverage + risk agents
                                      → supervisor → admin interrupt
```

### Policy Q&A and tools

PDF documents under `Server/data/` are loaded and split into overlapping chunks. Chunks carry a document category and source metadata and are stored in a Chroma collection named `knowledgehub`. For each chat message, Gemini classifies the topic and selects a document category (or identifies a greeting or an out of scope question). The selected retriever returns up to eight chunks:

- **Similarity** uses Chroma vector similarity.
- **Keyword** ranks the category’s chunks with BM25.
- **Hybrid** combines both result sets and removes duplicates.

The answer model can call `calculate_repair_price` for an indicative repair estimate and `guide_motor_claim_process` for claim process guidance. Estimates use the local rate card and are not claim settlements or repair authorizations.

### Supervised claim assessment

The claim workflow is checkpointed in `Server/sql_db/langgraph_checkpoints.db` and uses a thread ID derived from the claim ID.

1. `load_claim` reads the claim from SQLite.
2. `validate_claim` checks required fields and the estimated damage amount.
3. `fetch_policy_and_rules` reads policy and coverage rule JSON and looks up the policy.
4. `coverage_agent` evaluates the policy period, cancellation, policy type, and damage type.
5. `risk_agent` checks the risk indicators and returns flags and a risk level. The coverage and risk agents run in parallel.
6. `supervisor` combines both results, applies the current recommendation rules, and uses the configured Gemini model to write a short explanation. The recommendation is advisory.
7. `human_review_interrupt` pauses the graph for an admin decision. The decision, reviewer ID, and customer-facing reviewer message are saved with the claim review and claim.

The final decision comes from the admin. A model call failure returns a service error with a message asking the user to try again later.

## Role based workflow

### Policyholder

- Registers or resumes using a user ID.
- Asks policy and claim questions in chat.
- Submits incident, policy, vehicle, and damage details. The backend validates the policy number, generates a UUID claim ID, and calculates the indicative repair estimate.
- Looks up claim status by claim ID.
- Sees saved officer and reviewer messages with the claim status when available.

The browser stores the selected user ID in local storage when available. Chat transcript messages are held in the active Streamlit session.

### Claim officer

- Views and searches the claim inbox.
- Sees the calculated estimate and claim details for each request.
- Registers requests, changing status from `request` to `registered`, or rejects a request directly with a required customer-facing message.
- Adds or updates an officer message that customers can see in claim status.
- Starts assessment. The backend runs the graph and moves the claim to `under_review` when it reaches the admin pause.
- Views the assessment, but does not submit the final approve/reject decision.

### Admin

- Views claims in `under_review`.
- Reviews claim details, coverage findings, risk findings, and the supervisor recommendation.
- Records an approve or reject decision, reviewer ID, and required customer-facing message.
- The final claim status becomes `approve` or `reject`.

**Access control note:** the frontend separates these roles into different pages and the API enforces workflow status transitions. The current backend does not authenticate users or verify that a caller is actually a policyholder, officer, or admin. The role pages should not be treated as secure authorization boundaries.

### Claim statuses

```text
request → registered → under_review → approve
                                  └──→ reject
request ─────────────────────────────→ rejected (officer)
```

The officer endpoints also accept the legacy `pending` status for registration and rejection.

## API routes

All routes are served by the FastAPI app. Request and response bodies are JSON. The OpenAPI documentation is available at `/docs` when the backend is running.

| Method | Route | Purpose |
| --- | --- | --- |
| `POST` | `/auth/user` | Create or retrieve a user by `user_id`. |
| `POST` | `/chat` | Ask a question with `user_id`, `question`, and optional `filter` (`similarity`, `keyword`, or `hybrid`). |
| `POST` | `/register` | Validate a policy number and submit a claim request. The backend generates the UUID and calculates the estimate. Initial status is `request`. |
| `GET` | `/get/{claim_id}` | Look up a claim, estimate, current status, and saved customer-facing messages. |
| `GET` | `/claim/all` | List all claims. |
| `GET` | `/officer/claims` | List claims for the officer inbox. |
| `POST` | `/officer/claim/{claim_id}/register` | Register a requested or pending claim. |
| `POST` | `/officer/claim/{claim_id}/reject` | Reject a requested or pending claim with an officer message. |
| `POST` | `/officer/claim/{claim_id}/message` | Save or update a customer-facing officer message. |
| `POST` | `/process/claim/{claim_id}` | Start assessment for a registered claim or return its existing pending assessment. |
| `GET` | `/admin/claims/pending` | List claims awaiting admin review. |
| `GET` | `/admin/claim/{claim_id}/review` | Fetch an assessment paused for admin review. |
| `POST` | `/admin/claim/{claim_id}` | Resume the workflow with an admin decision and required reviewer message. |

### Request examples

Register a user:

```json
{"user_id": "customer-001"}
```

Ask a policy question:

```json
{
  "user_id": "customer-001",
  "question": "What documents should I provide for a theft claim?",
  "filter": "hybrid"
}
```

Submit a claim:

```json
{
  "user_id": "customer-001",
  "policy_number": "POLICY-5001",
  "incident_date": "2026-11-20",
  "vehicle_type": "sedan",
  "damage_type": "front_bumper",
  "severity": "moderate",
  "reported_description": "The parked vehicle was struck at the front bumper.",
  "assigned_team": "motor_assessment"
}
```

The response includes the generated `claim_id` and calculated `estimated_damage_amount`. Policy numbers that do not appear in `policies.json` are rejected with a clear validation error.

Save an officer message with `POST /officer/claim/{claim_id}/message`:

```json
{"officer_message": "Please provide clear photos of the damaged area."}
```

Record an admin decision:

```json
{
  "decision": "approve",
  "reviewer_id": "admin-001",
  "reviewer_message": "Approved after review of the assessment and supporting details."
}
```

## Repository layout

```text
Server/
  data/
    historical_claims/   Historical claim PDFs for retrieval
    policies/            Policy PDFs
    rules/               Policy, coverage, claim, and repair rate JSON
    sops/                 Standard operating procedure PDFs
  src/
    auth/                User creation
    claim/               Claim and review database operations
    config/              SQLite and Chroma configuration
    eval/                Retrieval evaluation data and runner
    langgraph/            Claim workflow state, nodes, and graph
    memory/               User chat history
    rag/                  Document ingestion, retrieval, and answer generation
    tools/                Repair estimate and claim guidance tools
    main.py               FastAPI routes and application setup
  sql_db/                 SQLite database and workflow checkpoint files
  chroma_db/              Local Chroma vector store
  requirments.txt         Backend Python dependencies (legacy spelling)
frontend/
  app.py                  Streamlit navigation
  user_panel.py           Policyholder page
  officer_panel.py        Claim officer page
  admin_panel.py          Admin review page
  api.py                  Backend HTTP client
```

## Local setup

Use Python 3.10 or later. Set the Google Gemini API credential used by LangChain in the environment, and optionally set `GEMINI_MODEL` to choose the model. The code defaults to `gemini-3.5-flash-lite` when `GEMINI_MODEL` is unset.

### Backend

From the repository root:

```bash
cd Server
python -m pip install -r requirments.txt
```

Set the required Gemini API credential in `Server/.env` or your shell environment. Build or refresh the local vector database once:

```bash
python -m src.rag.rag_pipeline
```

Start the API in a separate command from the `Server` directory:

```bash
python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

The API docs are at `http://localhost:8000/docs`.

### Frontend

In a second terminal, from the repository root:

```bash
cd frontend
python -m pip install -r requirements.txt
```

Create `frontend/.env` with the backend address:

```env
BACKEND_URL=http://localhost:8000
```

Run Streamlit:

```bash
python -m streamlit run app.py
```

The frontend has Policyholder, Claim officer, and Admin review pages in its sidebar.

## Evaluation

`Server/src/eval/` contains a golden question dataset, an evaluation runner, and recorded results. The evaluation focuses on retrieval quality with Recall@5, mean reciprocal rank (MRR), and context precision. Follow the instructions in `Server/src/eval/README.md` to run it after ingesting the documents.

## Current implementation notes

- Coverage and risk assessments are rule based. The supervisor uses Gemini for the assessment explanation, while the final decision is made by the admin.
- `coverage_rules.json` is loaded into workflow state; the current coverage node also contains explicit decision checks in Python.
- User IDs are identifiers rather than passwords or authentication credentials.
- The SQL and Chroma databases are local files by default; they are not managed cloud databases.
- The model, Google API quota, and network availability affect chat, indexing, and supervisor explanations.
