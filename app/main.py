"""FastAPI application for Incident Response Dashboard."""

import csv
import io
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from .database import CATEGORIES, DEFAULT_DB_PATH, SEVERITIES, STATUSES, get_connection, init_db
from .models import IncidentCreate, StatusUpdate, TimelineActionCreate

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


def create_app(db_path: Optional[Path] = None, seed_demo: bool = True) -> FastAPI:
    active_db = Path(db_path or DEFAULT_DB_PATH)
    init_db(active_db, seed_demo=seed_demo)

    app = FastAPI(title="Incident Response Dashboard", version="1.0.0")

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; frame-ancestors 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/", include_in_schema=False)
    def serve_index():
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/meta")
    def get_meta():
        return {"categories": CATEGORIES, "severities": SEVERITIES, "statuses": STATUSES}

    @app.get("/api/stats")
    def get_stats():
        conn = get_connection(active_db)
        try:
            rows = conn.execute("SELECT severity, status, category FROM incidents").fetchall()
        finally:
            conn.close()

        by_severity = {s: 0 for s in SEVERITIES}
        by_status = {s: 0 for s in STATUSES}
        by_category = {c: 0 for c in CATEGORIES}
        for r in rows:
            if r["severity"] in by_severity:
                by_severity[r["severity"]] += 1
            if r["status"] in by_status:
                by_status[r["status"]] += 1
            if r["category"] in by_category:
                by_category[r["category"]] += 1

        return {
            "total": len(rows),
            "open_active": sum(1 for r in rows if r["status"] in ("OPEN", "INVESTIGATING", "CONTAINED")),
            "by_severity": by_severity,
            "by_status": by_status,
            "by_category": by_category,
        }

    @app.get("/api/incidents")
    def list_incidents(
        q: Optional[str] = Query(default=None),
        category: Optional[str] = Query(default=None),
        severity: Optional[str] = Query(default=None),
        status: Optional[str] = Query(default=None),
    ):
        sql = "SELECT * FROM incidents WHERE 1=1"
        params: List = []
        if q:
            sql += " AND (LOWER(title) LIKE ? OR LOWER(description) LIKE ? OR LOWER(evidence) LIKE ? OR LOWER(assignee) LIKE ? OR LOWER(code) LIKE ?)"
            like = f"%{q.strip().lower()}%"
            params.extend([like, like, like, like, like])
        if category:
            sql += " AND category = ?"
            params.append(category)
        if severity:
            sql += " AND severity = ?"
            params.append(severity.upper())
        if status:
            sql += " AND status = ?"
            params.append(status.upper())

        sql += " ORDER BY id DESC"

        conn = get_connection(active_db)
        try:
            rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
        finally:
            conn.close()
        return {"items": rows, "count": len(rows)}

    @app.post("/api/incidents", status_code=201)
    def create_incident(payload: IncidentCreate):
        now = datetime.now().isoformat(timespec="seconds")
        conn = get_connection(active_db)
        try:
            next_num = (conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM incidents").fetchone()[0])
            code = f"INC-{datetime.now().year}-{next_num:04d}"
            cur = conn.execute(
                """
                INSERT INTO incidents (code, title, category, severity, status, occurred_at, assignee, description, evidence, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    code,
                    payload.title.strip(),
                    payload.category,
                    payload.severity,
                    payload.status,
                    payload.occurred_at.strip(),
                    payload.assignee.strip(),
                    payload.description.strip(),
                    payload.evidence.strip(),
                    now,
                    now,
                ),
            )
            inc_id = cur.lastrowid
            conn.execute(
                """
                INSERT INTO timeline_events (incident_id, action_type, author, notes, created_at)
                VALUES (?, 'CREATED', ?, ?, ?)
                """,
                (
                    inc_id,
                    payload.assignee.strip(),
                    f"Incidente aberto ({payload.category} / {payload.severity}).",
                    now,
                ),
            )
            conn.commit()
            created = dict(conn.execute("SELECT * FROM incidents WHERE id = ?", (inc_id,)).fetchone())
        finally:
            conn.close()
        return created

    @app.get("/api/incidents/{incident_id}")
    def get_incident_detail(incident_id: int):
        conn = get_connection(active_db)
        try:
            inc = conn.execute("SELECT * FROM incidents WHERE id = ?", (incident_id,)).fetchone()
            if not inc:
                raise HTTPException(status_code=404, detail="Incident not found.")
            timeline = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM timeline_events WHERE incident_id = ? ORDER BY id ASC",
                    (incident_id,),
                ).fetchall()
            ]
        finally:
            conn.close()
        data = dict(inc)
        data["timeline"] = timeline
        return data

    @app.patch("/api/incidents/{incident_id}/status")
    def update_incident_status(incident_id: int, payload: StatusUpdate):
        now = datetime.now().isoformat(timespec="seconds")
        conn = get_connection(active_db)
        try:
            inc = conn.execute("SELECT * FROM incidents WHERE id = ?", (incident_id,)).fetchone()
            if not inc:
                raise HTTPException(status_code=404, detail="Incident not found.")
            old_status = inc["status"]
            conn.execute(
                "UPDATE incidents SET status = ?, updated_at = ? WHERE id = ?",
                (payload.status, now, incident_id),
            )
            note = payload.notes.strip() or f"Status alterado de {old_status} para {payload.status}."
            conn.execute(
                """
                INSERT INTO timeline_events (incident_id, action_type, author, notes, created_at)
                VALUES (?, 'STATUS_CHANGE', ?, ?, ?)
                """,
                (incident_id, payload.author.strip(), f"[{old_status} -> {payload.status}] {note}", now),
            )
            conn.commit()
            updated = dict(conn.execute("SELECT * FROM incidents WHERE id = ?", (incident_id,)).fetchone())
        finally:
            conn.close()
        return updated

    @app.post("/api/incidents/{incident_id}/actions", status_code=201)
    def add_response_action(incident_id: int, payload: TimelineActionCreate):
        now = datetime.now().isoformat(timespec="seconds")
        conn = get_connection(active_db)
        try:
            inc = conn.execute("SELECT id FROM incidents WHERE id = ?", (incident_id,)).fetchone()
            if not inc:
                raise HTTPException(status_code=404, detail="Incident not found.")
            cur = conn.execute(
                """
                INSERT INTO timeline_events (incident_id, action_type, author, notes, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (incident_id, payload.action_type.strip().upper(), payload.author.strip(), payload.notes.strip(), now),
            )
            conn.execute("UPDATE incidents SET updated_at = ? WHERE id = ?", (now, incident_id))
            conn.commit()
            event = dict(conn.execute("SELECT * FROM timeline_events WHERE id = ?", (cur.lastrowid,)).fetchone())
        finally:
            conn.close()
        return event

    @app.get("/api/reports/export")
    def export_report(format: str = Query(default="json")):
        conn = get_connection(active_db)
        try:
            incidents = [dict(r) for r in conn.execute("SELECT * FROM incidents ORDER BY id DESC").fetchall()]
            for inc in incidents:
                inc["timeline"] = [
                    dict(t)
                    for t in conn.execute(
                        "SELECT * FROM timeline_events WHERE incident_id = ? ORDER BY id ASC", (inc["id"],)
                    ).fetchall()
                ]
        finally:
            conn.close()

        fmt = format.lower()
        if fmt == "csv":
            buf = io.StringIO()
            fields = ["code", "title", "category", "severity", "status", "occurred_at", "assignee", "description", "evidence"]
            writer = csv.DictWriter(buf, fieldnames=fields)
            writer.writeheader()
            for inc in incidents:
                writer.writerow({k: inc[k] for k in fields})
            return PlainTextResponse(
                buf.getvalue(),
                media_type="text/csv",
                headers={"Content-Disposition": 'attachment; filename="incident_report.csv"'},
            )

        return JSONResponse(
            {
                "generated_at": datetime.now().isoformat(timespec="seconds"),
                "total_incidents": len(incidents),
                "incidents": incidents,
            }
        )

    return app


app = create_app()
