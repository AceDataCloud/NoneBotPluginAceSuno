from urllib.parse import urlsplit

import httpx


API_BASE = "https://api.acedata.cloud"
SUBMIT_PATH = "/suno/audios"
TASK_PATH = "/suno/tasks"
DEFAULT_MODEL = "chirp-v6"


async def request(client: httpx.AsyncClient, token: str, path: str, payload: dict, *, key: str | None = None) -> dict:
    headers = {"Authorization": "Bearer " + token}
    if key is not None:
        headers["Idempotency-Key"] = key
    response = await client.post(API_BASE + path, headers=headers, json=payload)
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict):
        raise ValueError("Invalid response")
    return data


async def create_song(client: httpx.AsyncClient, token: str, prompt: str, key: str, *, model: str = DEFAULT_MODEL) -> str:
    data = await request(client, token, SUBMIT_PATH, {
        "action": "generate", "custom": False, "model": model, "prompt": prompt, "async": True,
    }, key=key)
    task_id = data.get("task_id")
    if data.get("success") is False or not isinstance(task_id, str) or not task_id.strip():
        raise ValueError("No confirmed task ID")
    return task_id


def https_url(value) -> bool:
    if not isinstance(value, str) or any(c.isspace() for c in value):
        return False
    try:
        url = urlsplit(value)
        return bool(url.scheme == "https" and url.hostname and url.username is None and url.password is None)
    except ValueError:
        return False


PENDING_STATES = {
    "accepted", "created", "in_progress", "pending", "processing", "queued", "running",
    "streaming", "submission_unknown", "submitted",
}
FAILED_STATES = {"canceled", "cancelled", "error", "failed", "rejected"}
COMPLETED_STATES = {"complete", "completed", "finished", "succeeded", "success"}


def reported_states(record: dict) -> list[str]:
    values = (record.get("status"), record.get("state"))
    return [value.strip().lower() for value in values if isinstance(value, str) and value.strip()]


def terminal_state(result: dict, inner: dict) -> tuple[str, bool]:
    states = [state for record in (inner, result) for state in reported_states(record)]
    failure = next((state for state in states if state in FAILED_STATES), None)
    if failure:
        return failure, False
    pending = next((state for state in states if state in PENDING_STATES), None)
    if pending:
        return pending, False
    if "partial_failed" in states:
        return "partial_failed", True
    if any(record.get("error") or record.get("success") is False for record in (result, inner)):
        return "failed", False
    completed = next((state for state in states if state in COMPLETED_STATES), None)
    if completed:
        return completed, True
    if not states and result.get("finished_at") is not None:
        return "completed", True
    return states[0] if states else "pending", False


async def read_song(client: httpx.AsyncClient, token: str, task_id: str) -> str:
    data = await request(client, token, TASK_PATH, {"action": "retrieve", "id": task_id})
    result = data.get("response") or {}
    if data.get("id") != task_id or not isinstance(result, dict) or result.get("task_id") not in (None, task_id):
        raise ValueError("Task identity mismatch")
    state, terminal = terminal_state(data, result)
    summary = f"任务 {task_id} · {state}"
    if not terminal:
        return summary
    rows = result.get("data")
    if not isinstance(rows, list):
        return summary
    links = []
    for row in rows:
        if not isinstance(row, dict) or row.get("success") is False or row.get("error"):
            continue
        if any(state in PENDING_STATES or state in FAILED_STATES for state in reported_states(row)):
            continue
        url = row.get("audio_url")
        if https_url(url):
            links.append(f'{row.get("title") or "音轨"}：{url}')
    return "\n".join([summary, *links])
