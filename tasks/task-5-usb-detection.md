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

![Figure 5.1 - Enable PnP auditing](../images/task5_01_enable-pnp-auditing.png)

*Figure 5.1 - Enable PnP auditing*

> ① The `auditpol` command.
>
> ② Success message.

![Figure 5.2 - Event Viewer - Event ID 6416](../images/task5_02_event-viewer-6416.png)

*Figure 5.2 - Event Viewer - Event ID 6416*

> ① Rows with **Event ID 6416** - *Plug and Play Events*.
>
> ② Detail pane: the **Device Name** of the USB drive (hidden in this version).

![Figure 5.3 - Wazuh dashboard - rule 60227](../images/task5_03_dashboard-rule-60227.png)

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

![Figure 5.4 - Agents list](../images/task5_04_linux-agent-registered.png)

*Figure 5.4 - Agents list*

> ① Agent **kali (004)** registered. Right after registration it shows *never connected* until the agent service starts and connects - the alerts in Figure 5.6 prove it did.
>
> ② The Windows agent for comparison: **active**.


### Step 5 - Plug / unplug a USB device and confirm at kernel level
```bash
sudo journalctl -k | grep -i usb
```
![Figure 5.5 - Kernel log](../images/task5_05_linux-kernel-log.png)

*Figure 5.5 - Kernel log*

> ① The kernel logs the USB event (`usb 1-2: USB disconnect`).


### Step 6 - Check Wazuh
Select the `kali` agent and search `usb`.

![Figure 5.6 - Dashboard - Linux USB alerts](../images/task5_06_dashboard-usb-rules-81101-81102.png)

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

> **Lab safety note:** everything here was done in an isolated lab on machines I own. Never run brute-force tools (Hydra) against systems you do not have written permission to test.

---
⬅️ [Previous: Task 5](task-4-bruteforce-active-response.md) · [🏠 Back to README](../README.md)
