#!/usr/bin/env python3
"""
Browser Tab Group Utilities
Additional utilities for the Safari-Chrome tab sync script
"""

import json
import os
import subprocess
import sys
from pathlib import Path
import tempfile

class BrowserUtils:
    @staticmethod
    def detect_chrome_profiles():
        """Detect all Chrome profiles on the system"""
        chrome_base = Path.home() / "Library/Application Support/Google/Chrome"
        profiles = []
        
        if chrome_base.exists():
            for item in chrome_base.iterdir():
                if item.is_dir() and (item.name == "Default" or item.name.startswith("Profile ")):
                    prefs_file = item / "Preferences"
                    if prefs_file.exists():
                        try:
                            with open(prefs_file, 'r') as f:
                                prefs = json.load(f)
                            profile_name = prefs.get('profile', {}).get('name', item.name)
                            profiles.append({
                                'path': item,
                                'name': profile_name,
                                'folder': item.name
                            })
                        except:
                            profiles.append({
                                'path': item,
                                'name': item.name,
                                'folder': item.name
                            })
        
        return profiles

    @staticmethod
    def validate_chrome_profile(profile_name):
        """Validate that a Chrome profile exists"""
        chrome_base = Path.home() / "Library/Application Support/Google/Chrome"
        profile_path = chrome_base / profile_name

        if not profile_path.exists():
            return False, f"Profile directory does not exist: {profile_path}"

        prefs_file = profile_path / "Preferences"
        if not prefs_file.exists():
            return False, f"Profile preferences file not found: {prefs_file}"

        return True, None

    @staticmethod
    def get_running_browsers():
        """Get list of currently running browsers"""
        try:
            import psutil
            running = []
            for proc in psutil.process_iter(['pid', 'name']):
                if proc.info['name'] in ['Safari', 'Google Chrome', 'Chrome']:
                    running.append(proc.info['name'])
            return list(set(running))
        except ImportError:
            return []
    
    @staticmethod
    def create_chrome_extension_manifest():
        """Create a simple Chrome extension that can handle tab groups"""
        manifest = {
            "manifest_version": 3,
            "name": "Tab Group Importer",
            "version": "1.0",
            "description": "Import tab groups from other browsers",
            "permissions": ["tabs", "tabGroups", "storage"],
            "action": {
                "default_popup": "popup.html"
            },
            "background": {
                "service_worker": "background.js"
            }
        }
        
        popup_html = """<!DOCTYPE html>
<html>
<head>
    <style>
        body { width: 300px; padding: 10px; }
        button { width: 100%; margin: 5px 0; padding: 10px; }
        #fileInput { margin: 10px 0; }
        #status { margin: 10px 0; font-size: 12px; }
    </style>
</head>
<body>
    <h3>Tab Group Importer</h3>
    <input type="file" id="fileInput" accept=".json">
    <button id="importBtn">Import Tab Groups</button>
    <div id="status"></div>
    <script src="popup.js"></script>
</body>
</html>"""
        
        popup_js = """document.addEventListener('DOMContentLoaded', function() {
    const fileInput = document.getElementById('fileInput');
    const importBtn = document.getElementById('importBtn');
    const status = document.getElementById('status');
    
    importBtn.addEventListener('click', function() {
        const file = fileInput.files[0];
        if (!file) {
            status.textContent = 'Please select a JSON file';
            return;
        }
        
        const reader = new FileReader();
        reader.onload = function(e) {
            try {
                const tabGroups = JSON.parse(e.target.result);
                chrome.runtime.sendMessage({
                    action: 'importTabGroups',
                    data: tabGroups
                }, function(response) {
                    status.textContent = response.message;
                });
            } catch (error) {
                status.textContent = 'Error parsing JSON file';
            }
        };
        reader.readAsText(file);
    });
});"""
        
        background_js = """chrome.runtime.onMessage.addListener(function(request, sender, sendResponse) {
    if (request.action === 'importTabGroups') {
        importTabGroups(request.data).then(result => {
            sendResponse(result);
        });
        return true; // Will respond asynchronously
    }
});

async function importTabGroups(tabGroups) {
    try {
        for (const group of tabGroups) {
            const tabs = [];
            
            // Create tabs first
            for (const tab of group.tabs) {
                const newTab = await chrome.tabs.create({
                    url: tab.url,
                    active: false
                });
                tabs.push(newTab.id);
            }
            
            // Create tab group
            if (tabs.length > 0) {
                const groupId = await chrome.tabs.group({ tabIds: tabs });
                await chrome.tabGroups.update(groupId, { title: group.name });
            }
        }
        
        return { message: `Successfully imported ${tabGroups.length} tab groups` };
    } catch (error) {
        return { message: `Error importing tab groups: ${error.message}` };
    }
}"""
        
        return {
            'manifest.json': manifest,
            'popup.html': popup_html,
            'popup.js': popup_js,
            'background.js': background_js
        }

