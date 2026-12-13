# Publishing Checklist (do these on GitHub)

These steps need your GitHub account, so they cannot be done from the files.

## 1. Fix the repository name (optional but recommended)
`wazuh-sime` has a spelling slip. **Settings → General → Repository name → `wazuh-siem`.** GitHub redirects the old repo link, but the Pages address changes to `https://muhammad-shahzaib-09.github.io/wazuh-siem/`. Then update the links in `README.md`, `LINKEDIN_POST.md` and `index.html` (search for `wazuh-sime`), run `python3 build_docs.py`, and commit.

## 2. Repository "About" box
Click the gear next to **About** and set:
- **Description:** Hands-on Wazuh SIEM lab: AbuseIPDB enrichment, Sysmon, PowerShell logging, SSH/RDP brute-force Active Response and USB detection.
- **Website:** your GitHub Pages link
- **Topics:** `wazuh` `siem` `soc` `blue-team` `sysmon` `incident-response` `threat-intelligence` `cybersecurity` `detection-engineering`

## 3. Social preview image
**Settings → General → Social preview → Upload** `images/social-preview.png` (1200x630). It gives a proper card when the link is shared on LinkedIn.

## 4. Enable Pages
**Settings → Pages → Deploy from a branch → main / (root).**

## 5. Before every public push
- [ ] Look at every screenshot for public IPs, usernames and API keys.
- [ ] If a key was ever visible anywhere, **revoke it and create a new one**.
- [ ] Scan the history: `git log --all -p | grep -iE "api[_-]?key|token|secret"`
- [ ] A secret already pushed stays in history even after you delete the file, so rotate it.

## 6. Rebuild after editing any `.md`
```bash
pip install markdown
python3 build_docs.py
```
