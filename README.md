# 🛡️ Wazuh SIEM Monitoring & Response Lab

![Wazuh](https://img.shields.io/badge/SIEM-Wazuh%204.14-blue) ![Sysmon](https://img.shields.io/badge/Telemetry-Sysmon-orange) ![Windows](https://img.shields.io/badge/Endpoint-Windows%2011-0078D6) ![Kali](https://img.shields.io/badge/Attacker-Kali%20Linux-557C94) ![Level](https://img.shields.io/badge/Level-Beginner%E2%86%92Intermediate-green)

A hands-on, **reproducible** SOC lab built with **Wazuh**. Five tasks take you from log collection to **automated incident response**. Every task has the commands, an explanation of *why*, annotated screenshots, expected results and troubleshooting - so a beginner can repeat it from scratch.

Completed as part of the **PSEB Digital Security & Cybersecurity** programme (Lahore).

🌐 **Live interactive page:** `https://YOUR-USERNAME.github.io/wazuh-siem-lab/` *(replace with your own GitHub username after enabling Pages)*

## 📚 Tasks

| # | Task | Level | Guide |
|---|---|---|---|
| 1 | Connect **AbuseIPDB** to Wazuh (threat-intel enrichment) | ⭐⭐⭐ | [tasks/task-1-abuseipdb-integration.md](tasks/task-1-abuseipdb-integration.md) |
| 2 | Monitor **Windows Sysmon** events | ⭐⭐ | [tasks/task-2-sysmon-monitoring.md](tasks/task-2-sysmon-monitoring.md) |
| 3 | Monitor **PowerShell** activity (Event 4104) | ⭐ | [tasks/task-3-powershell-monitoring.md](tasks/task-3-powershell-monitoring.md) |
| 4 | **SSH & RDP brute-force** detection + Active Response | ⭐⭐⭐ | [tasks/task-4-bruteforce-active-response.md](tasks/task-4-bruteforce-active-response.md) |
| 5 | **USB device** detection (Windows + Linux) | ⭐⭐ | [tasks/task-5-usb-detection.md](tasks/task-5-usb-detection.md) |

📄 **Everything in one file:** [Wazuh-SIEM-Lab_COMPLETE-REPORT.md](Wazuh-SIEM-Lab_COMPLETE-REPORT.md) (also as [PDF](Wazuh-SIEM-Lab_COMPLETE-REPORT.pdf))

## Lab environment

| Component | Details |
|---|---|
| **Wazuh Manager / Indexer / Dashboard** | Single-node Ubuntu server (`wazuh-server`) - lab IP `10.81.21.164` |
| **Windows endpoint** | Windows 11 Pro, Wazuh agent **v4.14.10**, agent name `Hadi` (ID 003), lab IP `10.81.21.231` |
| **Linux endpoint / attacker** | Kali Linux, agent `kali` (ID 004), Hydra 9.x |
| **Telemetry tools** | Sysmon v15.3 + SwiftOnSecurity config, PowerShell Script Block Logging, Windows PnP auditing |
| **Threat intelligence** | AbuseIPDB API v2 |

> The IPs above are **private lab addresses** (RFC 1918) and are not reachable from the internet. Public IPs, API keys and personal identifiers have been removed or blacked out from all screenshots.

```
                    ┌──────────────────────────────┐
                    │  Wazuh Server (Ubuntu)       │
                    │  manager + indexer + dashboard│
                    └───────▲───────────▲──────────┘
                            │ 1514/tcp  │ 1514/tcp
              events        │           │        events
   ┌────────────────────────┴──┐     ┌──┴─────────────────────────┐
   │ Windows 11 endpoint       │     │ Kali Linux endpoint        │
   │ Sysmon · PowerShell logs  │     │ journald / kernel USB logs │
   │ RDP · USB (PnP) auditing  │     │ (also used for Hydra tests)│
   └───────────────────────────┘     └────────────────────────────┘
```

## 🚀 How to follow along
1. Build the lab above (a Wazuh server VM + one Windows VM + one Kali VM is enough; 16 GB RAM host recommended).
2. Do the tasks **in order** - later tasks reuse earlier configuration.
3. Use the files in [`configs/`](configs) as reference snippets and replace every `<PLACEHOLDER>` with your own values.
4. Screenshots are annotated: orange boxes with numbers ①②③ point to the exact evidence; the caption explains each number.

## 📁 Repository structure
```
├── index.html                                   ← interactive GitHub Pages site
├── README.md
├── Wazuh-SIEM-Lab_COMPLETE-REPORT.md / .pdf   ← all tasks combined
├── tasks/                                       ← one guide per task
├── configs/                                     ← reference configs & script (placeholders only)
├── images/                                      ← annotated, sanitised screenshots
└── LINKEDIN_POST.md                             ← ready-to-use post text
```

## Results at a glance

| # | Task | What was detected / automated | Key Wazuh rules |
|---|---|---|---|
| 1 | AbuseIPDB integration | Source IPs of failed SSH logins are auto-checked; result added as a new alert | 5710 → **100200** (custom) |
| 2 | Sysmon monitoring | Sysmon events (process create, registry, DNS) ingested; 45 alerts in the test window | 92031, 92205, 92066, 92021 |
| 3 | PowerShell logging | Script Block Logging (Event 4104) collected and alerted | 91816 |
| 4 | Brute-force + Active Response | SSH & RDP brute-force detected; attacker IP **auto-blocked** then auto-released | 5712, 651, 652 · 60204, 655 |
| 5 | USB detection | USB insertion on Windows and Linux detected | 60227 · 81101, 81102 |

## Skills demonstrated
- SIEM deployment & operation (**Wazuh**): agents, `ossec.conf`, custom integrations, custom rules, active response
- Endpoint telemetry: **Sysmon**, PowerShell Script Block Logging, Windows audit policy
- **Threat-intelligence enrichment** (AbuseIPDB API)
- Attack simulation in a safe lab (**Hydra**) and verification of detections
- Linux + Windows administration, log analysis, documentation of evidence

## MITRE ATT&CK mapping (reference)
| Task | Technique |
|---|---|
| 1, 4 (SSH) | T1110.001 Brute Force: Password Guessing *(shown in the rule 5710 alert)* |
| 3 | T1059.001 Command and Scripting Interpreter: PowerShell |
| 4 (RDP) | T1110 Brute Force · T1021.001 Remote Services: RDP |
| 5 | T1200 Hardware Additions · T1052.001 Exfiltration over USB |

## Possible next steps
- Raise severity automatically for AbuseIPDB scores ≥ 50 (optional rule in `configs/local_rules.xml`)
- Add an **allow-list** to active response so trusted/admin IPs are never blocked
- Send high-severity alerts to email/Slack/TheHive
- Write custom detection rules for specific Sysmon events (e.g. encoded PowerShell)

## Security & hygiene notes
- No credentials, API keys or public IPs are published in this repository.
- If a secret ever appears in a screenshot, **rotate it** - blacking it out afterwards is not enough.
- Brute-force tools were used **only** against lab machines owned by the author.

## ⚠️ Disclaimer
Educational lab. Only test on systems you own or have explicit written permission to test. Configs are reference examples - review before using anywhere real.

## 👤 Author
**Muhammad Shahzaib** - BS Cyber Security | aspiring SOC Analyst  
🔗 [LinkedIn](https://www.linkedin.com/in/muhammad-shahzaib-jatt)
