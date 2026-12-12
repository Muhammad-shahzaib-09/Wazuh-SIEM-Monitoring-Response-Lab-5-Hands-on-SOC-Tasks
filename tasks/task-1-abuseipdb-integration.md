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

A clean, commented reference implementation is in [`configs/custom-abuseipdb`](../configs/custom-abuseipdb) (written for this guide - adapt as needed).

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
The enrichment event needs a rule so it appears as an alert. Add to `/var/ossec/etc/rules/local_rules.xml` (reference rule in [`configs/local_rules.xml`](../configs/local_rules.xml)) - in this lab it is **rule 100200**.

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

![Figure 1.1 - Test trigger and alert enrichment (terminal)](../images/task1_01_test-trigger-and-enrichment.png)

*Figure 1.1 - Test trigger and alert enrichment (terminal)*

> ① The fake failed-login (`logger`) command - the public IP is hidden in this published version.
>
> ② The **two alerts** in `alerts.json`: rule **5710** (non-existent user) followed by the **AbuseIPDB enrichment** block with `abuse_confidence_score` 4, `country_code` PK, `usage_type` Fixed Line ISP.
>
> ③ `integratord` log line confirming **`Enabling integration for: 'custom-abuseipdb'`**.

![Figure 1.2 - Wazuh dashboard - enriched alert](../images/task1_02_dashboard-rule-100200.png)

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

> **Lab safety note:** everything here was done in an isolated lab on machines I own. Never run brute-force tools (Hydra) against systems you do not have written permission to test.

---
[🏠 Back to README](../README.md) · [Next: Task 2](task-2-sysmon-monitoring.md) ➡️
