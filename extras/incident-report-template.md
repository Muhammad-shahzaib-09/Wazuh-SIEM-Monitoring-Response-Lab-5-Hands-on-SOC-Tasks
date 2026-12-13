# Analyst Notes - MITRE Coverage, Limits and Incident Report Template

## 1. MITRE ATT&CK coverage of this lab

| Task | Technique | Tactic | What Wazuh showed |
|---|---|---|---|
| 1, 4 (SSH) | T1110.001 Password Guessing | Credential Access | rules 5710, 5712 |
| 4 (RDP) | T1110 Brute Force · T1021.001 Remote Services: RDP | Credential Access · Lateral Movement | rules 60122, 60204 |
| 3 | T1059.001 PowerShell | Execution | rule 91816, Event 4104 |
| 2 | Process, registry and DNS telemetry | Discovery / Execution | rules 92031, 92205, 92066, 92021 |
| 5 | T1200 Hardware Additions · T1052.001 Exfiltration over USB | Initial Access · Exfiltration | rules 60227, 81101, 81102 |

## 2. Known limits of this lab (honest tuning notes)
- **AbuseIPDB skips private IPs.** Attacks from the Kali VM (private address) are never scored; Task 1 needed a real public test IP.
- **Active Response is time-limited.** The 180 s timeout is for safety in a lab; production needs a longer block plus an allow-list.
- **PowerShell 4104 is noisy.** The console's own `prompt` function logs constantly; tuning is needed before alerting on it.
- **Rule 5712 needs a non-existent user.** Password guessing for a real account is covered by a different rule (5763), which is why both are listed.
- **Sysmon rules also fire on admin work.** Discovery alerts are normal for a lab administrator, so they need baselining.

## 3. Incident report template
Copy this for any alert you investigate.

| Field | Your notes |
|---|---|
| Incident title | e.g. SSH brute force against wazuh-server |
| Detected by | rule ID, level, dashboard link or screenshot |
| First / last seen | timestamps (UTC) |
| Affected asset | hostname, agent ID, IP |
| Source | attacker IP, reputation (AbuseIPDB score, if public) |
| What happened | 2-3 plain sentences |
| Evidence | alert JSON excerpt, log lines, screenshots |
| MITRE technique | ID and name |
| Severity and why | low / medium / high with a reason |
| Action taken | automatic (Active Response) and manual steps |
| Containment verified | how you confirmed the block or fix |
| False positive? | yes / no and why |
| Lessons / tuning | what rule or config you would change |

## 4. Worked outline: SSH brute force (Task 4)
Only facts from this lab are filled in. Add your own timestamps and screenshots.
- **Detected by:** rule 5712, level 10, *sshd: brute force trying to get access to the system. Non existent user.*
- **Source:** Kali VM running Hydra with 8 passwords against a fake user.
- **Response:** Active Response `firewall-drop` blocked the source (rule 651) and released it automatically after 180 s (rule 652).
- **Result:** Hydra reported *0 valid passwords found*, so the attack failed.
- **Improvement:** add an allow-list for admin IPs and a longer production timeout.

---
[🏠 Back to README](../README.md) · [Advanced tasks](advanced-tasks.md)
