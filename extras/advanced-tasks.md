# Advanced Tasks 6-9 - Practice Extensions

> **Status: practice extensions.** The steps below follow Wazuh's documented behaviour but have **not** been run in this lab yet. Do each one in your own lab, check the result with your own screenshots and only then publish the evidence. Test every custom rule with `wazuh-logtest` first. Replace every placeholder (`YOUR_...`) with your own value and never commit real keys.

| # | Task | Level | Rules you should see |
|---|---|---|---|
| 6 | File Integrity Monitoring (FIM) | ⭐⭐ | 554 file added · 550 changed · 553 deleted |
| 7 | VirusTotal integration on FIM events | ⭐⭐⭐ | 87105 (positive detections) |
| 8 | Custom detection rules + allow-list | ⭐⭐⭐ | 100210 encoded PowerShell, 100201 high AbuseIPDB score |
| 9 | Send high-severity alerts to Slack | ⭐⭐ | any alert of level 10 or higher |

---

## Task 6 - File Integrity Monitoring (FIM)

**Goal:** get an alert whenever a file in a watched folder is created, changed or deleted.
**Why it matters:** FIM catches web-shells, tampered configs and ransomware-style mass changes.

**Linux agent (Kali)** - add inside `<syscheck>` in the agent's `/var/ossec/etc/ossec.conf`:
```xml
<directories check_all="yes" realtime="yes">/home/kali/fim-test</directories>
```
**Windows agent** - add inside `<syscheck>` in `C:\Program Files (x86)\ossec-agent\ossec.conf`:
```xml
<directories check_all="yes" realtime="yes">C:\Users\Public\fim-test</directories>
```
Create the folder, restart the agent, then test:
```bash
mkdir -p /home/kali/fim-test && sudo systemctl restart wazuh-agent
echo "hello" > /home/kali/fim-test/a.txt      # file added
echo "changed" >> /home/kali/fim-test/a.txt   # file modified
rm /home/kali/fim-test/a.txt                  # file deleted
```
**Verify:** dashboard → *File Integrity Monitoring* for the agent, or search `rule.groups: syscheck`.

**Evidence checklist:** ☐ config block ☐ three alerts (added / modified / deleted) ☐ one diff view of a changed file

---

## Task 7 - VirusTotal on FIM events

**Goal:** every new or changed file in the FIM folder is looked up on VirusTotal automatically.
**Prerequisite:** Task 6 and a free VirusTotal API key (free plan is rate limited, so keep the monitored folder small).

On the **manager**, inside `<ossec_config>`:
```xml
<integration>
  <name>virustotal</name>
  <api_key>YOUR_VIRUSTOTAL_API_KEY</api_key>
  <group>syscheck</group>
  <alert_format>json</alert_format>
</integration>
```
```bash
sudo /var/ossec/bin/wazuh-analysisd -t && sudo systemctl restart wazuh-manager
```
**Test safely:** drop the harmless **EICAR** test file (from eicar.org) into the monitored folder. It is an industry-standard antivirus test, not real malware. Some antivirus tools will quarantine it, so test in the lab VM only.

**Verify:** a VirusTotal alert with the number of engines that flagged the file.

**Evidence checklist:** ☐ integration block (key hidden) ☐ VirusTotal alert ☐ note the rate-limit behaviour you saw

---

## Task 8 - Custom detection rules and an allow-list

**Goal:** write your own detection and make sure trusted IPs are never blocked.

### 8A - Encoded PowerShell (Sysmon Event 1)
Attackers often hide commands with `powershell -enc <base64>`. The reference rule is in [`configs/local_rules.xml`](../configs/local_rules.xml) as **rule 100210** (level 12, MITRE T1059.001 / T1027).

Test the rule logic first:
```bash
sudo /var/ossec/bin/wazuh-logtest
```
then run on the Windows endpoint (harmless, it only prints text):
```powershell
powershell -enc VwByAGkAdABlAC0ASABvAHMAdAAgACIAaABpACIA
```
**Verify:** rule 100210 appears for that process-creation event. Tune the regex if it misses or over-matches.

### 8B - High AbuseIPDB score
Rule **100201** (already in `local_rules.xml`) raises the level to 10 when the abuse score is 50 or more. Test by temporarily lowering the score threshold in the regex, or with a known-bad public IP from AbuseIPDB's own documentation.

### 8C - Allow-list for Active Response
In the manager `ossec.conf`:
```xml
<global>
  <white_list>ADMIN_IP_HERE</white_list>
</global>
```
IPs listed here are never blocked by Active Response. Restart the manager, then run Hydra from that IP and confirm **no** block (651) appears.

**Evidence checklist:** ☐ `wazuh-logtest` output ☐ alert 100210 ☐ before/after of the allow-list test

---

## Task 9 - Send high-severity alerts to Slack

**Goal:** get a message in Slack whenever a level 10+ alert fires, the way real SOC teams get paged.

Create a Slack *Incoming Webhook*, then on the manager:
```xml
<integration>
  <name>slack</name>
  <hook_url>YOUR_SLACK_WEBHOOK_URL</hook_url>
  <level>10</level>
  <alert_format>json</alert_format>
</integration>
```
Restart the manager and repeat the Task 4 Hydra test. **Verify:** a Slack message for rule 5712 / 60204. Treat the webhook URL like a password.

**Evidence checklist:** ☐ integration block (URL hidden) ☐ Slack message screenshot

---
[🏠 Back to README](../README.md) · [Incident report template](incident-report-template.md)
