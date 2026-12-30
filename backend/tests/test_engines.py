import json

from app.engines import (
    DeterministicMemoryExtractor,
    ExtractedMemoryDraft,
    MemoryRecord,
    build_handoff_pack,
    detect_decision_conflicts,
    parse_chat_content,
    retrieve_relevant_memories,
)


def test_parse_chat_content_handles_speaker_turns() -> None:
    raw = """
    User: Kita pakai FastAPI dan SQLite untuk backend proyek ini.
    ChatGPT: Baik, FastAPI dengan SQLAlchemy sangat cocok untuk arsitektur berlapis.
    User: Jangan gunakan gradien neon di UI.
    """
    parsed = parse_chat_content(raw)

    assert parsed.detected_format == "text"
    assert len(parsed.turns) == 3
    assert parsed.turns[0].role == "user"
    assert parsed.turns[1].role == "assistant"
    assert parsed.raw_token_count > 0


def test_parse_chat_content_handles_json_exports() -> None:
    payload = json.dumps(
        {
            "messages": [
                {"role": "user", "content": "We decided to use React with TypeScript."},
                {"role": "assistant", "content": "Noted. Next step: configure Tailwind CSS."},
            ]
        }
    )
    parsed = parse_chat_content(payload, filename="claude_export.json")

    assert parsed.detected_format == "json"
    assert len(parsed.turns) == 2
    assert parsed.turns[0].role == "user"
    assert parsed.turns[1].role == "assistant"


def test_extractor_classifies_categories_and_filters_filler() -> None:
    raw = """
    User: Halo!
    User: Kita diputuskan pakai FastAPI dengan SQLite untuk penyimpanan lokal.
    User: Hindari penggunaan gradien ungu neon di tampilan frontend.
    User: TODO: tambahkan endpoint ekspor Markdown dan Excel.
    User: Proyek ini ditujukan untuk persiapan magang Software Engineering 1 tahun di BINUS.
    Assistant: Terima kasih, siap!
    """
    parsed = parse_chat_content(raw)
    drafts = DeterministicMemoryExtractor().extract(parsed)

    categories = {draft.category for draft in drafts}
    assert "decision" in categories
    assert "preference" in categories
    assert "open_task" in categories
    assert "fact" in categories
    assert all("halo" not in draft.content.lower() for draft in drafts)
    assert all("terima kasih" not in draft.content.lower() for draft in drafts)


def test_conflict_detector_flags_superseded_database_decision() -> None:
    existing = [
        MemoryRecord(
            id=1,
            category="decision",
            title="Database MySQL",
            content="Backend utama proyek menggunakan database MySQL untuk menyimpan transaksi.",
            tags=["mysql"],
            status="active",
        ),
        MemoryRecord(
            id=2,
            category="decision",
            title="Frontend React",
            content="Frontend dibangun menggunakan React dan TypeScript.",
            tags=["react", "typescript"],
            status="active",
        ),
    ]
    new_draft = ExtractedMemoryDraft(
        category="decision",
        title="Pindah ke SQL Server",
        content="Kita pindah dari MySQL ke SQL Server agar selaras dengan standar kampus.",
        tags=["sql-server"],
    )

    conflicts = detect_decision_conflicts(new_draft, existing)

    assert len(conflicts) == 1
    assert conflicts[0].existing_memory_id == 1
    assert "database" in conflicts[0].reason.lower()


def test_retriever_ranks_relevant_active_memories_and_ignores_superseded() -> None:
    memories = [
        MemoryRecord(
            id=1,
            category="decision",
            title="Old DB",
            content="Gunakan database MySQL untuk penyimpanan.",
            tags=["mysql"],
            status="superseded",
        ),
        MemoryRecord(
            id=2,
            category="decision",
            title="Active DB",
            content="Gunakan SQL Server dan SQLAlchemy untuk query database transaksi.",
            tags=["sql-server", "sqlalchemy"],
            status="active",
        ),
        MemoryRecord(
            id=3,
            category="preference",
            title="UI Minimalis",
            content="Hindari warna neon, gunakan desain minimalis seperti Linear.",
            tags=["tailwind"],
            status="active",
            is_pinned=True,
        ),
        MemoryRecord(
            id=4,
            category="fact",
            title="Deployment",
            content="Frontend akan di-deploy ke Vercel dengan environment variable API.",
            tags=["deployment"],
            status="active",
        ),
    ]

    results = retrieve_relevant_memories(
        "Bagaimana skema query database SQL Server di backend?",
        memories,
        top_k=3,
    )

    returned_ids = [item.memory.id for item in results]
    assert 1 not in returned_ids  # superseded memory must be excluded
    assert returned_ids[0] == 2  # SQL Server decision should rank #1


def test_handoff_builder_assembles_sections_and_calculates_token_savings() -> None:
    memories = [
        MemoryRecord(
            id=10,
            category="decision",
            title="Backend FastAPI",
            content="Backend menggunakan FastAPI dengan arsitektur Router-Service-Repository.",
            tags=["fastapi"],
            status="active",
        ),
        MemoryRecord(
            id=11,
            category="preference",
            title="Zero API Key Mode",
            content="Wajib mendukung mode lokal deterministik tanpa API key.",
            tags=["python"],
            status="active",
            is_pinned=True,
        ),
        MemoryRecord(
            id=12,
            category="open_task",
            title="Tambah export Excel",
            content="TODO: buat endpoint export Excel dan Markdown.",
            tags=["api"],
            status="active",
        ),
    ]

    retrieved = retrieve_relevant_memories("Buat endpoint FastAPI berikutnya", memories, top_k=5)
    pack = build_handoff_pack(
        workspace_name="ThreadBridge",
        workspace_description="Cross-AI shared context hub.",
        query="Lanjutkan implementasi endpoint FastAPI untuk ingestion.",
        retrieved_memories=retrieved,
        raw_context_tokens=2400,
    )

    assert "# ThreadBridge Context Handoff" in pack.generated_prompt
    assert "## Active Technical Decisions" in pack.generated_prompt
    assert "## Preferences & Constraints" in pack.generated_prompt
    assert "## Open Tasks" in pack.generated_prompt
    assert "[PINNED]" in pack.generated_prompt
    assert pack.handoff_tokens < 2400
    assert pack.tokens_saved > 0
    assert pack.saved_percentage > 50.0
