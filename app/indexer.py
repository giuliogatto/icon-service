"""Index downloaded icons into SQLite database."""
import json
import os
import re
from pathlib import Path
from app.database import insert_icon, init_db, is_db_indexed, is_mdi_indexed
from app.downloader import get_repo_dir, get_mdi_repo_dir


def extract_tags_from_name(name: str) -> list[str]:
    """Extract searchable tags from icon name."""
    # Split on underscores and filter empty strings
    parts = [p for p in name.split("_") if p]
    
    # Also add the full name as a tag
    tags = parts + [name]
    
    return list(set(tags))


def index_svg_icons() -> int:
    """Index SVG icons from src directory."""
    repo_dir = get_repo_dir()
    src_dir = os.path.join(repo_dir, "src")
    
    if not os.path.isdir(src_dir):
        print(f"SVG source directory not found: {src_dir}")
        return 0
    
    count = 0
    
    # Structure: src/{category}/{icon_name}/{style}/24px.svg
    # Example: src/action/accessibility/materialicons/24px.svg
    for category in os.listdir(src_dir):
        category_path = os.path.join(src_dir, category)
        if not os.path.isdir(category_path):
            continue
        
        for icon_name in os.listdir(category_path):
            icon_path = os.path.join(category_path, icon_name)
            if not os.path.isdir(icon_path):
                continue
            
            for style in os.listdir(icon_path):
                style_path = os.path.join(icon_path, style)
                if not os.path.isdir(style_path):
                    continue
                
                # Look for 24px.svg
                svg_file = os.path.join(style_path, "24px.svg")
                if os.path.isfile(svg_file):
                    # Extract style name (remove 'materialicons' prefix if present)
                    style_name = style.replace("materialicons", "") or "default"
                    
                    tags = extract_tags_from_name(icon_name)
                    tags.append(category)  # Add category as a tag
                    
                    result = insert_icon(
                        name=icon_name,
                        style=style_name,
                        category=category,
                        format="svg",
                        storage_key=svg_file,
                        tags=tags
                    )
                    if result:
                        count += 1
    
    return count


def index_mdi_icons() -> int:
    """Index MDI icons from svg directory."""
    repo_dir = get_mdi_repo_dir()
    svg_dir = os.path.join(repo_dir, "svg")
    meta_file = os.path.join(repo_dir, "meta.json")
    
    if not os.path.isdir(svg_dir):
        print(f"MDI SVG directory not found: {svg_dir}")
        return 0
    
    # Load metadata for tags and categories
    meta_data = []
    if os.path.isfile(meta_file):
        try:
            with open(meta_file, "r") as f:
                meta_data = json.load(f)
        except json.JSONDecodeError:
            print("Error decoding MDI meta.json")
            
    # Create a lookup map for metadata by icon name
    meta_map = {item["name"]: item for item in meta_data}
    
    count = 0
    
    for filename in os.listdir(svg_dir):
        if not filename.endswith(".svg"):
            continue
            
        icon_name = filename[:-4]  # Remove .svg
        icon_path = os.path.join(svg_dir, filename)
        
        # Get metadata
        meta = meta_map.get(icon_name, {})
        tags = meta.get("tags", [])
        aliases = meta.get("aliases", [])
        
        # Combine tags and aliases
        all_tags = tags + aliases
        
        # Add name parts as tags
        all_tags.extend(extract_tags_from_name(icon_name))
        
        # Use "mdi" as style to differentiate
        # For category, use "community" as default
        result = insert_icon(
            name=icon_name,
            style="mdi",
            category="community",
            format="svg",
            storage_key=icon_path,
            tags=list(set(all_tags))
        )
        if result:
            count += 1
            
    return count


def index_png_icons() -> int:
    """Index PNG icons from png directory (24dp only)."""
    repo_dir = get_repo_dir()
    png_dir = os.path.join(repo_dir, "png")
    
    if not os.path.isdir(png_dir):
        print(f"PNG directory not found: {png_dir}")
        return 0
    
    count = 0
    
    # Structure: png/{category}/{icon_name}/{style}/24dp/{density}/{filename}.png
    # Example: png/action/accessibility/materialicons/24dp/1x/baseline_accessibility_black_24dp.png
    for category in os.listdir(png_dir):
        category_path = os.path.join(png_dir, category)
        if not os.path.isdir(category_path):
            continue
        
        for icon_name in os.listdir(category_path):
            icon_path = os.path.join(category_path, icon_name)
            if not os.path.isdir(icon_path):
                continue
            
            for style in os.listdir(icon_path):
                style_path = os.path.join(icon_path, style)
                if not os.path.isdir(style_path):
                    continue
                
                # Look for 24dp directory
                dp_path = os.path.join(style_path, "24dp")
                if not os.path.isdir(dp_path):
                    continue
                
                # Look for 2x density (good balance of quality/size)
                density_path = os.path.join(dp_path, "2x")
                if not os.path.isdir(density_path):
                    # Fallback to 1x if 2x not available
                    density_path = os.path.join(dp_path, "1x")
                    if not os.path.isdir(density_path):
                        continue
                
                # Find the PNG file
                for filename in os.listdir(density_path):
                    if filename.endswith(".png"):
                        png_file = os.path.join(density_path, filename)
                        
                        # Extract style name
                        style_name = style.replace("materialicons", "") or "default"
                        
                        tags = extract_tags_from_name(icon_name)
                        tags.append(category)
                        
                        result = insert_icon(
                            name=icon_name,
                            style=style_name,
                            category=category,
                            format="png",
                            storage_key=png_file,
                            tags=tags
                        )
                        if result:
                            count += 1
                        break  # Only one PNG per style/density
    
    return count


def index_all_icons() -> dict:
    """Index all icons from the repository."""
    print("Initializing database...")
    init_db()
    
    db_has_icons = is_db_indexed()
    mdi_has_icons = is_mdi_indexed()
    
    if db_has_icons and mdi_has_icons:
        print("Database already fully indexed, skipping...")
        return {"status": "already_indexed"}
    
    svg_count = 0
    png_count = 0
    mdi_count = 0
    
    if not db_has_icons:
        print("Indexing Google SVG icons...")
        svg_count = index_svg_icons()
        print(f"Indexed {svg_count} Google SVG icons")
        
        print("Indexing Google PNG icons...")
        png_count = index_png_icons()
        print(f"Indexed {png_count} Google PNG icons")
    else:
        print("Google icons already indexed.")

    if not mdi_has_icons:
        print("Indexing MDI icons...")
        mdi_count = index_mdi_icons()
        print(f"Indexed {mdi_count} MDI icons")
    else:
        print("MDI icons already indexed.")
    
    total = svg_count + png_count + mdi_count
    print(f"Total new icons indexed: {total}")
    
    return {
        "status": "indexed",
        "svg_count": svg_count,
        "png_count": png_count,
        "mdi_count": mdi_count,
        "total": total
    }
