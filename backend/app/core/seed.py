import os

from sqlalchemy.orm import Session

from app.core.database import SessionLocal, init_db
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.contribution import ContributionIngestRequest
from app.schemas.handoff import HandoffCreateRequest
from app.schemas.workspace import WorkspaceCreate
from app.services.handoff_service import HandoffService
from app.services.ingestion_service import IngestionService
from app.services.workspace_service import WorkspaceService


def seed_if_empty(db: Session) -> bool:
    """Populate realistic workspaces via the real ingestion pipeline when DB is empty."""
    if WorkspaceRepository(db).list_all():
        return False

    ws_service = WorkspaceService(db)
    ingest_service = IngestionService(db)
    handoff_service = HandoffService(db)

    # Workspace 1: Real software engineering project with cross-AI contributions & supersede
    ws1 = ws_service.create_workspace(
        WorkspaceCreate(
            name="RouteWise Logistics Platform",
            description="ASP.NET Core + React route optimization platform with shared decisions across ChatGPT, Claude, and Gemini.",
        )
    )

    ingest_service.ingest_text(
        ws1.id,
        ContributionIngestRequest(
            source_platform="chatgpt",
            title="Initial architecture & database selection",
            raw_content=(
                "User: Proyek RouteWise adalah aplikasi optimasi rute pengiriman untuk manajemen armada harian.\n"
                "User: Kita diputuskan pakai database MySQL untuk menyimpan tabel rute dan pengiriman.\n"
                "User: Backend utama menggunakan ASP.NET Core Web API dengan pemisahan Controller-Service-Repository.\n"
                "User: Hindari tampilan penuh warna neon; gunakan layout padat dan bersih seperti Linear.\n"
                "User: TODO: tambahkan validasi JWT refresh token pada endpoint autentikasi.\n"
            ),
        ),
    )

    ingest_service.ingest_text(
        ws1.id,
        ContributionIngestRequest(
            source_platform="claude",
            title="Database migration revision & export requirements",
            raw_content=(
                "User: Setelah review integrasi kampus, kita pindah dari MySQL ke SQL Server untuk database utama.\n"
                "User: Pastikan semua endpoint mengembalikan format error JSON yang konsisten dengan HTTP status code standar.\n"
                "User: TODO: buat skrip migrasi tabel rute dan unit test untuk kalkulasi jarak.\n"
            ),
        ),
    )

    handoff_service.generate_handoff(
        ws1.id,
        HandoffCreateRequest(
            query="Lanjutkan implementasi koneksi SQL Server dan unit test autentikasi JWT",
            top_k=6,
        ),
    )

    # Workspace 2: Career & interview prep workspace
    ws2 = ws_service.create_workspace(
        WorkspaceCreate(
            name="Enrichment Internship Prep",
            description="Full Stack & Application Developer technical interview notes, system design, and portfolio checklist.",
        )
    )

    ingest_service.ingest_text(
        ws2.id,
        ContributionIngestRequest(
            source_platform="gemini",
            title="Portfolio positioning & technical focus",
            raw_content=(
                "User: Target utama adalah posisi Full Stack / Application Developer untuk program Enrichment 1 tahun.\n"
                "User: Kita diputuskan menonjolkan kombinasi Python FastAPI, React TypeScript, SQLite, dan TF-IDF retrieval.\n"
                "User: Selalu jelaskan trade-off arsitektur secara ringkas saat ditanya di technical interview.\n"
                "User: TODO: lengkapi diagram arsitektur dan contoh API request di README GitHub.\n"
            ),
        ),
    )

    return True


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        seeded = seed_if_empty(db)
        print("Seeded initial workspaces." if seeded else "Database already contains workspaces; skipped seeding.")
    finally:
        db.close()


if __name__ == "__main__":
    if "PYTEST_CURRENT_TEST" not in os.environ:
        main()
