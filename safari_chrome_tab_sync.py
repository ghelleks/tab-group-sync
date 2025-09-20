#!/usr/bin/env python3
"""
Safari-Chrome Tab Group Sync Script

This script can:
1. Export tab groups from Safari and import them to Chrome
2. Export tab groups from Chrome and import them to Safari

Requirements:
- macOS (for Safari support)
- Chrome browser
- Python 3.6+
- Required packages: psutil, plistlib (built-in)

Usage:
    python safari_chrome_tab_sync.py --safari-to-chrome
    python safari_chrome_tab_sync.py --chrome-to-safari
    python safari_chrome_tab_sync.py --export-safari output.json
    python safari_chrome_tab_sync.py --import-chrome input.json
"""

import json
import os
import sys
import argparse
import sqlite3
import plistlib
import subprocess
from pathlib import Path
from datetime import datetime
import tempfile
import shutil
from browser_utils import BrowserUtils

class TabGroupSync:
    def __init__(self, chrome_profile="Default"):
        self.safari_data_path = Path.home() / "Library/Safari"
        self.chrome_data_path = Path.home() / "Library/Application Support/Google/Chrome" / chrome_profile
        self.chrome_profile = chrome_profile
        
    def check_browsers_closed(self):
        """Check if Safari and Chrome are closed before modifying data"""
        try:
            import psutil
            for proc in psutil.process_iter(['pid', 'name']):
                if proc.info['name'] in ['Safari', 'Google Chrome']:
                    print(f"Warning: {proc.info['name']} is running. Please close it before running this script.")
                    return False
            return True
        except ImportError:
            print("Warning: Cannot check if browsers are running. Install psutil: pip install psutil")
            input("Press Enter to continue (make sure Safari and Chrome are closed)...")
            return True
    
    def export_safari_tab_groups(self):
        """Export Safari tab groups to a standardized format"""
        tab_groups = []

        # Safari stores local tab groups in SafariTabs.db (containerized app data)
        safari_tabs_db = Path.home() / "Library/Containers/com.apple.Safari/Data/Library/Safari/SafariTabs.db"

        if not safari_tabs_db.exists():
            print("Safari SafariTabs.db not found. Make sure Safari is installed and has been used.")
            return []
        
        try:
            # Create a temporary copy to avoid locking issues
            with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp:
                shutil.copy2(safari_tabs_db, tmp.name)
                temp_db = tmp.name
        except PermissionError:
            print("❌ Permission denied accessing Safari's SafariTabs.db")
            print("This is a macOS security restriction. To fix this:")
            print("1. Open System Preferences/Settings → Security & Privacy → Privacy")
            print("2. Select 'Full Disk Access' from the left sidebar")
            print("3. Click the '+' button and add your Terminal application")
            print("4. Restart Terminal and try again")
            print("\nAlternatively, you can:")
            print("- Export Safari tab groups manually as bookmarks")
            print("- Use Safari's built-in export features")
            return []
        except Exception as e:
            print(f"Error copying Safari database: {e}")
            return []

        try:
            conn = sqlite3.connect(temp_db)
            cursor = conn.cursor()
            
            # Query for tab groups and their tabs from local Safari database
            cursor.execute("""
                SELECT
                    tg.title as group_name,
                    tg.external_uuid as group_uuid,
                    tabs.title as tab_title,
                    tabs.url as tab_url,
                    tabs.order_index as position
                FROM bookmarks tg
                JOIN bookmarks tabs ON tabs.parent = tg.id
                WHERE tg.type = 1 AND tabs.type = 0
                ORDER BY tg.title, tabs.order_index
            """)
            
            current_group = None
            current_tabs = []
            
            for row in cursor.fetchall():
                group_name, group_uuid, tab_title, tab_url, position = row

                # Convert bytes to strings if necessary
                if isinstance(group_name, bytes):
                    group_name = group_name.decode('utf-8', errors='replace')
                if isinstance(tab_title, bytes):
                    tab_title = tab_title.decode('utf-8', errors='replace')
                if isinstance(tab_url, bytes):
                    tab_url = tab_url.decode('utf-8', errors='replace')

                # Ensure all values are strings (not None or other types)
                group_name = str(group_name) if group_name else "Unnamed Group"
                tab_title = str(tab_title) if tab_title else ""
                tab_url = str(tab_url) if tab_url else ""

                # Handle position field
                try:
                    position = int(position) if position is not None else 0
                except (ValueError, TypeError):
                    position = 0

                if current_group != group_name:
                    if current_group is not None:
                        tab_groups.append({
                            'name': current_group,
                            'tabs': current_tabs.copy()
                        })
                    current_group = group_name
                    current_tabs = []

                current_tabs.append({
                    'title': tab_title or tab_url or "Untitled",
                    'url': tab_url,
                    'position': position
                })
            
            # Add the last group
            if current_group is not None:
                tab_groups.append({
                    'name': current_group,
                    'tabs': current_tabs
                })
            
            conn.close()
            os.unlink(temp_db)
            
        except sqlite3.Error as e:
            print(f"Error reading Safari database: {e}")
            return []
        
        # Also try to get local tab groups from session state
        try:
            session_file = self.safari_data_path / "LastSession.plist"
            if session_file.exists():
                with open(session_file, 'rb') as f:
                    session_data = plistlib.load(f)
                
                if 'SessionWindows' in session_data:
                    for i, window in enumerate(session_data['SessionWindows']):
                        if 'TabStates' in window:
                            tabs = []
                            for tab in window['TabStates']:
                                if 'TabURL' in tab:
                                    tabs.append({
                                        'title': tab.get('TabTitle', tab['TabURL']),
                                        'url': tab['TabURL'],
                                        'position': len(tabs)
                                    })
                            
                            if tabs:
                                tab_groups.append({
                                    'name': f'Safari Window {i+1}',
                                    'tabs': tabs
                                })
        except Exception as e:
            print(f"Warning: Could not read Safari session data: {e}")
        
        return tab_groups
    
    def export_chrome_tab_groups(self):
        """Export Chrome tab groups to a standardized format"""
        tab_groups = []

        # Chrome stores tab groups in the Preferences file
        prefs_file = self.chrome_data_path / "Preferences"

        if not prefs_file.exists():
            print(f"Chrome Preferences file not found for profile '{self.chrome_profile}'.")
            print(f"Make sure Chrome is installed and the profile exists at: {self.chrome_data_path}")
            return []
        
        try:
            with open(prefs_file, 'r', encoding='utf-8') as f:
                prefs = json.load(f)
            
            # Look for tab groups in session data
            if 'tab_groups' in prefs:
                for group_id, group_data in prefs['tab_groups'].items():
                    tabs = []
                    if 'tabs' in group_data:
                        for tab in group_data['tabs']:
                            tabs.append({
                                'title': tab.get('title', tab.get('url', 'Untitled')),
                                'url': tab.get('url', ''),
                                'position': len(tabs)
                            })
                    
                    tab_groups.append({
                        'name': group_data.get('name', f'Group {group_id}'),
                        'tabs': tabs
                    })
            
        except (json.JSONDecodeError, FileNotFoundError) as e:
            print(f"Error reading Chrome preferences: {e}")
            return []
        
        # Also try to read from Current Session/Current Tabs
        try:
            current_session = self.chrome_data_path / "Current Session"
            if current_session.exists():
                # This would require parsing Chrome's session format
                # For now, we'll focus on the Preferences method
                pass
        except Exception as e:
            print(f"Warning: Could not read Chrome session data: {e}")
        
        return tab_groups
    
    def import_to_chrome(self, tab_groups):
        """Import tab groups to Chrome by creating a custom HTML bookmark file"""
        if not tab_groups:
            print("No tab groups to import")
            return
        
        # Create an HTML file that can be imported as bookmarks
        # Chrome doesn't have a direct API for tab groups, so we'll create bookmark folders
        html_content = """<!DOCTYPE NETSCAPE-Bookmark-file-1>
<!-- This is an automatically generated file. -->
<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">
<TITLE>Bookmarks</TITLE>
<H1>Bookmarks</H1>
<DL><p>
<DT><H3 ADD_DATE="1" LAST_MODIFIED="1" PERSONAL_TOOLBAR_FOLDER="true">Imported Tab Groups</H3>
<DL><p>
"""
        
        timestamp = str(int(datetime.now().timestamp()))
        
        for group in tab_groups:
            html_content += f'<DT><H3 ADD_DATE="{timestamp}" LAST_MODIFIED="{timestamp}">{group["name"]}</H3>\n<DL><p>\n'
            
            for tab in group['tabs']:
                title = tab['title'].replace('"', '&quot;').replace('<', '&lt;').replace('>', '&gt;')
                url = tab['url']
                html_content += f'<DT><A HREF="{url}" ADD_DATE="{timestamp}">{title}</A>\n'
            
            html_content += '</DL><p>\n'
        
        html_content += """</DL><p>
</DL><p>"""
        
        # Save to Downloads folder
        downloads_path = Path.home() / "Downloads"
        output_file = downloads_path / f"safari_tab_groups_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"Tab groups exported to: {output_file}")
        print("\nTo import into Chrome:")
        print("1. Open Chrome")
        print("2. Press Ctrl+Shift+O (or Cmd+Shift+O on Mac) to open Bookmark Manager")
        print("3. Click the three-dot menu and select 'Import bookmarks'")
        print(f"4. Select the file: {output_file}")
        print("5. The tab groups will appear as bookmark folders")
    
    def import_to_safari(self, tab_groups):
        """Import tab groups to Safari by creating an AppleScript"""
        if not tab_groups:
            print("No tab groups to import")
            return
        
        # Create AppleScript to open tabs in Safari
        applescript_lines = ['tell application "Safari"', '\tactivate']
        
        for group in tab_groups:
            applescript_lines.append(f'\t-- Creating group: {group["name"]}')
            applescript_lines.append('\ttell application "System Events"')
            applescript_lines.append('\t\tkey code 17 using {command down, shift down} -- Cmd+Shift+T for new tab group')
            applescript_lines.append('\tend tell')
            applescript_lines.append('\tdelay 0.5')
            
            for i, tab in enumerate(group['tabs']):
                if i == 0:
                    applescript_lines.append(f'\tset URL of current tab of front window to "{tab["url"]}"')
                else:
                    applescript_lines.append(f'\tmake new tab at end of front window with properties {{URL:"{tab["url"]}"}}')
                applescript_lines.append('\tdelay 0.2')
        
        applescript_lines.append('end tell')
        
        applescript_content = '\n'.join(applescript_lines)
        
        # Save AppleScript to Downloads folder
        downloads_path = Path.home() / "Downloads"
        script_file = downloads_path / f"chrome_to_safari_{datetime.now().strftime('%Y%m%d_%H%M%S')}.scpt"
        
        # Compile and save the AppleScript
        try:
            process = subprocess.run([
                'osacompile', 
                '-e', applescript_content,
                '-o', str(script_file)
            ], capture_output=True, text=True)
            
            if process.returncode == 0:
                print(f"AppleScript created: {script_file}")
                print("\nTo import into Safari:")
                print("1. Make sure Safari is open")
                print(f"2. Double-click the script file: {script_file}")
                print("3. The script will create new tab groups in Safari")
            else:
                print(f"Error creating AppleScript: {process.stderr}")
        except FileNotFoundError:
            print("AppleScript compiler not found. Creating text version instead.")
            
            text_file = downloads_path / f"chrome_to_safari_{datetime.now().strftime('%Y%m%d_%H%M%S')}.applescript"
            with open(text_file, 'w') as f:
                f.write(applescript_content)
            
            print(f"AppleScript text file created: {text_file}")
            print("Open this file in Script Editor and run it to import tabs to Safari")

