"""End-to-end API test script.

Tests the full backend API flow against a running server.
Run with: python tests/test_api_e2e.py

Requires:
  - Backend running at http://localhost:8000
  - PostgreSQL running
  - Valid GEMINI_API_KEY or ANTHROPIC_API_KEY in .env
"""

import httpx
import sys
import json
import time

BASE = "http://localhost:8000"
PASS = 0
FAIL = 0


def ok(name: str, detail: str = ""):
    global PASS
    PASS += 1
    print(f"  PASS  {name}" + (f" — {detail}" if detail else ""))


def fail(name: str, detail: str = ""):
    global FAIL
    FAIL += 1
    print(f"  FAIL  {name}" + (f" — {detail}" if detail else ""))


def test_health():
    print("\n--- Health Check ---")
    r = httpx.get(f"{BASE}/api/health", timeout=5)
    if r.status_code == 200 and r.json().get("status") == "ok":
        ok("GET /api/health", f"{r.status_code}")
    else:
        fail("GET /api/health", f"{r.status_code} {r.text}")


def test_register() -> str | None:
    print("\n--- Auth: Register ---")
    r = httpx.post(f"{BASE}/api/auth/register", json={
        "email": f"test-{int(time.time())}@example.com",
        "name": "Test User",
        "google_token": "fake-google-token-for-testing",
    }, timeout=10)

    if r.status_code != 200:
        fail("POST /api/auth/register", f"{r.status_code} {r.text[:200]}")
        return None

    data = r.json()
    token = data.get("access_token")
    user = data.get("user")

    if not token:
        fail("Register: no access_token")
        return None
    ok("Register: got access_token")

    if not user or not user.get("id"):
        fail("Register: no user.id")
        return None
    ok("Register: got user", f"id={user['id']}, email={user['email']}")

    if "has_notion" not in user:
        fail("Register: missing has_notion field")
    else:
        ok("Register: has_notion field present", f"has_notion={user['has_notion']}")

    return token


def test_tasks_crud(token: str):
    print("\n--- Tasks: CRUD ---")
    headers = {"Authorization": f"Bearer {token}"}

    # List (empty)
    r = httpx.get(f"{BASE}/api/tasks", headers=headers, timeout=5)
    if r.status_code == 200:
        ok("GET /api/tasks (empty)", f"count={len(r.json())}")
    else:
        fail("GET /api/tasks", f"{r.status_code} {r.text[:200]}")
        return

    # Create
    r = httpx.post(f"{BASE}/api/tasks", headers=headers, json={
        "title": "Test task: buy groceries",
        "gtd_type": "next_action",
        "status": "not_started",
        "due_date": "2026-03-25",
        "context": "@errands",
    }, timeout=10)

    if r.status_code != 200:
        fail("POST /api/tasks", f"{r.status_code} {r.text[:200]}")
        return

    task = r.json()
    task_id = task.get("id")
    if not task_id:
        fail("Create task: no id in response")
        return
    ok("POST /api/tasks", f"id={task_id}")

    # Verify camelCase response
    if "gtdType" in task:
        ok("Response uses camelCase", f"gtdType={task['gtdType']}")
    elif "gtd_type" in task:
        fail("Response uses snake_case (should be camelCase)", f"gtd_type={task['gtd_type']}")
    else:
        fail("Response missing gtdType/gtd_type")

    # List (should have 1)
    r = httpx.get(f"{BASE}/api/tasks", headers=headers, timeout=5)
    tasks = r.json()
    if len(tasks) >= 1:
        ok("GET /api/tasks (after create)", f"count={len(tasks)}")
    else:
        fail("GET /api/tasks (after create)", f"expected >=1, got {len(tasks)}")

    # Filter by gtd_type
    r = httpx.get(f"{BASE}/api/tasks?gtd_type=next_action", headers=headers, timeout=5)
    if r.status_code == 200:
        ok("GET /api/tasks?gtd_type=next_action", f"count={len(r.json())}")
    else:
        fail("GET /api/tasks?gtd_type=next_action", f"{r.status_code}")

    r = httpx.get(f"{BASE}/api/tasks?gtd_type=project", headers=headers, timeout=5)
    if r.status_code == 200 and len(r.json()) == 0:
        ok("GET /api/tasks?gtd_type=project (empty)", f"count=0")
    else:
        fail("GET /api/tasks?gtd_type=project", f"{r.status_code} count={len(r.json())}")

    # Update
    r = httpx.patch(f"{BASE}/api/tasks/{task_id}", headers=headers, json={
        "status": "done",
    }, timeout=10)

    if r.status_code == 200:
        updated = r.json()
        if updated.get("status") == "done":
            ok("PATCH /api/tasks/{id}", "status=done")
        else:
            fail("PATCH /api/tasks/{id}", f"status={updated.get('status')}, expected done")
    else:
        fail("PATCH /api/tasks/{id}", f"{r.status_code} {r.text[:200]}")

    # Update non-existent
    r = httpx.patch(f"{BASE}/api/tasks/00000000-0000-0000-0000-000000000000",
                    headers=headers, json={"status": "done"}, timeout=5)
    if r.status_code == 404:
        ok("PATCH non-existent task", "404 as expected")
    else:
        fail("PATCH non-existent task", f"expected 404, got {r.status_code}")

    # Batch confirm
    r = httpx.post(f"{BASE}/api/tasks/confirm", headers=headers, json=[
        {"title": "Batch task 1", "gtd_type": "project", "status": "not_started"},
        {"title": "Batch task 2", "gtd_type": "someday_maybe", "status": "not_started"},
    ], timeout=10)

    if r.status_code == 200 and len(r.json()) == 2:
        ok("POST /api/tasks/confirm", f"created {len(r.json())} tasks")
    else:
        fail("POST /api/tasks/confirm", f"{r.status_code} {r.text[:200]}")


