"""Download Material Design Icons from GitHub."""
import os
import subprocess
import shutil

ICONS_DIR = os.environ.get("ICONS_DIR", "/icons")
REPO_URL = "https://github.com/google/material-design-icons.git"
REPO_DIR = os.path.join(ICONS_DIR, "material-design-icons")


def is_downloaded() -> bool:
    """Check if icons have already been downloaded."""
    # Check for the presence of key directories
    src_dir = os.path.join(REPO_DIR, "src")
    png_dir = os.path.join(REPO_DIR, "png")
    return os.path.isdir(src_dir) or os.path.isdir(png_dir)


def download_icons() -> None:
    """
    Download Material Design Icons using sparse checkout.
    Only downloads `src` (SVGs) and `png` directories to minimize size.
    """
    if is_downloaded():
        print("Icons already downloaded, skipping...")
        return
    
    print("Downloading Material Design Icons (this may take a few minutes)...")
    os.makedirs(ICONS_DIR, exist_ok=True)
    
    # Remove any partial download
    if os.path.exists(REPO_DIR):
        shutil.rmtree(REPO_DIR)
    
    # Use sparse checkout with cone mode for better performance
    # Step 1: Clone with no checkout
    subprocess.run(
        ["git", "clone", "--filter=blob:none", "--no-checkout", "--depth=1", REPO_URL, REPO_DIR],
        check=True
    )
    
    # Step 2: Initialize sparse checkout in cone mode
    subprocess.run(
        ["git", "-C", REPO_DIR, "sparse-checkout", "init", "--cone"],
        check=True
    )
    
    # Step 3: Set the directories to checkout
    subprocess.run(
        ["git", "-C", REPO_DIR, "sparse-checkout", "set", "src", "png"],
        check=True
    )
    
    # Step 4: Actually checkout the files
    subprocess.run(
        ["git", "-C", REPO_DIR, "checkout"],
        check=True
    )
    
    print("Icons downloaded successfully!")


def get_repo_dir() -> str:
    """Get the repository directory path."""
    return REPO_DIR
