<div class="title">

# Wazuh SIEM Monitoring & Response Lab
### Complete Practical Report - 5 Tasks

**Author:** Muhammad Shahzaib  
**Programme:** PSEB Digital Security & Cybersecurity (Lahore)  
**Date:** 12 December 2026  
**Tools:** Wazuh · Sysmon · AbuseIPDB · Hydra · Kali Linux · Windows 11 · Ubuntu

</div>

## Contents
1. [Lab environment](#lab-environment)
2. [Task 1 - AbuseIPDB integration](#task-1)
3. [Task 2 - Sysmon monitoring](#task-2)
4. [Task 3 - PowerShell monitoring](#task-3)
5. [Task 4 - SSH & RDP brute-force + Active Response](#task-4)
6. [Task 5 - USB detection (Windows + Linux)](#task-5)
7. [Results, skills & next steps](#results-at-a-glance)

> **How to read the screenshots:** orange boxes with numbers ①②③ highlight the exact evidence; the caption under each figure explains every number. Public IPs, API keys and personal identifiers were removed or blacked out.

> **Lab safety note:** everything here was done in an isolated lab on machines I own. Never run brute-force tools (Hydra) against systems you do not have written permission to test.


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


<a id="task-1"></a>

# Task 1 - Connect AbuseIPDB to Wazuh (IP reputation enrichment)

| | |
|---|---|
| **Difficulty** | Intermediate (needs a small script + `ossec.conf` edit) |
| **Time needed** | 30-45 minutes |
| **Runs on** | Wazuh **Manager** (Ubuntu) |
| **You will learn** | Wazuh custom integrations, `integratord`, custom rules, threat-intel enrichment |

## 1. Goal

Whenever Wazuh raises an alert that contains a **source IP**, automatically ask [AbuseIPDB](https://www.abuseipdb.com/) *"is this IP known to be malicious?"* and write the answer back into Wazuh as a **new enriched alert**.

**Why it matters:** a SOC analyst sees thousands of IPs. Instead of copy-pasting each one into a website, the SIEM does the lookup and shows the *abuse confidence score* next to the alert - this is a very common real SOC workflow.

## 2. How it works

```
 sshd log line ──► Wazuh rule 5710 fires ──► integratord runs custom-abuseipdb
 (failed login)    (non-existent user)        │
                                              ▼
                                  AbuseIPDB API  /api/v2/check
                                              │
                                              ▼
              new alert: rule 100200  "AbuseIPDB: <IP> checked, score N"
```

## 3. Prerequisites

- A working Wazuh manager (single node is fine) and shell access with `sudo`
- A free AbuseIPDB account (free plan has a daily request limit - check their pricing page)
- Python 3 on the Wazuh server (`python3 --version`)
- Basic comfort with `nano` and reading JSON

## 4. Step-by-step

### Step 1 - Get an API key
1. Sign up at **abuseipdb.com** and log in.
2. Go to **Account → API → Create Key** and copy it.
3. Treat the key like a password. **Never commit it to GitHub.** Use a placeholder (`<YOUR_ABUSEIPDB_API_KEY>`) in anything you publish.

### Step 2 - Create the integration script
```bash
sudo nano /var/ossec/integrations/custom-abuseipdb
```
The script must:
- read the alert JSON file that Wazuh passes as argument 1 and the API key as argument 2,
- extract `data.srcip`,
- **skip private / loopback / reserved IPs** (AbuseIPDB cannot score them),
- call the AbuseIPDB v2 `/check` endpoint,
- send the result back to Wazuh as a new event.

A clean, commented reference implementation is in [`configs/custom-abuseipdb`](configs/custom-abuseipdb) (written for this guide - adapt as needed).

### Step 3 - Set permissions
```bash
sudo chmod 750 /var/ossec/integrations/custom-abuseipdb
sudo chown root:wazuh /var/ossec/integrations/custom-abuseipdb
```
*Why:* `integratord` runs as the `wazuh` group; if the file is not executable by that group the integration silently fails.

### Step 4 - Add the integration block to `ossec.conf`
```bash
sudo nano /var/ossec/etc/ossec.conf
```
Add this **inside** `<ossec_config>` (before the closing tag):
```xml
<integration>
  <name>custom-abuseipdb</name>
  <api_key><YOUR_ABUSEIPDB_API_KEY></api_key>
  <rule_id>5710</rule_id>
  <alert_format>json</alert_format>
</integration>
```
- `name` **must** start with `custom-` and match the script file name.
- `rule_id 5710` = *sshd: attempt to login using a non-existent user* - only alerts from this rule are sent to AbuseIPDB (saves your API quota).

### Step 5 - Add the custom rule that displays the result
The enrichment event needs a rule so it appears as an alert. Add to `/var/ossec/etc/rules/local_rules.xml` (reference rule in [`configs/local_rules.xml`](configs/local_rules.xml)) - in this lab it is **rule 100200**.

### Step 6 - Validate and restart
```bash
sudo /var/ossec/bin/wazuh-analysisd -t          # config + rules syntax check
sudo systemctl restart wazuh-manager
sudo grep -i integrator /var/ossec/logs/ossec.log | tail -5
```
**Expected:** `Enabling integration for: 'custom-abuseipdb'`.

### Step 7 - Trigger a test event
Write a fake failed SSH login into the system log, using a **real public IP** (reserved ranges are skipped by the script):
```bash
logger -t sshd "Failed password for invalid user testuser from <PUBLIC_TEST_IP> port 55443 ssh2"
sudo tail -n 50 /var/ossec/logs/alerts/alerts.json | grep -i "<first-octets-of-the-IP>"
```

## 5. Evidence & what to look for

![Figure 1.1 - Test trigger and alert enrichment (terminal)](images/task1_01_test-trigger-and-enrichment.png)

*Figure 1.1 - Test trigger and alert enrichment (terminal)*

> ① The fake failed-login (`logger`) command - the public IP is hidden in this published version.
>
> ② The **two alerts** in `alerts.json`: rule **5710** (non-existent user) followed by the **AbuseIPDB enrichment** block with `abuse_confidence_score` 4, `country_code` PK, `usage_type` Fixed Line ISP.
>
> ③ `integratord` log line confirming **`Enabling integration for: 'custom-abuseipdb'`**.

![Figure 1.2 - Wazuh dashboard - enriched alert](images/task1_02_dashboard-rule-100200.png)

*Figure 1.2 - Wazuh dashboard - enriched alert*

> ① Row with **rule 100200** - *AbuseIPDB: &lt;IP&gt; checked, score 4* (IP hidden).
>
> ② Search filter used: `AbuseIPDB`.


## 6. How to read the result

| Field | Meaning |
|---|---|
| `abuse_confidence_score` | 0-100. How confident AbuseIPDB is that the IP is abusive. **4 = almost certainly clean / low risk.** Analysts usually escalate at higher scores (e.g. ≥ 50-75). |
| `total_reports` | Number of abuse reports in the lookback window. |
| `country_code`, `isp`, `domain`, `usage_type` | Context about who owns the IP (here: a fixed-line ISP in Pakistan). |

## 7. Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| No `Enabling integration` line | Typo in `ossec.conf` (run `wazuh-analysisd -t`), or manager not restarted. |
| Integration enabled but no rule 100200 | Script not executable (`chmod 750`), wrong owner, or the custom rule is missing. Check `/var/ossec/logs/integrations.log`. |
| Score never appears for private IPs | Expected - private/loopback/reserved IPs are skipped on purpose. |
| HTTP 429 from AbuseIPDB | Daily free quota exhausted - narrow `<rule_id>` or wait. |

## 8. Key takeaways
- A SIEM becomes far more useful when alerts are **enriched with threat intelligence**.
- Custom integrations are just *script + `<integration>` block + a rule to show the output*.
- Always **filter** which rules trigger lookups (cost and noise control) and **never publish API keys**.

> ⚠️ **Security reminder:** if an API key ever appears in a screenshot, document or commit, **revoke it and generate a new one**.



<a id="task-2"></a>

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

![Figure 2.1 - Sysmon installation in PowerShell](images/task2_01_sysmon-install.png)

*Figure 2.1 - Sysmon installation in PowerShell*

> ① `Sysmon service installed and started successfully.` - driver `SysmonDrv` and service `sysmon64` are running.

![Figure 2.2 - Local Event Viewer - Sysmon/Operational](images/task2_02_event-viewer-sysmon.png)

*Figure 2.2 - Local Event Viewer - Sysmon/Operational*

> ① Events with **Source = Sysmon**: Event ID **13** (registry value set), **1** (process create), **22** (DNS query), **4/16** (service/config state).

![Figure 2.3 - Agent log (`ossec.log`)](images/task2_03_agent-log-sysmon-channel.png)

*Figure 2.3 - Agent log (`ossec.log`)*

> ① The agent confirms it is **analyzing** `Microsoft-Windows-Sysmon/Operational`.

![Figure 2.4 - Wazuh dashboard - 45 Sysmon-derived alerts](images/task2_04_dashboard-sysmon-alerts.png)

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



<a id="task-3"></a>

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

![Figure 3.1 - Group Policy - Script Block Logging](images/task3_01_gpo-script-block-logging.png)

*Figure 3.1 - Group Policy - Script Block Logging*

> ① The policy radio button is set to **Enabled**.

![Figure 3.2 - `gpupdate /force`](images/task3_02_gpupdate.png)

*Figure 3.2 - `gpupdate /force`*

> ① Computer **and** User policy updated successfully.

![Figure 3.3 - Test command in PowerShell](images/task3_03_test-command.png)

*Figure 3.3 - Test command in PowerShell*

> ① The `Write-Host` test command (Windows username hidden).
>
> ② Its output - proof the command ran.

![Figure 3.4 - Event Viewer - Event ID 4104](images/task3_04_event-viewer-4104.png)

*Figure 3.4 - Event Viewer - Event ID 4104*

> ① **Event ID 4104** entries (*Execute a Remote Command* task category) in the PowerShell/Operational log.
>
> ② Detail pane: *Event ID 4104 - Creating Scriptblock text* (the account name is hidden).

![Figure 3.5 - Agent configuration](images/task3_05_agent-config-powershell.png)

*Figure 3.5 - Agent configuration*

> ① The Sysmon `<localfile>` block from Task 2.
>
> ② The new **PowerShell** `<localfile>` block - both use `eventchannel`.

![Figure 3.6 - Wazuh dashboard](images/task3_06_dashboard-powershell-alerts.png)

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



<a id="task-4"></a>

# Task 4 - SSH & RDP Brute-Force Detection and Automatic Blocking (Active Response)

| | |
|---|---|
| **Difficulty** | Intermediate |
| **Time needed** | 60-90 minutes |
| **Runs on** | Wazuh manager, Windows agent, Kali Linux (attacker) |
| **You will learn** | Brute-force detection rules, Wazuh Active Response, Hydra (in a lab), safe testing |

## 1. Goal
Detect **SSH** and **RDP** password-guessing attacks and make Wazuh **automatically block the attacker's IP** for a limited time.

**Why it matters:** brute-force is among the most common attacks against exposed services. Detection + automatic containment shortens the time an attacker can keep guessing passwords.

## 2. How it works
```
 Kali (Hydra) ──► many failed logins ──► Wazuh rule 5712 (SSH) / 60204 (RDP)
                                                │
                                                ▼
                               Active Response: firewall-drop (Linux) / win_route-null (Windows)
                                                │ blocks attacker IP for 180 s, then auto-unblocks
                                                ▼
                               alerts: 651/652 (SSH block/unblock)   655 (RDP block)
```

## 3. Prerequisites
- Wazuh manager (Linux) monitoring its own SSH logs
- Windows endpoint with an **Active** agent, and Remote Desktop available
- Kali Linux VM with Hydra (`sudo apt install hydra -y`)
- **All machines are yours and isolated.** Never aim Hydra at anything you do not own.

## 4. Part A - SSH brute-force

### Step 1 - Back up the manager config
```bash
sudo cp /var/ossec/etc/ossec.conf /var/ossec/etc/ossec.conf.task4.bak
```
### Step 2 - Add the SSH active response
Inside `<ossec_config>`:
```xml
<active-response>
  <command>firewall-drop</command>
  <location>local</location>
  <rules_id>5712,5763</rules_id>
  <timeout>180</timeout>
</active-response>
```
- `firewall-drop` = built-in Linux command that adds a firewall rule.
- `rules_id` = alerts that trigger it (5712 and 5763 are SSH brute-force rules).
- `timeout 180` = automatic **unblock after 180 seconds** (so you never lock yourself out for good).

### Step 3 - Validate and restart
```bash
sudo /var/ossec/bin/wazuh-analysisd -t && sudo systemctl restart wazuh-manager
```
### Step 4 - Attack from Kali (lab only)
```bash
printf "123456\npassword\nadmin\nqwerty\ntest123\nletmein\nwelcome\nabc123\n" > small.txt
hydra -l fakeuser -P small.txt -t 4 ssh://<WAZUH_SERVER_IP>
```
Hydra tries 8 passwords for a **non-existent** user (`fakeuser`) - harmless but enough to trip the rule.

### Step 5 - Watch the detection and the block
```bash
sudo tail -f /var/ossec/logs/alerts/alerts.json | grep 5712
sudo tail -f /var/ossec/logs/active-responses.log
```
**Expected:** rule **5712** (level 10), then `firewall-drop add`, and exactly 180 s later `firewall-drop delete`.

### Evidence - SSH

![Figure 4.1 - Active-response block in ossec.conf](images/task4_01_active-response-config.png)

*Figure 4.1 - Active-response block in ossec.conf*

> ① The `<active-response>` block for rules `5712,5763` with a 180-second timeout. *(The AbuseIPDB API key above it from Task 1 is hidden.)*

![Figure 4.2 - Hydra against SSH](images/task4_02_hydra-ssh.png)

*Figure 4.2 - Hydra against SSH*

> ① The Hydra command (8 passwords, 4 parallel tasks).
>
> ② Result: `0 valid password found` - the attack failed, but it was **detected**.

![Figure 4.3 - Alert and active-response log](images/task4_03_ssh-alert-and-active-response-log.png)

*Figure 4.3 - Alert and active-response log*

> ① Rule **5712** in `alerts.json`.
>
> ② *Host Blocked by firewall-drop Active Response* entry (followed later by the unblock).

![Figure 4.4 - Dashboard - rule 5712](images/task4_04_dashboard-rule-5712.png)

*Figure 4.4 - Dashboard - rule 5712*

> ① The **level 10** alert *sshd: brute force trying to get access to the system. Non existent user.*
>
> ② Search filter `rule.id: 5712`.

![Figure 4.5 - Dashboard - active response events](images/task4_05_dashboard-active-response-ssh.png)

*Figure 4.5 - Dashboard - active response events*

> ① Rule **651** *Host Blocked by firewall-drop* and rule **652** *Host Unblocked* - the block and the automatic release.


## 5. Part B - RDP brute-force

### Step 6 - Enable Remote Desktop on the Windows endpoint
**Settings → System → Remote Desktop → On** (port 3389; leaving *Network Level Authentication* enabled is recommended).

![Figure 4.6 - Remote Desktop enabled](images/task4_06_rdp-enabled.png)

*Figure 4.6 - Remote Desktop enabled*

> ① Remote Desktop switched **On**.
>
> ② Listening on port **3389**.


### Step 7 - Attack from Kali (lab only)
```bash
hydra -l fakeuser -P small.txt rdp://<WINDOWS_AGENT_IP>
```
Hydra warns that RDP dislikes many parallel connections (use `-t 1`-`4`) and that its RDP module is experimental - expected.

![Figure 4.7 - Hydra against RDP](images/task4_07_hydra-rdp.png)

*Figure 4.7 - Hydra against RDP*

> ① The Hydra RDP command.
>
> ② Hydra attacking the RDP port 3389.


### Step 8 - Add the Windows active response (manager `ossec.conf`)
```xml
<active-response>
  <command>win_route-null</command>
  <location>local</location>
  <rules_id>60204</rules_id>
  <timeout>180</timeout>
</active-response>
```
`win_route-null` adds a **null route** on the Windows machine so traffic to/from the attacker IP is dropped. Restart the manager again, then **re-run Hydra**.

![Figure 4.8 - Dashboard - RDP brute-force detection](images/task4_08_dashboard-rule-60204.png)

*Figure 4.8 - Dashboard - RDP brute-force detection*

> ① **1,331 events** in the selected time window for the Windows agent (mostly rule 60122 *Logon Failure - Unknown user or bad password*).
>
> ② Rule **60204** - *Multiple Windows Logon Failures* (level 10): the brute-force detection.

![Figure 4.9 - Dashboard - RDP active response](images/task4_09_dashboard-route-null-block.png)

*Figure 4.9 - Dashboard - RDP active response*

> ① Rule **655** *Host Blocked by route-null Active Response* - the automatic block.
>
> ② Rule **60204** about a second earlier (the list is newest-first) - detection first, then automatic response.


## 6. Troubleshooting
| Symptom | Fix |
|---|---|
| Detected but never blocked | Active-response block misplaced/typo'd, or the agent running the response is offline. Check `/var/ossec/logs/active-responses.log` (Linux) or `ossec.log` (Windows). |
| Blocked forever | `<timeout>` missing - always set one. Remove stuck rules with `sudo iptables -L -n` / `route print`. |
| Hydra RDP shows `connection failed` | Lower threads (`-t 1`), confirm RDP is on and the firewall allows 3389. |
| You blocked yourself | Never test from your admin machine; use the Kali VM and a short timeout. |

## 7. Key takeaways
- **Detect → respond** can be automated, but always with a **timeout** and an **allow-list** in production.
- The same idea works on Linux (`firewall-drop`) and Windows (`win_route-null`).
- Document the *evidence chain*: attack command → alert → active-response log → dashboard.



<a id="task-5"></a>

# Task 5 - USB Device Detection on Windows and Linux

| | |
|---|---|
| **Difficulty** | Beginner → Intermediate |
| **Time needed** | 30-45 minutes |
| **Runs on** | Windows endpoint + Kali Linux endpoint (both Wazuh agents) |
| **You will learn** | Windows PnP auditing (Event 6416), Linux kernel/USB logs, adding a second agent |

## 1. Goal
Be alerted when a **USB storage device** is plugged into a Windows **and** a Linux endpoint.

**Why it matters:** removable media is a classic path for data theft and malware delivery. Knowing *when and where* a USB device appeared is a basic insider-threat control.

## 2. How it works
```
 Windows: USB plugged ► Security Event 6416 ► Wazuh rule 60227 (level 8)
 Linux  : USB plugged ► kernel/journal log  ► Wazuh rules 81101 (attached) / 81102 (disconnected)
```

## 3. Prerequisites
- Windows agent **Active**; elevated Command Prompt
- A Linux machine (Kali used here) that can reach the manager
- A USB flash drive (a throw-away one is best)

## 4. Part A - Windows

### Step 1 - Enable Plug and Play auditing (elevated CMD)
```cmd
auditpol /set /subcategory:"Plug and Play Events" /success:enable
```
**Expected:** *The command was successfully executed.*

### Step 2 - Plug in the USB drive and check Event Viewer
**Event Viewer → Windows Logs → Security** → **Event ID 6416** *"A new external device was recognized by the system."*

### Step 3 - Check Wazuh
In the agent's events look for **rule 60227** *(A new external device was recognized by the system, level 8)*.

![Figure 5.1 - Enable PnP auditing](images/task5_01_enable-pnp-auditing.png)

*Figure 5.1 - Enable PnP auditing*

> ① The `auditpol` command.
>
> ② Success message.

![Figure 5.2 - Event Viewer - Event ID 6416](images/task5_02_event-viewer-6416.png)

*Figure 5.2 - Event Viewer - Event ID 6416*

> ① Rows with **Event ID 6416** - *Plug and Play Events*.
>
> ② Detail pane: the **Device Name** of the USB drive (hidden in this version).

![Figure 5.3 - Wazuh dashboard - rule 60227](images/task5_03_dashboard-rule-60227.png)

*Figure 5.3 - Wazuh dashboard - rule 60227*

> ① Eight **rule 60227** (level 8) alerts - one per recognised device event.


> ✅ **Bonus:** in Figure 3.6 you can also see Wazuh's SCA check *"CIS Microsoft Windows 11 Enterprise Benchmark: Ensure 'Audit PNP Activity' is set to include 'Success'"* change from **failed to passed** after this step - a nice confirmation that the audit policy is now active.

## 5. Part B - Linux (Kali)

### Step 4 - Register the Linux agent
Install the Wazuh agent on Kali pointing to your manager (see the Wazuh docs: *Install Wazuh agent → Linux (APT)*), then:
```bash
sudo systemctl daemon-reload
sudo systemctl enable --now wazuh-agent
```
It appears in the dashboard as agent **kali (ID 004)**.

![Figure 5.4 - Agents list](images/task5_04_linux-agent-registered.png)

*Figure 5.4 - Agents list*

> ① Agent **kali (004)** registered. Right after registration it shows *never connected* until the agent service starts and connects - the alerts in Figure 5.6 prove it did.
>
> ② The Windows agent for comparison: **active**.


### Step 5 - Plug / unplug a USB device and confirm at kernel level
```bash
sudo journalctl -k | grep -i usb
```
![Figure 5.5 - Kernel log](images/task5_05_linux-kernel-log.png)

*Figure 5.5 - Kernel log*

> ① The kernel logs the USB event (`usb 1-2: USB disconnect`).


### Step 6 - Check Wazuh
Select the `kali` agent and search `usb`.

![Figure 5.6 - Dashboard - Linux USB alerts](images/task5_06_dashboard-usb-rules-81101-81102.png)

*Figure 5.6 - Dashboard - Linux USB alerts*

> ① Rules **81101** *Attached USB Storage* and **81102** *USB device disconnected* (level 3).
>
> ② **4 hits** for the search `usb`.


## 6. Troubleshooting
| Symptom | Fix |
|---|---|
| No 6416 events on Windows | Audit policy not enabled - re-run `auditpol`, verify with `auditpol /get /subcategory:"Plug and Play Events"`. |
| Windows alerts missing in Wazuh | Security channel not collected (it is by default - check agent is Active). |
| Linux agent stays *never connected* | Wrong manager IP, firewall on ports 1514/1515, or agent service not started. |
| Hard to find Linux USB alerts | Filter by agent and search `usb`. |

## 7. Key takeaways
- Windows needs **auditing enabled first**; Linux gets USB events from the kernel log automatically.
- One manager can watch **mixed OS** endpoints - the main advantage of a SIEM.
- USB alerts are most valuable when combined with *who* and *which host*.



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


---
**Muhammad Shahzaib** · [LinkedIn](https://www.linkedin.com/in/muhammad-shahzaib-jatt)
