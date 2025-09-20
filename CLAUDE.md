# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python script for syncing tab groups between Safari and Google Chrome on macOS. The tool can export tab groups from either browser and import them into the other, using JSON as an intermediate format.

## Key Architecture

- **safari_chrome_tab_sync.py**: Main sync script with TabGroupSync class
- **browser_utils.py**: Utility functions for browser detection, Chrome extension creation
- **setup.py**: Installation and setup script that checks dependencies and creates desktop shortcuts

The system works by:
1. Reading browser-specific data files (Safari's CloudTabs.db/LastSession.plist, Chrome's Preferences)
2. Converting to a standardized JSON format with tab groups containing tabs (title, url, position)
3. Creating browser-specific import files (HTML bookmarks for Chrome, AppleScript for Safari)

## Environment Setup

```bash
# Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Create virtual environment and install dependencies
uv sync

# Activate environment (if needed)
source .venv/bin/activate
```

## Common Commands

```bash
# Main sync operations (browsers must be closed first)
uv run safari_chrome_tab_sync.py --safari-to-chrome
uv run safari_chrome_tab_sync.py --chrome-to-safari

# Chrome profile support
uv run safari_chrome_tab_sync.py --safari-to-chrome --chrome-profile "Profile 1"
uv run safari_chrome_tab_sync.py --export-chrome tabs.json --chrome-profile "Work Profile"

# Export/import with JSON files
uv run safari_chrome_tab_sync.py --export-safari tabs.json
uv run safari_chrome_tab_sync.py --export-chrome tabs.json
uv run safari_chrome_tab_sync.py --import-chrome tabs.json
uv run safari_chrome_tab_sync.py --import-safari tabs.json

# Utilities
uv run browser_utils.py --info              # Show browser/profile info
uv run browser_utils.py --create-extension  # Create Chrome extension
uv run browser_utils.py --convert-bookmarks bookmarks.html --output tabs.json

# Alternative: using installed scripts (after uv sync)
safari-chrome-sync --safari-to-chrome
tab-sync-utils --info
```

## Critical Requirements

- **macOS only**: Safari support requires macOS
- **uv**: Modern Python package manager for environment management
- **Browsers must be closed**: Both Safari and Chrome must be completely closed during sync operations to avoid database locks
- **psutil dependency**: Required for checking if browsers are running (auto-installed via uv)
- **File permissions**: Script needs read access to ~/Library/Safari/ and ~/Library/Application Support/Google/Chrome/
- **Chrome profiles**: Use `--chrome-profile PROFILE_NAME` to specify which Chrome profile to sync (defaults to "Default")

## Data Locations

- Safari data: `~/Library/Safari/CloudTabs.db`, `~/Library/Safari/LastSession.plist`
- Chrome data: `~/Library/Application Support/Google/Chrome/{PROFILE}/Preferences`
  - Default profile: `~/Library/Application Support/Google/Chrome/Default/`
  - Other profiles: `~/Library/Application Support/Google/Chrome/Profile 1/`, `Profile 2/`, etc.
- Output files: `~/Downloads/` (HTML, AppleScript, JSON files)
- Desktop shortcuts: `~/Desktop/TabGroupSync/`

## JSON Format

Tab groups use this standardized format:
```json
[
  {
    "name": "Group Name",
    "tabs": [
      {"title": "Tab Title", "url": "https://...", "position": 0}
    ]
  }
]
```

## Import Process

- **Chrome**: Generates HTML bookmark file that user imports via Chrome bookmark manager
- **Safari**: Generates AppleScript (.scpt) that user runs to open tabs in Safari
- **Chrome Extension**: Alternative method that directly creates tab groups in Chrome