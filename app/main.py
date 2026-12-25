import hashlib
import os
import sqlite3
import uuid
from datetime import date, datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data")))
UPLOAD_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "campuslost.db"

DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_UPLOAD_BYTES = 2 * 1024 * 1024  # 2 MB
VALID_TYPES = {"lost", "found"}
VALID_CATEGORIES = {
    "ID Card",
    "Electronics",
    "Keys",
    "Books",
    "Bottle",
    "Wallet",
    "Accessories",
    "Other",
}


def hash_pin(pin: str) -> str:
    return hashlib.sha256(pin.strip().encode("utf-8")).hexdigest()


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                item_type TEXT NOT NULL CHECK(item_type IN ('lost', 'found')),
                category TEXT NOT NULL,
                location TEXT NOT NULL,
                description TEXT NOT NULL,
                contact_info TEXT NOT NULL,
                image_path TEXT,
                status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open', 'claimed')),
                date_reported TEXT NOT NULL,
                pin_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        count = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
        if count == 0:
            demo_pin = hash_pin("1234")
            today = date.today().isoformat()
            now = datetime.utcnow().isoformat(timespec="seconds")
            samples = [
                (
                    "boAt Airdopes (Black Case)",
                    "found",
                    "Electronics",
                    "Central Library, 2nd Floor",
                    "Found near the reading tables around 11:30 AM. Charging case has a tiny sticker.",
                    "Rahul — 98120-00112",
                    None,
                    "open",
                    today,
                    demo_pin,
                    now,
                ),
                (
                    "Casio fx-991EX Calculator",
                    "lost",
                    "Electronics",
                    "Computer Lab 2",
                    "Left on row 3 after the Python practical session. Name sticker on back.",
                    "Priya — 98120-00224",
                    None,
                    "open",
                    today,
                    demo_pin,
                    now,
                ),
                (
                    "College ID Card (BCA 5th Sem)",
                    "found",
                    "ID Card",
                    "Main Canteen",
                    "Found near the juice counter. Submitted safely to the canteen supervisor.",
                    "Canteen Desk — 98120-00335",
                    None,
                    "open",
                    today,
                    demo_pin,
                    now,
                ),
                (
                    "Steel Water Bottle (Matte Blue)",
                    "found",
                    "Bottle",
                    "Auditorium Row B",
                    "Picked up after the morning seminar. Returned to owner after verification.",
                    "Ankit — 98120-00446",
                    None,
                    "claimed",
                    today,
                    demo_pin,
                    now,
                ),
            ]
            conn.executemany(
                """
                INSERT INTO items
                    (title, item_type, category, location, description, contact_info,
                     image_path, status, date_reported, pin_hash, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                samples,
            )
        conn.commit()


def row_to_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "item_type": row["item_type"],
        "category": row["category"],
        "location": row["location"],
        "description": row["description"],
        "contact_info": row["contact_info"],
        "image_url": f"/uploads/{row['image_path']}" if row["image_path"] else None,
        "status": row["status"],
        "date_reported": row["date_reported"],
        "created_at": row["created_at"],
    }


class PinBody(BaseModel):
    pin: str


app = FastAPI(
    title="CampusLost API",
    description="College Lost & Found Portal powered by FastAPI and SQLite",
    version="1.0.0",
)

init_db()

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")


@app.get("/", include_in_schema=False)
def serve_home():
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/api/health")
def health():
    return {"status": "ok", "app": "CampusLost", "version": "1.0.0"}


@app.get("/api/stats")
def get_stats():
    with get_conn() as conn:
        total = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
        lost_open = conn.execute(
            "SELECT COUNT(*) FROM items WHERE item_type='lost' AND status='open'"
        ).fetchone()[0]
        found_open = conn.execute(
            "SELECT COUNT(*) FROM items WHERE item_type='found' AND status='open'"
        ).fetchone()[0]
        claimed = conn.execute(
            "SELECT COUNT(*) FROM items WHERE status='claimed'"
        ).fetchone()[0]
    return {
        "total": total,
        "lost_open": lost_open,
        "found_open": found_open,
        "claimed": claimed,
    }


@app.get("/api/items")
def list_items(
    item_type: Optional[str] = Query(default=None, alias="type"),
    category: Optional[str] = None,
    status: Optional[str] = None,
    q: Optional[str] = None,
):
    clauses = []
    params = []

    if item_type in VALID_TYPES:
        clauses.append("item_type = ?")
        params.append(item_type)
    if category and category in VALID_CATEGORIES:
        clauses.append("category = ?")
        params.append(category)
    if status in {"open", "claimed"}:
        clauses.append("status = ?")
        params.append(status)
    if q and q.strip():
        like = f"%{q.strip()}%"
        clauses.append("(title LIKE ? OR description LIKE ? OR location LIKE ?)")
        params.extend([like, like, like])

    sql = "SELECT * FROM items"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY id DESC"

    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [row_to_dict(r) for r in rows]


@app.get("/api/items/{item_id}")
def get_item(item_id: int):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Item not found")
    return row_to_dict(row)


@app.post("/api/items", status_code=201)
async def create_item(
    title: str = Form(...),
    item_type: str = Form(...),
    category: str = Form(...),
    location: str = Form(...),
    description: str = Form(...),
    contact_info: str = Form(...),
    date_reported: Optional[str] = Form(default=None),
    pin: str = Form(...),
    image: Optional[UploadFile] = File(default=None),
):
    title = title.strip()
    item_type = item_type.strip().lower()
    category = category.strip()
    location = location.strip()
    description = description.strip()
    contact_info = contact_info.strip()
    pin = pin.strip()

    if not title or len(title) < 3:
        raise HTTPException(status_code=422, detail="Title must be at least 3 characters.")
    if item_type not in VALID_TYPES:
        raise HTTPException(status_code=422, detail="Type must be 'lost' or 'found'.")
    if category not in VALID_CATEGORIES:
        category = "Other"
    if not location or not description or not contact_info:
        raise HTTPException(status_code=422, detail="Location, description, and contact are required.")
    if not (pin.isdigit() and len(pin) == 4):
        raise HTTPException(status_code=422, detail="PIN must be exactly 4 digits.")

    saved_image_name = None
    if image and image.filename:
        ext = Path(image.filename).suffix.lower()
        if ext not in ALLOWED_EXTS:
            raise HTTPException(
                status_code=422, detail="Only JPG, PNG, or WebP images are allowed."
            )
        content = await image.read()
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413, detail="Image size must be 2 MB or smaller."
            )
        saved_image_name = f"{uuid.uuid4().hex}{ext}"
        (UPLOAD_DIR / saved_image_name).write_bytes(content)

    report_date = (date_reported or "").strip() or date.today().isoformat()
    created_at = datetime.utcnow().isoformat(timespec="seconds")

    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO items
                (title, item_type, category, location, description, contact_info,
                 image_path, status, date_reported, pin_hash, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'open', ?, ?, ?)
            """,
            (
                title,
                item_type,
                category,
                location,
                description,
                contact_info,
                saved_image_name,
                report_date,
                hash_pin(pin),
                created_at,
            ),
        )
        new_id = cur.lastrowid
        row = conn.execute("SELECT * FROM items WHERE id = ?", (new_id,)).fetchone()
        conn.commit()
    return row_to_dict(row)


@app.patch("/api/items/{item_id}/claim")
def mark_claimed(item_id: int, body: PinBody):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Item not found")
        if row["pin_hash"] != hash_pin(body.pin):
            raise HTTPException(status_code=403, detail="Incorrect 4-digit PIN.")
        conn.execute("UPDATE items SET status = 'claimed' WHERE id = ?", (item_id,))
        updated = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        conn.commit()
    return row_to_dict(updated)


@app.delete("/api/items/{item_id}")
def delete_item(item_id: int, pin: str = Query(...)):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Item not found")
        if row["pin_hash"] != hash_pin(pin):
            raise HTTPException(status_code=403, detail="Incorrect 4-digit PIN.")
        img_name = row["image_path"]
        conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
        conn.commit()

    if img_name:
        img_file = UPLOAD_DIR / img_name
        if img_file.is_file():
            img_file.unlink()
    return {"deleted": True, "id": item_id}
