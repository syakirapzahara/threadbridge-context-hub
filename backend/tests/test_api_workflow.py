from fastapi.testclient import TestClient


def test_end_to_end_ingest_supersede_handoff_export_and_chat(client: TestClient) -> None:
    # 1. Create workspace
    ws = client.post(
        "/api/v1/workspaces",
        json={
            "name": "RouteWise Migration",
            "description": "Shared architecture context across ChatGPT, Claude, and Gemini.",
        },
    ).json()
    ws_id = ws["id"]

    # 2. First chat contribution (ChatGPT) introduces MySQL decision + preference + open task
    ingest_1 = client.post(
        f"/api/v1/workspaces/{ws_id}/contributions/ingest",
        json={
            "source_platform": "chatgpt",
            "title": "Initial backend architecture",
            "raw_content": (
                "User: Kita diputuskan pakai database MySQL untuk menyimpan data transaksi.\n"
                "User: Hindari gradien ungu neon di tampilan frontend.\n"
                "User: TODO: buat dokumentasi Swagger untuk semua endpoint.\n"
            ),
        },
    )
    assert ingest_1.status_code == 201
    body_1 = ingest_1.json()
    assert len(body_1["extracted_memories"]) >= 3
    assert body_1["superseded_conflicts"] == []

    # 3. Second chat contribution (Claude) switches MySQL -> SQL Server
    ingest_2 = client.post(
        f"/api/v1/workspaces/{ws_id}/contributions/ingest",
        json={
            "source_platform": "claude",
            "title": "Database revision to SQL Server",
            "raw_content": (
                "User: Kita pindah dari MySQL ke SQL Server supaya selaras dengan standar kampus.\n"
            ),
        },
    )
    assert ingest_2.status_code == 201
    body_2 = ingest_2.json()
    assert len(body_2["superseded_conflicts"]) == 1
    superseded_id = body_2["superseded_conflicts"][0]["superseded_memory_id"]

    # Verify old MySQL memory is now marked superseded
    superseded_list = client.get(
        f"/api/v1/workspaces/{ws_id}/memories?status=superseded"
    ).json()
    assert any(m["id"] == superseded_id and m["superseded_by_id"] is not None for m in superseded_list)

    # 4. Generate 1-click Handoff Pack — must exclude superseded MySQL decision
    handoff_resp = client.post(
        f"/api/v1/workspaces/{ws_id}/handoff",
        json={"query": "Lanjutkan desain database SQL Server dan endpoint Swagger", "top_k": 5},
    )
    assert handoff_resp.status_code == 201
    handoff = handoff_resp.json()
    assert superseded_id not in handoff["selected_memory_ids"]
    assert "SQL Server" in handoff["generated_prompt"]
    assert handoff["handoff_tokens"] > 0

    # 5. Test conflict resolution undo (restore active)
    restore_resp = client.post(
        f"/api/v1/memories/{superseded_id}/resolve-conflict",
        json={"action": "restore_active"},
    )
    assert restore_resp.status_code == 200
    assert restore_resp.json()["status"] == "active"
    assert restore_resp.json()["superseded_by_id"] is None

    # 6. Test exports (md, json, xlsx)
    for fmt, expected_ct in [
        ("md", "text/markdown"),
        ("json", "application/json"),
        ("xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    ]:
        exp = client.get(f"/api/v1/workspaces/{ws_id}/export?format={fmt}")
        assert exp.status_code == 200
        assert expected_ct in exp.headers["content-type"]
        assert len(exp.content) > 20

    # 7. Test deterministic local chat (no API key required)
    chat_resp = client.post(
        f"/api/v1/workspaces/{ws_id}/chat",
        json={
            "message": "Database apa yang kita pakai sekarang dan apa tugas terbukanya?",
            "provider": "local",
        },
    )
    assert chat_resp.status_code == 201
    chat_body = chat_resp.json()
    assert chat_body["fallback_used"] is False
    assert chat_body["assistant_message"]["provider"] == "local"
    assert "SQL Server" in chat_body["assistant_message"]["content"]
