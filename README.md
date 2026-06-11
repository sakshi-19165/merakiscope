# MerakiScope 🔭

A Python-based CLI network monitoring tool that interfaces with the Cisco Meraki Dashboard API to retrieve real-time device telemetry, track state changes, and export structured health reports.

---

## Demo

![MerakiScope demo](demo.png)

---

## Overview

MerakiScope was built to demonstrate NetDevOps principles by programmatically interacting with enterprise-grade Cisco infrastructure. It connects to the Meraki cloud platform, parses live device and uplink data across organisations, and flags state changes — the kind of visibility a Network Operations Centre engineer relies on daily.

---

## Features

- **Device status monitoring** — real-time online/offline status across all devices in an organisation
- **WAN uplink visibility** — per-device interface, IP address, and gateway information
- **State change alerting** — detects when a device drops or recovers between polling cycles
- **Daemon mode** — continuous polling loop with configurable interval via `--watch`
- **Multi-org support** — scans all linked organisations or targets a specific one via `--org`
- **JSON report export** — timestamped telemetry snapshots saved to `reports/`
- **Credential security** — API key loaded from `.env`, never hardcoded

---

## Architecture

```
CLI args (--watch / --org / --export)
        │
        ▼
  Auth layer (.env → Meraki SDK)
        │
        ▼
  Cisco Meraki API (api.meraki.com/api/v1)
        │
        ▼
   Data parser (orgs → devices → uplinks)
        │
   ┌────┴────┐
   ▼         ▼
Terminal   JSON export
output     (reports/)
```

---

## Requirements

```
Python 3.8+
meraki
python-dotenv
```

Install dependencies:

```bash
pip install meraki python-dotenv
```

---

## Setup

**1. Clone the repository**

```bash
git clone https://github.com/yourusername/merakiscope.git
cd merakiscope
```

**2. Create your `.env` file**

```bash
MERAKI_API_KEY=your_api_key_here
```

Get your API key from the Meraki Dashboard:
`Organisation → API & Webhooks → API keys and access → Generate API Key`

**3. Add `.gitignore`**

```
.env
reports/
__pycache__/
*.pyc
```

---

## Usage

**Standard one-shot scan**

```bash
python merakiscope.py
```

**Target a specific organisation**

```bash
python merakiscope.py --org "DevNet Sandbox"
```

**Daemon mode — poll every 60 seconds**

```bash
python merakiscope.py --watch 60
```

**Export telemetry to JSON**

```bash
python merakiscope.py --export json
```

**Full NOC mode — watch + export combined**

```bash
python merakiscope.py --watch 60 --export json --org "DevNet Sandbox"
```

---

## Project Structure

```
merakiscope/
├── merakiscope.py      # Main application
├── demo.png            # Terminal output screenshot
├── .env                # API key (never committed)
├── .gitignore
├── reports/            # Auto-created on first export
└── README.md
```

---

## Security Notes

- API key is loaded exclusively via environment variable — never appears in source code
- Terminal output applies name masking to obfuscate sensitive identifiers
- Raw organisation and device names are preserved only in the local JSON export

---

## Built With

- [Cisco Meraki Python SDK](https://github.com/meraki/dashboard-api-python)
- [Cisco Meraki Dashboard API v1](https://developer.cisco.com/meraki/api-v1/)
- [python-dotenv](https://pypi.org/project/python-dotenv/)

---

## Disclaimer

This tool uses a personal Meraki dashboard account with a demo organisation for development purposes. No production infrastructure was accessed.