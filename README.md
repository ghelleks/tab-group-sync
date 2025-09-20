# Safari-Chrome Tab Group Sync

A Python script to sync tab groups between Safari and Google Chrome on macOS.

## Features

- Export tab groups from Safari and import them to Chrome
- Export tab groups from Chrome and import them to Safari
- Support for multiple Chrome profiles
- Backup and restore tab groups as JSON files
- Chrome extension for direct tab group importing
- Automatic browser detection and safety checks

## Requirements

- macOS (required for Safari support)
- Python 3.8 or higher
- [uv](https://github.com/astral-sh/uv) - Modern Python package manager
- Safari and Google Chrome installed
- Python packages: `psutil` (installed automatically via uv)

## Quick Start

1. **Install uv** (if not already installed):
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. **Setup environment:**
   ```bash
   uv sync
   ```

3. **Close both Safari and Chrome** (important!)

4. **Sync tab groups:**

   **Safari → Chrome:**
   ```bash
   uv run safari_chrome_tab_sync.py --safari-to-chrome
   ```

   **Chrome → Safari:**
   ```bash
   uv run safari_chrome_tab_sync.py --chrome-to-safari
   ```

## Detailed Usage

### Main Script: `safari_chrome_tab_sync.py`

```bash
# Export Safari tab groups and prepare for Chrome import
uv run safari_chrome_tab_sync.py --safari-to-chrome

# Export Chrome tab groups and prepare for Safari import
uv run safari_chrome_tab_sync.py --chrome-to-safari

# Chrome profile support (new!)
uv run safari_chrome_tab_sync.py --safari-to-chrome --chrome-profile "Profile 1"
uv run safari_chrome_tab_sync.py --export-chrome tabs.json --chrome-profile "Work"

# Export Safari tab groups to JSON file
uv run safari_chrome_tab_sync.py --export-safari my_safari_tabs.json

# Export Chrome tab groups to JSON file
uv run safari_chrome_tab_sync.py --export-chrome my_chrome_tabs.json

# Import tab groups from JSON to Chrome (creates bookmark file)
uv run safari_chrome_tab_sync.py --import-chrome my_tabs.json

# Import tab groups from JSON to Safari (creates AppleScript)
uv run safari_chrome_tab_sync.py --import-safari my_tabs.json
```

### Utility Script: `browser_utils.py`

```bash
# Show browser information and detected profiles
uv run browser_utils.py --info

# Create Chrome extension for direct tab group importing
uv run browser_utils.py --create-extension

# Convert HTML bookmarks to tab groups JSON
uv run browser_utils.py --convert-bookmarks bookmarks.html --output tabs.json
```

## How It Works

### Safari → Chrome

1. **Export:** Reads Safari's CloudTabs.db and LastSession.plist files
2. **Convert:** Creates an HTML bookmark file with folders representing tab groups
3. **Import:** You import the HTML file into Chrome's bookmark manager
4. **Result:** Tab groups appear as bookmark folders that you can open all at once

### Chrome → Safari

1. **Export:** Reads Chrome's Preferences file and session data
2. **Convert:** Creates an AppleScript that opens tabs in Safari
3. **Import:** You run the AppleScript to open tabs in Safari
4. **Result:** Tabs open in Safari (may need manual grouping)

### JSON Format

Tab groups are stored in this JSON format:
```json
[
  {
    "name": "Work Projects",
    "tabs": [
      {
        "title": "GitHub",
        "url": "https://github.com",
        "position": 0
      },
      {
        "title": "Gmail",
        "url": "https://gmail.com", 
        "position": 1
      }
    ]
  }
]
```

## Import Instructions

### Importing to Chrome

After running `--safari-to-chrome`, you'll get an HTML file in your Downloads folder:

1. Open Chrome
2. Press `Ctrl+Shift+O` (or `Cmd+Shift+O` on Mac) to open Bookmark Manager
3. Click the three-dot menu → "Import bookmarks"
4. Select the generated HTML file
5. Tab groups will appear as bookmark folders
6. Right-click a folder → "Open all" to open all tabs at once

### Importing to Safari

After running `--chrome-to-safari`, you'll get an AppleScript file in your Downloads folder:

1. Make sure Safari is open
2. Double-click the `.scpt` file (or open in Script Editor and run)
3. The script will automatically create tabs in Safari
4. You may need to manually group tabs using Safari's tab group feature

### Using the Chrome Extension

For a more seamless Chrome import experience:

1. Run: `python3 browser_utils.py --create-extension`
2. Open Chrome and go to `chrome://extensions/`
3. Enable "Developer mode" 
4. Click "Load unpacked" and select the extension folder
5. Click the extension icon and select your JSON file
6. Tab groups will be created automatically

## Troubleshooting

### "Database is locked" error
- Make sure Safari is completely closed
- Wait a few seconds after closing Safari before running the script

### "Permission denied" error
- The script may need additional permissions to read browser data
- Try running with `sudo` (not recommended) or check file permissions

### No tab groups found
- **Safari:** Make sure you have tab groups or open tabs in Safari
- **Chrome:** Chrome's tab group storage is limited; try the extension method

### Chrome import not working
- Make sure you're importing the HTML file as bookmarks, not trying to open it
- The bookmarks will appear as folders, not actual tab groups

### Safari import not working
- Make sure Safari is open before running the AppleScript
- If the script fails, try opening it in Script Editor and running manually
- You may need to allow AppleScript permissions in System Preferences

### Multiple Chrome profiles
- The script looks for the "Default" profile by default
- Use `browser_utils.py --info` to see all detected profiles
- Manually specify profile path if needed

## Limitations

1. **Safari tab groups:** Safari's tab group data is limited in the APIs available
2. **Chrome tab groups:** Chrome doesn't have a direct import API for tab groups
3. **Cross-platform:** Only works on macOS (Safari requirement)
4. **Browser state:** Both browsers must be closed during sync
5. **Manual steps:** Some manual steps required for final import

## File Locations

- **Safari data:** `~/Library/Safari/`
- **Chrome data:** `~/Library/Application Support/Google/Chrome/`
- **Output files:** `~/Downloads/` (HTML files, AppleScripts, JSON files)
- **Desktop shortcuts:** `~/Desktop/TabGroupSync/`

## Security Notes

- Scripts only read browser data, never modify original browser files
- Temporary copies are made when reading databases
- No network connections are made
- All processing is done locally

## Contributing

This script handles the complex task of bridging two different browser architectures. If you encounter issues:

1. Run `python3 browser_utils.py --info` to check your setup
2. Try exporting to JSON first, then importing manually
3. Check the generated files in Downloads folder
4. Make sure both browsers are completely closed

## License

This script is provided as-is for personal use. Feel free to modify and distribute.