def test_chat_parse(token: str):
    """Test chat: brain dump → parse → clarify question."""
    print("\n--- Chat: Parse + Clarify ---")
    headers = {"Authorization": f"Bearer {token}"}

    events = []
    try:
        with httpx.stream("POST", f"{BASE}/api/chat",
                          headers=headers,
                          json={"message": "I need to buy groceries and schedule a dentist appointment", "session_id": None},
                          timeout=60) as r:
            if r.status_code != 200:
                fail("POST /api/chat", f"{r.status_code}")
                return None

            for line in r.iter_lines():
                line = line.strip()
                if line.startswith("event:"):
                    event_type = line[6:].strip()
                elif line.startswith("data:"):
                    data = json.loads(line[5:].strip())
                    events.append({"event": event_type, "data": data})
    except Exception as e:
        fail("POST /api/chat (stream)", str(e))
        return None

    if not events:
        fail("Chat: no events received")
        return None
    ok("Chat: received events", f"count={len(events)}")

    # Check for thinking event
    thinking_events = [e for e in events if e["event"] == "thinking"]
    if thinking_events:
        stages = [e["data"].get("stage") for e in thinking_events]
        ok("Chat: thinking events", f"stages={stages}")
    else:
        fail("Chat: no thinking events")

    # Check parse stage happened
    parse_thinking = [e for e in thinking_events if e["data"].get("stage") == "parse"]
    if parse_thinking:
        ok("Chat: parse stage triggered")
    else:
        fail("Chat: parse stage not triggered")

    # Check for clarify stage
    clarify_thinking = [e for e in thinking_events if e["data"].get("stage") == "clarify"]
    if clarify_thinking:
        ok("Chat: clarify stage triggered")
    else:
        fail("Chat: clarify stage not triggered (AI may have gone straight to organize)")

    # Check for tokens (streaming)
    token_events = [e for e in events if e["event"] == "token"]
    if token_events:
        ok("Chat: token streaming", f"count={len(token_events)}")
    else:
        fail("Chat: no token streaming during clarify")

    # Check for question or classified
    questions = [e for e in events if e["event"] == "question"]
    classified = [e for e in events if e["event"] == "classified"]
    if questions:
        ok("Chat: question events", f"count={len(questions)}")
        for q in questions:
            is_clear = q["data"].get("is_clear")
            item_id = q["data"].get("item_id")
            text_preview = q["data"].get("text", "")[:80]
            ok(f"  Question item_id={item_id}", f"is_clear={is_clear}, text={text_preview}...")
    if classified:
        ok("Chat: classified events", f"count={len(classified)}")
        for c in classified:
            ok(f"  Classified id={c['data'].get('id')}", f"type={c['data'].get('gtd_type')}, title={c['data'].get('title')}")

    # Check for error events
    errors = [e for e in events if e["event"] == "error"]
    if errors:
        for e in errors:
            fail("Chat: error event", e["data"].get("message", ""))
    else:
        ok("Chat: no error events")

    # Check for done event
    done_events = [e for e in events if e["event"] == "done"]
    if done_events:
        session_id = done_events[0]["data"].get("session_id")
        ok("Chat: done event", f"session_id={session_id}")
        return session_id
    else:
        fail("Chat: no done event")
        return None


