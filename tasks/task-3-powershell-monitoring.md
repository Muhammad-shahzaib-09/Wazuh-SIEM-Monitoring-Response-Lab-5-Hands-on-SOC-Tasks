# Task 3 - Monitor Windows PowerShell Activity (Script Block Logging)

| | |
|---|---|
| **Difficulty** | Beginner |
| **Time needed** | 20 minutes |
| **Runs on** | Windows endpoint (Wazuh **agent**) |
| **You will learn** | Group Policy, PowerShell Event ID 4104, `eventchannel` collection |

## 1. Goal
Turn on **PowerShell Script Block Logging**, then ship Event ID **4104** to Wazuh.

**Why it matters:** PowerShell is one of the most abused tools in real attacks (malware droppers, "living off the land"). Script Block Logging records the *actual code* PowerShell executes - even if it was obfuscated or typed interactively.

## 2. How it works
```
 PowerShell runs code ──► Event ID 4104 "Creating Scriptblock text"
        ▲                      in Microsoft-Windows-PowerShell/Operational
   (GPO enables logging)                    │ eventchannel
                                            ▼
                                  Wazuh agent ──► manager ──► rule 91816 …
```

## 3. Prerequisites
- Windows endpoint (Pro/Enterprise - `gpedit.msc` is not on Home editions) with an **Active** Wazuh agent
- Administrator access

## 4. Step-by-step

### Step 1 - Enable the policy
Run `gpedit.msc` → **Computer Configuration → Administrative Templates → Windows Components → Windows PowerShell → Turn on PowerShell Script Block Logging → Enabled**.

### Step 2 - Apply it immediately
```cmd
gpupdate /force
```
**Expected:** *Computer Policy update has completed successfully.*

### Step 3 - Run a test command (in a real PowerShell console)
```powershell
Write-Host "Test script block logging"
```
### Step 4 - Verify locally
**Event Viewer → Applications and Services Logs → Microsoft → Windows → PowerShell → Operational** → look for **Event ID 4104** *"Creating Scriptblock text"*.

### Step 5 - Forward the channel to Wazuh
Add to the agent's `ossec.conf` (before `</ossec_config>`):
```xml
<localfile>
  <location>Microsoft-Windows-PowerShell/Operational</location>
  <log_format>eventchannel</log_format>
</localfile>
```
### Step 6 - Restart and search
```powershell
Restart-Service -Name WazuhSvc
```
In the dashboard search for `4104` / look for **rule 91816** *(Powershell script querying system environment variables)*.

## 5. Evidence & what to look for

![Figure 3.1 - Group Policy - Script Block Logging](../images/task3_01_gpo-script-block-logging.png)

*Figure 3.1 - Group Policy - Script Block Logging*

> ① The policy radio button is set to **Enabled**.

![Figure 3.2 - `gpupdate /force`](../images/task3_02_gpupdate.png)

*Figure 3.2 - `gpupdate /force`*

> ① Computer **and** User policy updated successfully.

![Figure 3.3 - Test command in PowerShell](../images/task3_03_test-command.png)

*Figure 3.3 - Test command in PowerShell*

> ① The `Write-Host` test command (Windows username hidden).
>
> ② Its output - proof the command ran.

![Figure 3.4 - Event Viewer - Event ID 4104](../images/task3_04_event-viewer-4104.png)

*Figure 3.4 - Event Viewer - Event ID 4104*

> ① **Event ID 4104** entries (*Execute a Remote Command* task category) in the PowerShell/Operational log.
>
> ② Detail pane: *Event ID 4104 - Creating Scriptblock text* (the account name is hidden).

![Figure 3.5 - Agent configuration](../images/task3_05_agent-config-powershell.png)

*Figure 3.5 - Agent configuration*

> ① The Sysmon `<localfile>` block from Task 2.
>
> ② The new **PowerShell** `<localfile>` block - both use `eventchannel`.

![Figure 3.6 - Wazuh dashboard](../images/task3_06_dashboard-powershell-alerts.png)

*Figure 3.6 - Wazuh dashboard*

> ① **Rule 91816** - *Powershell script querying system environment variables* (level 4) among the agent's events.


> 💡 **Beginner tip:** you will see many 4104 events with the script text `prompt`. That is PowerShell's own prompt function running every time the console redraws - normal noise, not an attack. Learn what *normal* looks like before hunting for *bad*.

## 6. Troubleshooting
| Symptom | Fix |
|---|---|
| No 4104 events locally | Policy not applied or typed in the wrong console - re-run `gpupdate /force` and open a fresh PowerShell window. |
| Events local but not in Wazuh | Missing/typo'd `<localfile>`, or agent not restarted. |
| `gpedit.msc` not found | Windows Home. Use the registry key `HKLM\SOFTWARE\Policies\Microsoft\Windows\PowerShell\ScriptBlockLogging` → `EnableScriptBlockLogging = 1`. |

## 7. Key takeaways
- Script Block Logging = visibility into **what PowerShell actually ran**.
- Enabling the log is only half the job - the agent must be told to **collect** it.
- Expect noise; detections come from tuning and context.

> **Lab safety note:** everything here was done in an isolated lab on machines I own. Never run brute-force tools (Hydra) against systems you do not have written permission to test.

---
⬅️ [Previous: Task 3](task-2-sysmon-monitoring.md) · [🏠 Back to README](../README.md) · [Next: Task 4](task-4-bruteforce-active-response.md) ➡️