def create_chrome_extension():
    """Create a Chrome extension for importing tab groups"""
    utils = BrowserUtils()
    extension_files = utils.create_chrome_extension_manifest()
    
    # Create extension directory
    downloads_path = Path.home() / "Downloads"
    extension_dir = downloads_path / "tab_group_importer_extension"
    extension_dir.mkdir(exist_ok=True)
    
    # Write all files
    for filename, content in extension_files.items():
        file_path = extension_dir / filename
        if filename.endswith('.json'):
            with open(file_path, 'w') as f:
                json.dump(content, f, indent=2)
        else:
            with open(file_path, 'w') as f:
                f.write(content)
    
    print(f"Chrome extension created in: {extension_dir}")
    print("\nTo install the extension:")
    print("1. Open Chrome and go to chrome://extensions/")
    print("2. Enable 'Developer mode' in the top right")
    print("3. Click 'Load unpacked' and select the extension directory")
    print("4. The extension will appear in your toolbar")
    print("5. Click the extension icon to import JSON files directly")

def show_browser_info():
    """Display information about detected browsers and profiles"""
    utils = BrowserUtils()
    
    print("=== Browser Detection ===")
    
    # Check running browsers
    running = utils.get_running_browsers()
    if running:
        print(f"Currently running: {', '.join(running)}")
        print("⚠️  Please close browsers before syncing tab groups")
    else:
        print("✅ No browsers currently running")
    
    print("\n=== Chrome Profiles ===")
    profiles = utils.detect_chrome_profiles()
    if profiles:
        for i, profile in enumerate(profiles, 1):
            print(f"{i}. {profile['name']} ({profile['folder']})")
            print(f"   Path: {profile['path']}")
    else:
        print("No Chrome profiles found")
    
    # Check Safari
    print("\n=== Safari ===")
    safari_path = Path.home() / "Library/Safari"
    if safari_path.exists():
        cloudtabs_db = safari_path / "CloudTabs.db"
        session_file = safari_path / "LastSession.plist"
        
        print(f"✅ Safari data directory found: {safari_path}")
        print(f"{'✅' if cloudtabs_db.exists() else '❌'} CloudTabs.db: {cloudtabs_db}")
        print(f"{'✅' if session_file.exists() else '❌'} LastSession.plist: {session_file}")
    else:
        print("❌ Safari data directory not found")

def convert_bookmarks_to_tabgroups(bookmarks_file):
    """Convert an HTML bookmarks file to tab groups JSON format"""
    try:
        with open(bookmarks_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Simple HTML parsing for bookmark folders
        import re
        
        tab_groups = []
        current_group = None
        
        # Find bookmark folders (H3 tags) and links (A tags)
        h3_pattern = r'<H3[^>]*>([^<]+)</H3>'
        a_pattern = r'<A[^>]*HREF="([^"]+)"[^>]*>([^<]+)</A>'
        
        lines = content.split('\n')
        in_folder = False
        
        for line in lines:
            h3_match = re.search(h3_pattern, line, re.IGNORECASE)
            if h3_match:
                if current_group and current_group['tabs']:
                    tab_groups.append(current_group)
                
                current_group = {
                    'name': h3_match.group(1),
                    'tabs': []
                }
                in_folder = True
                continue
            
            if in_folder:
                a_match = re.search(a_pattern, line, re.IGNORECASE)
                if a_match:
                    url, title = a_match.groups()
                    if current_group:
                        current_group['tabs'].append({
                            'title': title,
                            'url': url,
                            'position': len(current_group['tabs'])
                        })
        
        # Add the last group
        if current_group and current_group['tabs']:
            tab_groups.append(current_group)
        
        return tab_groups
    
    except Exception as e:
        print(f"Error converting bookmarks: {e}")
        return []

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Browser tab group utilities')
    parser.add_argument('--info', action='store_true', help='Show browser information')
    parser.add_argument('--create-extension', action='store_true', 
                       help='Create Chrome extension for importing tab groups')
    parser.add_argument('--convert-bookmarks', metavar='FILE',
                       help='Convert HTML bookmarks file to tab groups JSON')
    parser.add_argument('--output', metavar='FILE', 
                       help='Output file for converted bookmarks')
    
    args = parser.parse_args()
    
    if args.info:
        show_browser_info()
    elif args.create_extension:
        create_chrome_extension()
    elif args.convert_bookmarks:
        tab_groups = convert_bookmarks_to_tabgroups(args.convert_bookmarks)
        
        output_file = args.output or 'converted_tab_groups.json'
        with open(output_file, 'w') as f:
            json.dump(tab_groups, f, indent=2)
        
        print(f"Converted {len(tab_groups)} bookmark folders to tab groups")
        print(f"Output saved to: {output_file}")
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
