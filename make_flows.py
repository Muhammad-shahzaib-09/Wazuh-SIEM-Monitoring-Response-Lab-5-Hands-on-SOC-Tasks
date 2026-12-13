#!/usr/bin/env python3
"""Generates images/flow-task1..5.svg (process diagrams used by the task guides)."""
F = {
1: ("Task 1 · AbuseIPDB enrichment", "#38bdf8", [(None, [("Failed SSH login", "sshd log line"), ("Rule 5710", "non-existent user"), ("integratord", "runs the script"), ("AbuseIPDB API", "/api/v2/check"), ("New alert", "rule 100200 + score")])]),
2: ("Task 2 · Sysmon monitoring", "#34d399", [(None, [("Process starts", "e.g. notepad.exe"), ("Sysmon logs it", "Event ID 1"), ("Event channel", "Sysmon/Operational"), ("Wazuh agent", "eventchannel"), ("Rules 92xxx", "dashboard alerts")])]),
3: ("Task 3 · PowerShell monitoring", "#a78bfa", [(None, [("PowerShell runs", "code executes"), ("GPO enabled", "Script Block Logging"), ("Event ID 4104", "Scriptblock text"), ("Wazuh agent", "eventchannel"), ("Rule 91816", "dashboard alert")])]),
4: ("Task 4 · Brute-force + Active Response", "#f87171", [("SSH path (Linux)", [("Hydra attack", "many failed logins"), ("Rule 5712", "level 10 alert"), ("firewall-drop", "blocks IP for 180 s"), ("Rules 651 / 652", "block, then unblock")]), ("RDP path (Windows)", [("Hydra attack", "many failed logins"), ("Rule 60204", "multiple logon failures"), ("win_route-null", "null route for 180 s"), ("Rule 655", "host blocked")])]),
5: ("Task 5 · USB detection", "#f59e0b", [("Windows", [("USB plugged in", "new device"), ("Event 6416", "PnP auditing on"), ("Rule 60227", "level 8 alert")]), ("Linux (Kali)", [("USB plugged in", "new device"), ("Kernel log", "journald"), ("Rules 81101 / 81102", "attached / removed")])]),
}
for n, (title, col, rows) in F.items():
    W, RH = 900, 124
    H = 58 + len(rows) * RH
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" font-family="Segoe UI, Roboto, Arial, sans-serif" role="img" aria-label="%s">' % (W, H, title),
         '<defs><marker id="a" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="%s"/></marker></defs>' % col,
         '<rect width="%d" height="%d" rx="16" fill="#0b1220" stroke="#223252"/>' % (W, H),
         '<text x="28" y="36" fill="#e6edf7" font-size="18" font-weight="700">%s</text><rect x="28" y="44" width="120" height="3" rx="2" fill="%s"/>' % (title, col)]
    for r, (lab, steps) in enumerate(rows):
        top = 62 + r * RH
        if lab: o.append('<text x="30" y="%d" fill="#93a4c0" font-size="12">%s</text>' % (top + 12, lab))
        k = len(steps); gap = 44; bw = (W - 60 - (k - 1) * gap) / k; by = top + 22
        for i, (a, b) in enumerate(steps):
            x = 30 + i * (bw + gap)
            o.append('<rect x="%.1f" y="%d" width="%.1f" height="72" rx="12" fill="#111a2e" stroke="%s" stroke-width="2"/>' % (x, by, bw, col))
            o.append('<circle cx="%.1f" cy="%d" r="11" fill="%s"/><text x="%.1f" y="%d" fill="#04121f" font-size="12" font-weight="700" text-anchor="middle">%d</text>' % (x + 4, by + 2, col, x + 4, by + 6, i + 1))
            o.append('<text x="%.1f" y="%d" fill="#e6edf7" font-size="14" font-weight="700" text-anchor="middle">%s</text>' % (x + bw / 2, by + 33, a))
            o.append('<text x="%.1f" y="%d" fill="#93a4c0" font-size="11" text-anchor="middle">%s</text>' % (x + bw / 2, by + 53, b))
            if i < k - 1:
                o.append('<path d="M%.1f %d H%.1f" stroke="%s" stroke-width="2.5" fill="none" marker-end="url(#a)"/>' % (x + bw + 4, by + 36, x + bw + gap - 4, col))
    o.append('</svg>')
    open('images/flow-task%d.svg' % n, 'w', encoding='utf-8').write('\n'.join(o))
    print('flow', n)
