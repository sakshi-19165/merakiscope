import os
import json
import time
import argparse
import meraki
from datetime import datetime
from dotenv import load_dotenv

# FIX 1: Added 'r' prefix to prevent SyntaxWarning on escape characters
BANNER = r"""
  __  __               _    _  _____                    
 |  \/  | ___ _ __ __ _| | _(_)/ ____| ___ ___  _ __   ___ 
 | \  / |/ _ \ '__/ _` | |/ / | (___  / __/ _ \| '_ \ / _ \
 | |\/| |  __/ | | (_| |   <| |\___ \| (_| (_) | |_) |  __/
 |_|  |_|\___|_|  \__,_|_|\_\_|_____/\___\___/| .__/ \___|
                                              |_|         
 Enterprise Telemetry & Health Dashboard v3.1 (Daemon)
==========================================================
"""

def mask_name(name):
    """Obfuscates sensitive identifiers for terminal display."""
    if not name: return "Unknown"
    words = str(name).split()
    masked = []
    for word in words:
        if len(word) <= 2:
            masked.append(word)
        else:
            masked.append(word[0] + "*" * (len(word) - 2) + word[-1])
    return " ".join(masked)

def init_dashboard():
    """Authenticates and initializes the Meraki SDK."""
    load_dotenv()
    api_key = os.getenv('MERAKI_API_KEY')
    if not api_key:
        raise ValueError("🚨 API Key not found! Please ensure your .env file is configured correctly.")
        
    return meraki.DashboardAPI(
        api_key, 
        output_log=False, 
        suppress_logging=True,
        base_url='https://api.meraki.com/api/v1'
    )

def run_scan(dashboard, args, device_state_history):
    """Executes a single polling cycle of the Meraki API."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    display_time = datetime.now().strftime("%H:%M:%S")
    export_data = {}
    
    print(f"\n[{display_time}] 🔭 Initiating Telemetry Scan...")
    
    try:
        organizations = dashboard.organizations.getOrganizations()
        
        if not organizations:
            print("   ⚠️ No organizations found linked to this API key.")
            return device_state_history
            
        for org in organizations:
            org_id = org['id']
            raw_org_name = org['name']
            
            # Skip organizations if the user specified a target via CLI
            if args.org.lower() != 'all' and args.org.lower() not in raw_org_name.lower():
                continue
                
            print(f"\n✅ Scope Locked: {mask_name(raw_org_name)}")
            print("-" * 58)
            
            export_data[org_id] = {"organization_name": raw_org_name, "devices": []}
            
            try:
                statuses = dashboard.organizations.getOrganizationDevicesStatuses(org_id)
                
                # FIX 2: Gracefully handle empty organizations that throw 404s on uplink queries
                try:
                    uplinks = dashboard.organizations.getOrganizationDevicesUplinksAddressesByDevice(org_id)
                except meraki.APIError:
                    uplinks = []
                    
                uplink_map = {device['serial']: device.get('uplinks', []) for device in uplinks}
                
                if not statuses:
                    print("   ⚠️ No hardware found in this organization.")
                    continue
                    
                for index, device in enumerate(statuses, start=1):
                    serial = device.get('serial')
                    raw_dev_name = device.get('name', serial)
                    current_status = device.get('status', 'offline')
                    
                    # --- STATE TRACKING & INCIDENT LOGGING ---
                    previous_status = device_state_history.get(serial)
                    if previous_status and previous_status != current_status:
                        alert_type = "🟢 RECOVERED" if current_status == "online" else "🔴 DROPPED"
                        print(f"   🚨 [STATE CHANGE] {mask_name(raw_dev_name)} ({serial}) {alert_type}: {previous_status} -> {current_status}")
                    
                    # Update the history tracker
                    device_state_history[serial] = current_status
                    
                    # Log to JSON export
                    device_export = {
                        "name": raw_dev_name,
                        "serial": serial,
                        "status": current_status,
                        "uplinks": []
                    }
                    
                    # Terminal Output formatting (Masked & Limited to 5 to avoid console flooding)
                    if index <= 5:
                        status_flag = "🟢 ONLINE" if current_status == "online" else "🔴 OFFLINE"
                        print(f"   {index:02d}. [Device] -> {mask_name(raw_dev_name)} | {status_flag}")
                    
                    # Process Uplinks
                    device_uplinks = uplink_map.get(serial, [])
                    for ul in device_uplinks:
                        intf = ul.get('interface', 'Unknown')
                        address_list = ul.get('addresses', [])
                        ip = address_list[0].get('address', 'N/A') if address_list else 'N/A'
                        gw = address_list[0].get('gateway', 'N/A') if address_list else 'N/A'
                        
                        device_export['uplinks'].append({"interface": intf, "ip": ip, "gateway": gw})
                        if index <= 5:
                            print(f"       WAN ({intf.upper():>4}) : IP {ip:<15} | GW {gw}")
                            
                    if index <= 5:
                        print("       " + "." * 42)
                        
                    export_data[org_id]["devices"].append(device_export)
                
                if len(statuses) > 5:
                    print(f"   ... {len(statuses) - 5} additional devices processed silently.")
                    
            except meraki.APIError:
                print("   🔒 API Access Restricted (Insufficient Permissions). Skipping.")
                
        # Export logic handled cleanly at the end of the scan
        if args.export == 'json':
            # FIX 3: Ensure reports directory exists to prevent root folder clutter
            os.makedirs("reports", exist_ok=True)
            filename = f"reports/merakiscope_report_{timestamp}.json"
            
            with open(filename, 'w') as file:
                json.dump(export_data, file, indent=4)
            print(f"💾 Telemetry securely exported to: {filename}")
            
    except Exception as e:
        print(f"\n❌ Scan Execution Error: \n{e}")
        
    return device_state_history

def main():
    # Set up the Command Line Interface (CLI)
    parser = argparse.ArgumentParser(description="MerakiScope Enterprise Network Monitor")
    parser.add_argument("--watch", type=int, metavar="SECONDS", help="Run continuously with a delay between scans")
    parser.add_argument("--export", choices=['json'], help="Export raw telemetry to file")
    parser.add_argument("--org", default="all", help="Target a specific organization name (default: all)")
    args = parser.parse_args()

    print(BANNER)
    
    try:
        dashboard = init_dashboard()
    except Exception as e:
        print(e)
        return

    # Dictionary to track device states across loops
    device_state_history = {}

    if args.watch:
        print(f"🔄 Launching Daemon Mode. Polling interval set to {args.watch} seconds.")
        print("Press Ctrl+C to terminate.")
        try:
            while True:
                device_state_history = run_scan(dashboard, args, device_state_history)
                time.sleep(args.watch)
        except KeyboardInterrupt:
            print("\n🛑 Daemon terminated by user. Shutting down gracefully.")
    else:
        # Standard one-shot execution
        run_scan(dashboard, args, device_state_history)
        print("\n🏁 Execution complete.")

if __name__ == "__main__":
    main()