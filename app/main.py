"""FastAPI application for icon search service."""
import os
from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse

from app.database import search_icons, get_icon_by_id, init_db, is_db_indexed, get_icons_by_name

app = FastAPI(
    title="Icon Service",
    description="Search and retrieve Material Design Icons",
    version="1.0.0"
)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    indexed = is_db_indexed()
    return {
        "status": "ok" if indexed else "initializing",
        "indexed": indexed
    }


@app.get("/search_icons")
async def search_icons_endpoint(
    keywords: str = Query(..., description="Comma-separated keywords to search for"),
    limit: int = Query(50, ge=1, le=200, description="Maximum number of results"),
    format: Optional[str] = Query(None, description="Filter by format: 'svg' or 'png'")
):
    """
    Search icons by keywords.
    
    Keywords are comma-separated and results are ranked by relevance:
    1. Exact name match with all keywords combined (e.g., 'work_security')
    2. Name contains all keywords
    3. Name contains some keywords
    4. Tags match keywords
    
    Example: /search_icons?keywords=work,security
    """
    keyword_list = [k.strip() for k in keywords.split(",") if k.strip()]
    
    if not keyword_list:
        raise HTTPException(status_code=400, detail="At least one keyword is required")
    
    results = search_icons(keyword_list, limit=limit * 2)  # Get extra for filtering
    
    # Filter by format if specified
    if format:
        format_lower = format.lower()
        if format_lower not in ("svg", "png"):
            raise HTTPException(status_code=400, detail="Format must be 'svg' or 'png'")
        results = [r for r in results if r["format"] == format_lower]
    
    # Limit results
    results = results[:limit]
    
    return {
        "count": len(results),
        "keywords": keyword_list,
        "results": results
    }


@app.get("/icon/{icon_id}")
async def get_icon_file(icon_id: int):
    """
    Get icon file by ID.
    
    Returns the actual icon file (SVG or PNG).
    """
    icon = get_icon_by_id(icon_id)
    
    if not icon:
        raise HTTPException(status_code=404, detail="Icon not found")
    
    storage_key = icon["storage_key"]
    
    if not os.path.isfile(storage_key):
        raise HTTPException(status_code=404, detail="Icon file not found on disk")
    
    # Determine media type
    media_type = "image/svg+xml" if icon["format"] == "svg" else "image/png"
    
    return FileResponse(
        storage_key,
        media_type=media_type,
        filename=f"{icon['name']}.{icon['format']}"
    )


@app.get("/icon/{icon_id}/metadata")
async def get_icon_metadata(icon_id: int):
    """
    Get icon metadata by ID.
    
    Returns icon information without the file.
    """
    icon = get_icon_by_id(icon_id)
    
    if not icon:
        raise HTTPException(status_code=404, detail="Icon not found")
    
    return icon

    return icon


def _find_icon_by_name(name: str, format: Optional[str] = None, style: Optional[str] = None):
    """
    Helper function to find an icon by name with optional format and style filtering.
    Returns the selected icon dict or raises HTTPException if not found.
    """
    icons = get_icons_by_name(name)
    
    if not icons:
        raise HTTPException(status_code=404, detail="Icon not found")
        
    # Filter by format if specified
    if format:
        format_lower = format.lower()
        if format_lower not in ("svg", "png"):
            raise HTTPException(status_code=400, detail="Format must be 'svg' or 'png'")
        icons = [i for i in icons if i["format"] == format_lower]
        
    if not icons:
        raise HTTPException(status_code=404, detail=f"No icon found with name '{name}' and format '{format}'")

    # Filter by style if specified
    if style:
        icons = [i for i in icons if i.get("style") == style]
        
    if not icons:
        raise HTTPException(status_code=404, detail=f"No icon found with name '{name}' and style '{style}'")

    # Selection logic:
    # 1. Prefer SVG over PNG if format not specified (though usually mixed formats aren't common for same name/style in some sets, but good to be safe)
    # 2. Prefer 'filled' style or None style if multiple styles exist and none specified
    
    # Sort for deterministic selection: preference for svg, then filled style, then others
    def sort_key(icon):
        score = 0
        if icon["format"] == "svg":
            score += 10
        if icon.get("style") in ("filled", None, ""):
            score += 5
        return score

    selected_icon = sorted(icons, key=sort_key, reverse=True)[0]
    
    storage_key = selected_icon["storage_key"]
    if not os.path.isfile(storage_key):
         raise HTTPException(status_code=404, detail="Icon file not found on disk")
    
    return selected_icon


@app.head("/iconbyname/{name}")
@app.get("/iconbyname/{name}")
async def get_icon_by_name(
    name: str,
    format: Optional[str] = Query(None, description="Filter by format: 'svg' or 'png'"),
    style: Optional[str] = Query(None, description="Filter by style")
):
    """
    Get icon file by name (supports both GET and HEAD methods).
    
    If multiple icons match the name (different styles/formats),
    it will try to return the best match based on detailed filtering or defaults.
    
    HEAD requests return only headers without the file body.
    """
    selected_icon = _find_icon_by_name(name, format, style)
    
    media_type = "image/svg+xml" if selected_icon["format"] == "svg" else "image/png"
    
    # For HEAD requests, return empty response with headers only
    from fastapi import Request
    from fastapi.responses import Response
    
    response = FileResponse(
        selected_icon["storage_key"],
        media_type=media_type,
        filename=f"{selected_icon['name']}.{selected_icon['format']}"
    )
    
    return response
@app.get("/stats")
async def get_stats():
    """Get indexing statistics."""
    from app.database import get_connection
    
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM icon")
    total = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM icon WHERE format = 'svg'")
    svg_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM icon WHERE format = 'png'")
    png_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(DISTINCT category) FROM icon")
    categories = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(DISTINCT tag) FROM icon_tag")
    tags = cursor.fetchone()[0]
    
    conn.close()
    
    return {
        "total_icons": total,
        "svg_icons": svg_count,
        "png_icons": png_count,
        "categories": categories,
        "unique_tags": tags
    }
