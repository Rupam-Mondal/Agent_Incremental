import os
from pathlib import Path
from urllib.parse import quote, urlsplit

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().with_name(".env"))


class ApiError(Exception):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


def request(method: str, path: str, **payload) -> dict:
    base = os.getenv("BACKEND_URL", "").strip().rstrip("/")
    parsed = urlsplit(base)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ApiError("Set BACKEND_URL in frontend/.env to the FastAPI server URL.")

    try:
        response = requests.request(method, f"{base}{path}", json=payload or None, timeout=(5, 120))
    except requests.Timeout as error:
        raise ApiError("The backend timed out. The request may still be processing.") from error
    except requests.RequestException as error:
        raise ApiError("Could not reach the claims backend. Check that it is running.") from error

    try:
        result = response.json()
    except ValueError:
        result = {}
    if not isinstance(result, dict):
        result = {}
    if not 200 <= response.status_code < 300 or result.get("success") is not True:
        detail = result.get("detail") or result.get("message") or result.get("data")
        if isinstance(detail, list):
            detail = " · ".join(
                f"{item['loc'][-1]} — {item['msg']}"
                for item in detail
                if isinstance(item, dict) and item.get("loc") and item.get("msg")
            )
        if not isinstance(detail, str) or not detail:
            detail = f"The backend returned an unexpected response (HTTP {response.status_code})."
        raise ApiError(detail, response.status_code)
    return result


def claim_path(claim_id: str) -> str:
    return quote(claim_id, safe="")


def list_claims() -> list[dict]:
    try:
        return request("GET", "/claim/all")["data"]
    except ApiError as error:
        if error.status == 200 and str(error) == "There are no claims, registered in database":
            return []
        raise
