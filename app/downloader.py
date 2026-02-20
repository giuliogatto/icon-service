"""Download Material Design Icons from GitHub."""
import os
import subprocess
import shutil

ICONS_DIR = os.environ.get("ICONS_DIR", "/icons")
REPO_URL = "https://github.com/google/material-design-icons.git"
REPO_DIR = os.path.join(ICONS_DIR, "material-design-icons")

MDI_REPO_URL = "https://github.com/Templarian/MaterialDesign.git"
MDI_REPO_DIR = os.path.join(ICONS_DIR, "mdi")


def is_downloaded() -> bool:
    """Check if icons have already been downloaded."""
    # Check for the presence of key directories
    google_downloaded = os.path.isdir(os.path.join(REPO_DIR, "src")) or os.path.isdir(os.path.join(REPO_DIR, "png"))
    mdi_downloaded = os.path.isdir(os.path.join(MDI_REPO_DIR, "svg"))
    return google_downloaded and mdi_downloaded


def download_google_icons() -> None:
    """Download Google Material Design Icons."""
    if os.path.isdir(os.path.join(REPO_DIR, "src")):
        print("Google icons already downloaded, skipping...")
        return

    print("Downloading Google Material Design Icons (this may take a few minutes)...")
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
    print("Google icons downloaded successfully!")


def download_mdi_icons() -> None:
    """Download Community Material Design Icons."""
    if os.path.isdir(os.path.join(MDI_REPO_DIR, "svg")):
        print("MDI icons already downloaded, skipping...")
        return

    print("Downloading Community Material Design Icons (MDI)...")
    os.makedirs(ICONS_DIR, exist_ok=True)

    # Remove any partial download
    if os.path.exists(MDI_REPO_DIR):
        shutil.rmtree(MDI_REPO_DIR)

    # Step 1: Clone with no checkout
    subprocess.run(
        ["git", "clone", "--filter=blob:none", "--no-checkout", "--depth=1", MDI_REPO_URL, MDI_REPO_DIR],
        check=True
    )

    # Step 2: Initialize sparse checkout in cone mode
    subprocess.run(
        ["git", "-C", MDI_REPO_DIR, "sparse-checkout", "init", "--cone"],
        check=True
    )

    # Step 3: Set the directories to checkout (svg and meta.json)
    subprocess.run(
        ["git", "-C", MDI_REPO_DIR, "sparse-checkout", "set", "svg", "meta.json"],
        check=True
    )

    # Step 4: Actually checkout the files
    subprocess.run(
        ["git", "-C", MDI_REPO_DIR, "checkout"],
        check=True
    )
    print("MDI icons downloaded successfully!")


def download_icons() -> None:
    """
    Download all icon sets.
    """
    download_google_icons()
    download_mdi_icons()


def get_repo_dir() -> str:
    """Get the Google repository directory path."""
    return REPO_DIR


def get_mdi_repo_dir() -> str:
    """Get the MDI repository directory path."""
    return MDI_REPO_DIR
