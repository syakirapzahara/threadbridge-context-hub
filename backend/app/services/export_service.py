import io
import json

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.repositories.contribution_repository import ContributionRepository
from app.repositories.memory_repository import MemoryRepository
from app.services.memory_service import memory_to_response
from app.services.workspace_service import WorkspaceService


class ExportService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.workspace_service = WorkspaceService(db)
        self.memory_repo = MemoryRepository(db)
        self.contribution_repo = ContributionRepository(db)

    def export_workspace(self, workspace_id: int, export_format: str) -> tuple[bytes, str, str]:
        workspace = self.workspace_service.get_workspace(workspace_id)
        memories = [
            memory_to_response(m) for m in self.memory_repo.list_by_workspace(workspace_id)
        ]
        raw_tokens = self.contribution_repo.total_raw_tokens(workspace_id)
        safe_slug = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in workspace.name.lower()).strip("_") or "workspace"

        fmt = export_format.lower().strip()
        if fmt == "json":
            payload = {
                "workspace": {
                    "id": workspace.id,
                    "name": workspace.name,
                    "description": workspace.description,
                    "total_raw_tokens": raw_tokens,
                },
                "memories": [m.model_dump(mode="json") for m in memories],
            }
            return (
                json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8"),
                "application/json",
                f"{safe_slug}_context.json",
            )

        if fmt == "md":
            lines = [
                f"# {workspace.name} — ThreadBridge Context Export",
                "",
                workspace.description or "No description provided.",
                "",
                f"- Total raw tokens ingested: `{raw_tokens}`",
                f"- Total memory cards: `{len(memories)}`",
                "",
            ]
            for status_group, heading in [("active", "Active Memory"), ("superseded", "Superseded History")]:
                subset = [m for m in memories if m.status == status_group]
                if not subset:
                    continue
                lines.append(f"## {heading}")
                lines.append("")
                for m in subset:
                    pin = " [PINNED]" if m.is_pinned else ""
                    tags = f" `{'`, `'.join(m.tags)}`" if m.tags else ""
                    extra = f" *(Superseded by #{m.superseded_by_id}: {m.supersede_reason})*" if m.superseded_by_id else ""
                    lines.append(f"- **[{m.category.upper()}]** {m.content}{pin}{tags}{extra}")
                lines.append("")

            return (
                "\n".join(lines).strip().encode("utf-8"),
                "text/markdown; charset=utf-8",
                f"{safe_slug}_context.md",
            )

        if fmt == "xlsx":
            try:
                from openpyxl import Workbook
            except ImportError as exc:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Excel export requires the 'openpyxl' package.",
                ) from exc

            wb = Workbook()
            summary_ws = wb.active
            summary_ws.title = "Summary"
            summary_ws.append(["Field", "Value"])
            summary_ws.append(["Workspace", workspace.name])
            summary_ws.append(["Description", workspace.description])
            summary_ws.append(["Total Raw Tokens", raw_tokens])
            summary_ws.append(["Active Memories", sum(1 for m in memories if m.status == "active")])
            summary_ws.append(["Superseded Memories", sum(1 for m in memories if m.status == "superseded")])

            mem_ws = wb.create_sheet(title="Memories")
            mem_ws.append(
                ["ID", "Category", "Status", "Pinned", "Title", "Content", "Tags", "Superseded By", "Reason", "Tokens"]
            )
            for m in memories:
                mem_ws.append(
                    [
                        m.id,
                        m.category,
                        m.status,
                        "Yes" if m.is_pinned else "No",
                        m.title,
                        m.content,
                        ", ".join(m.tags),
                        m.superseded_by_id or "",
                        m.supersede_reason or "",
                        m.token_count,
                    ]
                )

            buffer = io.BytesIO()
            wb.save(buffer)
            return (
                buffer.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                f"{safe_slug}_context.xlsx",
            )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported export format. Use one of: md, json, xlsx.",
        )
