# Motor Claims frontend

Start the existing FastAPI app from `Server` with `python -m uvicorn src.main:app --port 8000`. Use the backend's existing dependencies and environment configuration.

In a second terminal, run from `frontend`:

```powershell
python -m pip install -r requirements.txt
# If .env is missing after checkout:
Copy-Item .env.example .env
python -m streamlit run app.py
```

Set `BACKEND_URL` in `.env` if FastAPI runs at a different address.

- `/user` supports user ID registration, policy chat with a retrieval filter, claim registration, and lookup by claim ID. The browser stores the user ID in local storage. The visible chat transcript lasts for the current Streamlit session.
- `/admin` shows a searchable claim inbox. Choose **Start processing** on a claim to open its assessment. Use **Approve claim** or **Reject claim** to finish the review. Choose **Back to claims** to return to the inbox and **View decision** to reopen a completed review.
