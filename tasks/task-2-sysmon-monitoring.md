# Task 2 - Monitor Windows Sysmon Events with Wazuh

| | |
|---|---|
| **Difficulty** | Beginner → Intermediate |
| **Time needed** | 30 minutes |
| **Runs on** | Windows endpoint (Wazuh **agent**) |
| **You will learn** | Sysmon, Windows Event Channels, forwarding logs with the Wazuh agent |

## 1. Goal

Install **Sysmon** (System Monitor) on a Windows machine, forward its log to Wazuh, and confirm that process-creation and other low-level events arrive as alerts.

**Why it matters:** the default Windows logs say very little about *what processes did*. Sysmon records process creation (Event ID 1), network connections (3), registry changes (13), DNS queries (22) and more - the raw material for most endpoint detections.

## 2. How it works

```
 Windows process starts ──► Sysmon driver logs it ──► Microsoft-Windows-Sysmon/Operational
                                                              │ (eventchannel)
                                                              ▼
                                        Wazuh agent ──► Wazuh manager ──► rules 92xxx ──► dashboard
```

## 3. Prerequisites
- Windows endpoint with the Wazuh agent installed and **Active** in the dashboard
- Administrator PowerShell
- Sysmon from Microsoft Sysinternals and a community config - this lab used **SwiftOnSecurity's `sysmonconfig-export.xml`** (a well-known, sensible baseline)

## 4. Step-by-step

### Step 1 - Stage the files
Download **Sysmon** (Sysinternals) and `sysmonconfig-export.xml` (SwiftOnSecurity/sysmon-config on GitHub) into `C:\Sysmon`.

### Step 2 - Install Sysmon with the config (Admin PowerShell)
```powershell
cd C:\Sysmon
.\sysmon64.exe -accepteula -i sysmonconfig-export.xml
```
**Expected:** `Sysmon service installed and started successfully.`

### Step 3 - Check it locally
Open **Event Viewer → Applications and Services Logs → Microsoft → Windows → Sysmon → Operational**. You should already see events (ID 1 = process create, ID 13 = registry value set, ...).

### Step 4 - Tell the Wazuh agent to read that log
Edit `C:\Program Files (x86)\ossec-agent\ossec.conf` (as Administrator) and add **before** `</ossec_config>`:
```xml
<localfile>
  <location>Microsoft-Windows-Sysmon/Operational</location>
  <log_format>eventchannel</log_format>
</localfile>
```
### Step 5 - Restart the agent
```powershell
Restart-Service -Name WazuhSvc
```
### Step 6 - Confirm the agent is reading the channel
Look in `C:\Program Files (x86)\ossec-agent\ossec.log` for:
`Analyzing event log: 'Microsoft-Windows-Sysmon/Operational'` - and no XML errors.

### Step 7 - Generate an event and look in the dashboard
```powershell
Start-Process notepad      # creates Sysmon Event ID 1 (process create)
```
Open **Threat Hunting → Events** for the agent. In this lab **45 Sysmon-derived alerts** appeared (rule IDs **92031, 92205, 92066, 92021**).

## 5. Evidence & what to look for

![Figure 2.1 - Sysmon installation in PowerShell](../images/task2_01_sysmon-install.png)

*Figure 2.1 - Sysmon installation in PowerShell*

> ① `Sysmon service installed and started successfully.` - driver `SysmonDrv` and service `sysmon64` are running.

![Figure 2.2 - Local Event Viewer - Sysmon/Operational](../images/task2_02_event-viewer-sysmon.png)

*Figure 2.2 - Local Event Viewer - Sysmon/Operational*

> ① Events with **Source = Sysmon**: Event ID **13** (registry value set), **1** (process create), **22** (DNS query), **4/16** (service/config state).

![Figure 2.3 - Agent log (`ossec.log`)](../images/task2_03_agent-log-sysmon-channel.png)

*Figure 2.3 - Agent log (`ossec.log`)*

> ① The agent confirms it is **analyzing** `Microsoft-Windows-Sysmon/Operational`.

![Figure 2.4 - Wazuh dashboard - 45 Sysmon-derived alerts](../images/task2_04_dashboard-sysmon-alerts.png)

*Figure 2.4 - Wazuh dashboard - 45 Sysmon-derived alerts*

> ① **45 hits** for the Windows agent; look at the `rule.id` column: 92031 *Discovery activity executed*, 92205 *PowerShell process created an executable file in Windows root folder*, 92066 *binary in a suspicious location launched by powershell.exe*, 92021 *Powershell was used to delete files or directories*.


## 6. Reading the alerts
Wazuh's built-in Sysmon rules (92xxx family) map events to attacker behaviour. Alerts like *"Discovery activity executed"* or *"PowerShell … executable file in Windows root folder"* are exactly what an analyst would triage. Many of them fire on normal admin activity too - **tuning** is part of the job.

## 7. Troubleshooting
| Symptom | Fix |
|---|---|
| No events in Event Viewer | Sysmon not running: `Get-Service sysmon64`; reinstall with `-i`. |
| Agent restarts but no Sysmon alerts | Channel name typo - it must be exactly `Microsoft-Windows-Sysmon/Operational`. |
| XML error in `ossec.log` | Unclosed tag in `ossec.conf` - re-check the `<localfile>` block. |
| Config edit has no effect | Editor not run as Administrator, or the agent service was not restarted. |

## 8. Key takeaways
- Sysmon + a good config = deep endpoint visibility for free.
- The Wazuh agent reads Windows logs through **`eventchannel`** `<localfile>` blocks.
- Always verify the whole chain: *local log → agent log → manager alert*.

> **Lab safety note:** everything here was done in an isolated lab on machines I own. Never run brute-force tools (Hydra) against systems you do not have written permission to test.

---
⬅️ [Previous: Task 2](task-1-abuseipdb-integration.md) · [🏠 Back to README](../README.md) · [Next: Task 3](task-3-powershell-monitoring.md) ➡️
