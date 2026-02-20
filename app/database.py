"""SQLite database setup and models for icon storage."""
import sqlite3
import os
from typing import Optional

DB_PATH = os.environ.get("DB_PATH", "/db/icons.db")


def get_connection() -> sqlite3.Connection:
    """Get a database connection with row factory."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Initialize the database schema."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS icon (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            style TEXT,
            category TEXT,
            format TEXT NOT NULL,
            storage_key TEXT NOT NULL UNIQUE,
            license TEXT DEFAULT 'Apache-2.0',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS icon_tag (
            icon_id INTEGER REFERENCES icon(id) ON DELETE CASCADE,
            tag TEXT NOT NULL,
            PRIMARY KEY (icon_id, tag)
        )
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_icon_tag_tag ON icon_tag(tag)
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_icon_name ON icon(name)
    """)
    
    conn.commit()
    conn.close()


def is_db_indexed() -> bool:
    """Check if the database has been indexed."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM icon")
        count = cursor.fetchone()[0]
        conn.close()
        return count > 0
    except sqlite3.OperationalError:
        return False


def is_mdi_indexed() -> bool:
    """Check if MDI icons have been indexed."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM icon WHERE style = 'mdi'")
        count = cursor.fetchone()[0]
        conn.close()
        return count > 0
    except sqlite3.OperationalError:
        return False


def insert_icon(
    name: str,
    style: Optional[str],
    category: Optional[str],
    format: str,
    storage_key: str,
    tags: list[str]
) -> Optional[int]:
    """Insert an icon and its tags into the database."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO icon (name, style, category, format, storage_key)
            VALUES (?, ?, ?, ?, ?)
        """, (name, style, category, format, storage_key))
        
        icon_id = cursor.lastrowid
        
        for tag in tags:
            cursor.execute("""
                INSERT OR IGNORE INTO icon_tag (icon_id, tag)
                VALUES (?, ?)
            """, (icon_id, tag.lower()))
        
        conn.commit()
        return icon_id
    except sqlite3.IntegrityError:
        # Icon already exists (duplicate storage_key)
        conn.rollback()
        return None
    finally:
        conn.close()


def search_icons(keywords: list[str], limit: int = 50) -> list[dict]:
    """
    Search icons by keywords with ranking.
    
    Ranking priority:
    1. Exact name match with all keywords combined (e.g., 'work_security')
    2. Name contains all keywords
    3. Name contains some keywords
    4. Tags match keywords
    """
    if not keywords:
        return []
    
    conn = get_connection()
    cursor = conn.cursor()
    
    # Normalize keywords
    keywords = [k.lower().strip() for k in keywords if k.strip()]
    
    # Build the combined keyword pattern (e.g., 'work_security' or 'worksecurity')
    combined_underscore = "_".join(keywords)
    combined_no_sep = "".join(keywords)
    
    # Query to find and rank icons
    query = """
        WITH keyword_matches AS (
            SELECT DISTINCT i.id, i.name, i.style, i.category, i.format, i.storage_key,
                CASE
                    -- Exact match with combined keywords (highest priority)
                    WHEN LOWER(i.name) = ? THEN 100
                    WHEN LOWER(i.name) = ? THEN 99
                    -- Name starts with combined keywords
                    WHEN LOWER(i.name) LIKE ? THEN 90
                    WHEN LOWER(i.name) LIKE ? THEN 89
                    -- Name contains combined keywords
                    WHEN LOWER(i.name) LIKE ? THEN 80
                    WHEN LOWER(i.name) LIKE ? THEN 79
                    ELSE 0
                END as combined_score
            FROM icon i
        ),
        tag_counts AS (
            SELECT i.id, COUNT(DISTINCT it.tag) as matching_tags
            FROM icon i
            LEFT JOIN icon_tag it ON i.id = it.icon_id AND it.tag IN ({})
            GROUP BY i.id
        ),
        keyword_in_name AS (
            SELECT i.id,
                {} as keywords_in_name
            FROM icon i
        )
        SELECT km.id, km.name, km.style, km.category, km.format, km.storage_key,
            km.combined_score + (tc.matching_tags * 10) + (kin.keywords_in_name * 15) as score
        FROM keyword_matches km
        JOIN tag_counts tc ON km.id = tc.id
        JOIN keyword_in_name kin ON km.id = kin.id
        WHERE km.combined_score > 0 OR tc.matching_tags > 0 OR kin.keywords_in_name > 0
        ORDER BY score DESC, km.name ASC
        LIMIT ?
    """.format(
        ",".join(["?" for _ in keywords]),
        " + ".join([f"(CASE WHEN LOWER(i.name) LIKE ? THEN 1 ELSE 0 END)" for _ in keywords])
    )
    
    # Build parameters
    params = [
        combined_underscore,  # Exact match
        combined_no_sep,      # Exact match no separator
        f"{combined_underscore}%",  # Starts with
        f"{combined_no_sep}%",      # Starts with no separator
        f"%{combined_underscore}%", # Contains
        f"%{combined_no_sep}%",     # Contains no separator
    ]
    params.extend(keywords)  # For tag matching
    params.extend([f"%{k}%" for k in keywords])  # For keyword in name check
    params.append(limit)
    
    cursor.execute(query, params)
    
    results = []
    for row in cursor.fetchall():
        # Get tags for this icon
        cursor.execute("SELECT tag FROM icon_tag WHERE icon_id = ?", (row["id"],))
        tags = [t["tag"] for t in cursor.fetchall()]
        
        results.append({
            "id": row["id"],
            "name": row["name"],
            "style": row["style"],
            "category": row["category"],
            "format": row["format"],
            "storage_key": row["storage_key"],
            "tags": tags
        })
    
    conn.close()
    return results


def get_icon_by_id(icon_id: int) -> Optional[dict]:
    """Get a single icon by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, name, style, category, format, storage_key
        FROM icon WHERE id = ?
    """, (icon_id,))
    
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None
    
    cursor.execute("SELECT tag FROM icon_tag WHERE icon_id = ?", (icon_id,))
    tags = [t["tag"] for t in cursor.fetchall()]
    
    result = {
        "id": row["id"],
        "name": row["name"],
        "style": row["style"],
        "category": row["category"],
        "format": row["format"],
        "storage_key": row["storage_key"],
        "tags": tags
    }
    
    conn.close()
    return result


def get_icons_by_name(name: str) -> list[dict]:
    """Get all icons matching a specific name."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, name, style, category, format, storage_key
        FROM icon WHERE name = ?
    """, (name,))
    
    results = []
    for row in cursor.fetchall():
        results.append({
            "id": row["id"],
            "name": row["name"],
            "style": row["style"],
            "category": row["category"],
            "format": row["format"],
            "storage_key": row["storage_key"]
        })
    
    conn.close()
    return results
