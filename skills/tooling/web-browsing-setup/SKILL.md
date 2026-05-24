---
name: web-browsing-setup
description: Install and configure a browser engine for web browsing tools on Windows. Covers winget-based Chrome/Chromium installation when direct downloads fail.
triggers:
  - "browser engine not installed"
  - "install.sh not found"
  - "chromium not found"
  - "web browsing not working"
---

# Web Browsing Setup (Windows)

## The Problem

Browser tools (browser toolset) require a Chromium-based browser engine installed on the system. Without it, you get:
```
Browser engine (Chromium, for web browsing tools) is not installed and install.sh was not found.
```

## Solution: Install Chrome via Winget

Winget is the preferred installer on Windows. Chromium direct downloads from GitHub often fail due to network issues.

```powershell
winget install --id Google.Chrome --silent --accept-package-agreements --accept-source-agreements --source winget
```

**Chrome path after install:** `C:/Program Files/Google/Chrome/Application/chrome.exe`

## Why Not Chromium?

- `Hibbiki.Chromium` and `eloston.ungoogled-chromium` download from GitHub → network failures
- `115Chromium` from MSStore installs a lightweight downloader stub, not a full browser
- Google Chrome installs cleanly from winget and provides the same Chromium engine

## Verification

After install, the browser toolset should auto-detect Chrome. If not, the tool may need the executable path explicitly configured.

## Troubleshooting

| Error | Fix |
|-------|-----|
| GitHub download fails (0x80072efd) | Use `Google.Chrome` from winget instead |
| MSStore package not found | Try winget source: `--source winget` |
| Chrome not detected | Confirm path `C:/Program Files/Google/Chrome/Application/chrome.exe` exists |

## Notes

- Chrome and Chromium share the same engine — Chrome IS a valid browser engine for these tools
- winget v1.28+ is pre-installed on Windows 10/11
- No need to set CHROME_PATH manually if standard install path is used