def main():
    parser = argparse.ArgumentParser(description='Sync tab groups between Safari and Chrome')
    parser.add_argument('--safari-to-chrome', action='store_true', 
                       help='Export Safari tab groups and prepare them for Chrome import')
    parser.add_argument('--chrome-to-safari', action='store_true',
                       help='Export Chrome tab groups and prepare them for Safari import')
    parser.add_argument('--export-safari', metavar='FILE',
                       help='Export Safari tab groups to JSON file')
    parser.add_argument('--import-chrome', metavar='FILE',
                       help='Import tab groups from JSON file to Chrome')
    parser.add_argument('--export-chrome', metavar='FILE',
                       help='Export Chrome tab groups to JSON file')
    parser.add_argument('--import-safari', metavar='FILE',
                       help='Import tab groups from JSON file to Safari')
    parser.add_argument('--chrome-profile', metavar='PROFILE', default='Default',
                       help='Chrome profile to use (Default, Profile 1, Profile 2, etc.)')

    args = parser.parse_args()

    if not any([args.safari_to_chrome, args.chrome_to_safari, args.export_safari,
                args.import_chrome, args.export_chrome, args.import_safari]):
        parser.print_help()
        return

    # Validate Chrome profile if any Chrome operations are requested
    chrome_operations = [args.safari_to_chrome, args.chrome_to_safari, args.export_chrome, args.import_chrome]
    if any(chrome_operations):
        is_valid, error_msg = BrowserUtils.validate_chrome_profile(args.chrome_profile)
        if not is_valid:
            print(f"❌ Chrome profile validation failed: {error_msg}")
            print("\nAvailable Chrome profiles:")
            profiles = BrowserUtils.detect_chrome_profiles()
            if profiles:
                for profile in profiles:
                    print(f"  - {profile['folder']} ({profile['name']})")
            else:
                print("  No Chrome profiles found")
            print(f"\nUsage: --chrome-profile PROFILE_NAME")
            return
        else:
            print(f"✅ Using Chrome profile: {args.chrome_profile}")

    sync = TabGroupSync(chrome_profile=args.chrome_profile)
    
    if args.safari_to_chrome:
        print("Exporting Safari tab groups...")
        if not sync.check_browsers_closed():
            return
        
        tab_groups = sync.export_safari_tab_groups()
        if tab_groups:
            print(f"Found {len(tab_groups)} tab groups from Safari")
            sync.import_to_chrome(tab_groups)
        else:
            print("No Safari tab groups found")
    
    elif args.chrome_to_safari:
        print("Exporting Chrome tab groups...")
        if not sync.check_browsers_closed():
            return
        
        tab_groups = sync.export_chrome_tab_groups()
        if tab_groups:
            print(f"Found {len(tab_groups)} tab groups from Chrome")
            sync.import_to_safari(tab_groups)
        else:
            print("No Chrome tab groups found")
    
    elif args.export_safari:
        print("Exporting Safari tab groups to JSON...")
        tab_groups = sync.export_safari_tab_groups()
        with open(args.export_safari, 'w') as f:
            json.dump(tab_groups, f, indent=2)
        print(f"Exported {len(tab_groups)} tab groups to {args.export_safari}")
    
    elif args.export_chrome:
        print("Exporting Chrome tab groups to JSON...")
        tab_groups = sync.export_chrome_tab_groups()
        with open(args.export_chrome, 'w') as f:
            json.dump(tab_groups, f, indent=2)
        print(f"Exported {len(tab_groups)} tab groups to {args.export_chrome}")
    
    elif args.import_chrome:
        print("Importing tab groups to Chrome...")
        with open(args.import_chrome, 'r') as f:
            tab_groups = json.load(f)
        sync.import_to_chrome(tab_groups)
    
    elif args.import_safari:
        print("Importing tab groups to Safari...")
        with open(args.import_safari, 'r') as f:
            tab_groups = json.load(f)
        sync.import_to_safari(tab_groups)

if __name__ == "__main__":
    main()
