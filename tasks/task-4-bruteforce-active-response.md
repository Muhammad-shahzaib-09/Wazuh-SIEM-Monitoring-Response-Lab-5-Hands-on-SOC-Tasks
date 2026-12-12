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

![Figure 4.1 - Active-response block in ossec.conf](../images/task4_01_active-response-config.png)

*Figure 4.1 - Active-response block in ossec.conf*

> ① The `<active-response>` block for rules `5712,5763` with a 180-second timeout. *(The AbuseIPDB API key above it from Task 1 is hidden.)*

![Figure 4.2 - Hydra against SSH](../images/task4_02_hydra-ssh.png)

*Figure 4.2 - Hydra against SSH*

> ① The Hydra command (8 passwords, 4 parallel tasks).
>
> ② Result: `0 valid password found` - the attack failed, but it was **detected**.

![Figure 4.3 - Alert and active-response log](../images/task4_03_ssh-alert-and-active-response-log.png)

*Figure 4.3 - Alert and active-response log*

> ① Rule **5712** in `alerts.json`.
>
> ② *Host Blocked by firewall-drop Active Response* entry (followed later by the unblock).

![Figure 4.4 - Dashboard - rule 5712](../images/task4_04_dashboard-rule-5712.png)

*Figure 4.4 - Dashboard - rule 5712*

> ① The **level 10** alert *sshd: brute force trying to get access to the system. Non existent user.*
>
> ② Search filter `rule.id: 5712`.

![Figure 4.5 - Dashboard - active response events](../images/task4_05_dashboard-active-response-ssh.png)

*Figure 4.5 - Dashboard - active response events*

> ① Rule **651** *Host Blocked by firewall-drop* and rule **652** *Host Unblocked* - the block and the automatic release.


## 5. Part B - RDP brute-force

### Step 6 - Enable Remote Desktop on the Windows endpoint
**Settings → System → Remote Desktop → On** (port 3389; leaving *Network Level Authentication* enabled is recommended).

![Figure 4.6 - Remote Desktop enabled](../images/task4_06_rdp-enabled.png)

*Figure 4.6 - Remote Desktop enabled*

> ① Remote Desktop switched **On**.
>
> ② Listening on port **3389**.


### Step 7 - Attack from Kali (lab only)
```bash
hydra -l fakeuser -P small.txt rdp://<WINDOWS_AGENT_IP>
```
Hydra warns that RDP dislikes many parallel connections (use `-t 1`-`4`) and that its RDP module is experimental - expected.

![Figure 4.7 - Hydra against RDP](../images/task4_07_hydra-rdp.png)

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

![Figure 4.8 - Dashboard - RDP brute-force detection](../images/task4_08_dashboard-rule-60204.png)

*Figure 4.8 - Dashboard - RDP brute-force detection*

> ① **1,331 events** in the selected time window for the Windows agent (mostly rule 60122 *Logon Failure - Unknown user or bad password*).
>
> ② Rule **60204** - *Multiple Windows Logon Failures* (level 10): the brute-force detection.

![Figure 4.9 - Dashboard - RDP active response](../images/task4_09_dashboard-route-null-block.png)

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

> **Lab safety note:** everything here was done in an isolated lab on machines I own. Never run brute-force tools (Hydra) against systems you do not have written permission to test.

---
⬅️ [Previous: Task 4](task-3-powershell-monitoring.md) · [🏠 Back to README](../README.md) · [Next: Task 5](task-5-usb-detection.md) ➡️