def test_chat_followup(token: str, session_id: str):
    """Test chat: follow-up message resumes the chain."""
    print("\n--- Chat: Follow-up (resume chain) ---")
    headers = {"Authorization": f"Bearer {token}"}

    events = []
    try:
        with httpx.stream("POST", f"{BASE}/api/chat",
                          headers=headers,
                          json={"message": "I want to go to Costco tomorrow morning", "session_id": session_id},
                          timeout=60) as r:
            if r.status_code != 200:
                fail("POST /api/chat (follow-up)", f"{r.status_code}")
                return

            for line in r.iter_lines():
                line = line.strip()
                if line.startswith("event:"):
                    event_type = line[6:].strip()
                elif line.startswith("data:"):
                    data = json.loads(line[5:].strip())
                    events.append({"event": event_type, "data": data})
    except Exception as e:
        fail("POST /api/chat (follow-up stream)", str(e))
        return

    if not events:
        fail("Follow-up: no events received")
        return
    ok("Follow-up: received events", f"count={len(events)}")

    # Check we got some meaningful events
    event_types = [e["event"] for e in events]
    ok("Follow-up: event types", f"{event_types}")

    errors = [e for e in events if e["event"] == "error"]
    if errors:
        for e in errors:
            fail("Follow-up: error event", e["data"].get("message", ""))
    else:
        ok("Follow-up: no error events")

    done = [e for e in events if e["event"] == "done"]
    if done:
        ok("Follow-up: done event received")
    else:
        fail("Follow-up: no done event")


def test_auth_required():
    print("\n--- Auth: Protected endpoints ---")

    # No token
    r = httpx.get(f"{BASE}/api/tasks", timeout=5)
    if r.status_code in (401, 403, 422):
        ok("GET /api/tasks without token", f"{r.status_code}")
    else:
        fail("GET /api/tasks without token", f"expected 401/403/422, got {r.status_code}")

    # Bad token
    r = httpx.get(f"{BASE}/api/tasks",
                  headers={"Authorization": "Bearer invalid-token"},
                  timeout=5)
    if r.status_code in (401, 403):
        ok("GET /api/tasks with bad token", f"{r.status_code}")
    else:
        fail("GET /api/tasks with bad token", f"expected 401/403, got {r.status_code}")


def main():
    global PASS, FAIL
    print("=" * 60)
    print("BrainDump Backend — E2E API Tests")
    print(f"Server: {BASE}")
    print("=" * 60)

    # 1. Health
    test_health()

    # 2. Register
    token = test_register()
    if not token:
        print("\nCannot continue without auth token.")
        sys.exit(1)

    # 3. Auth required
    test_auth_required()

    # 4. Tasks CRUD
    test_tasks_crud(token)

    # 5. Chat (parse + clarify)
    session_id = test_chat_parse(token)

    # 6. Chat follow-up
    if session_id:
        test_chat_followup(token, session_id)

    # Summary
    print("\n" + "=" * 60)
    print(f"Results: {PASS} passed, {FAIL} failed")
    print("=" * 60)
    sys.exit(1 if FAIL > 0 else 0)


if __name__ == "__main__":
    main()
