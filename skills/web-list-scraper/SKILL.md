---
name: web-list-scraper
description: "Scrape structured top-N rankings from paginated list pages (movie rankings, product lists, leaderboards). Find all pages first, then scrape parallel, then aggregate and rank."
version: 1.0.0
category: research
tags: [web-scraping, pagination, ranking, data-extraction, python]
pitfalls:
  - "CRITICAL: Always check for pagination BEFORE scraping. Most list pages have multiple pages. Missing pagination = wrong answer (e.g., scraped only 1/487 pages when there are 487 total)."
  - "GB2312/GBK encoding is common on Chinese sites. Use fallback decoding loop: for enc in ['gb2312','gbk','gb18030']."
  - "Score fields often use full-width characters (U+3000 ideographic space) or full-width colon (：). Regex must account for this."
  - "Titles in Chinese sites embed metadata (year, country, quality) in the title string. Extract via regex group on 《》."
  - "Parallel fetch all pages with ThreadPoolExecutor(max_workers=20) for speed. 487 pages @ 20 workers ≈ 25s."
  - "Deduplicate by extracted name after aggregation — same item can appear across multiple pages if categories overlap."
  - "Pages may have 0.0 'no score yet' placeholders. Filter score > 0 unless user asks for unrated items."
  - "Douban scores range 0.0–10.0. Anything outside this range indicates regex extraction error."
  - "FTP/jianpian:// links from dygod use domain a.gbl.114s.com which does NOT resolve in WSL. Always use magnet links when available. If a movie has only FTP (no magnet), tell the user to copy the FTP URL manually."
  - "For batch download with Xunlei/迅雷 on Windows: write a .bat file that calls `ThunderPath://AddTask?Url=<magnet>` for each magnet. FTP links go in a separate .txt file with instructions to copy to browser."
steps:
  - "1. Fetch page 1 and inspect for: (a) total page count or max page index, (b) pagination link pattern (e.g., index_N.html), (c) content block structure (co_content8, tbspan tables), (d) score/title field selectors."
  - "2. Determine page range: find max index_N, parse '第X/Y页' info, or look for '共N条' total count."
  - "3. Write parallel fetcher using ThreadPoolExecutor(max_workers=20). Fetch all pages simultaneously."
  - "4. Parse each page: extract title, year, score using regex. Year often embedded in title string (e.g., '2025年电影《name》'). Score from '豆瓣评分　X.X' using full-width space."
  - "5. Filter by target year and score > 0. Deduplicate by extracted movie name."
  - "6. Sort descending by score. Return top-N with rank, name, score."
  - "7. Present as clean ranking table. Report total found, page count, and filter criteria."
  - "8. (If user asks to download) Extract magnet links from each target movie's detail page, write to .txt for drag-into-Xunlei. FTP/jianpian:// links do NOT work in WSL — use magnets only."
---

# Web List Scraper

Scrape paginated list pages to build ranked top-N lists (movies, products, anything with scores).

## Core Pattern

```python
import re, urllib.request, concurrent.futures

def fetch_page(page_num):
    url = f"BASE/index_{page_num}.html" if page_num > 1 else "BASE/index.html"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 ...'})
    html = urllib.request.urlopen(req, timeout=20).read()
    
    # GB2312/GBK fallback
    for enc in ['gb2312', 'gbk', 'gb18030']:
        try: html = html.decode(enc); break
        except: continue
    
    # Extract items - structure varies by site
    content_match = re.search(r'co_content8">(.*?)</div>\s*</div>', html, re.DOTALL)
    rows = re.findall(r'<table[^>]*class="tbspan"[^>]*>(.*?)</table>', content_match.group(1), re.DOTALL)
    
    items = []
    for row in rows:
        title_m = re.search(r'<a[^>]+title="([^"]+)"', row)
        score_m = re.search(r'豆瓣评分[\u3000\s]*(\d+\.?\d*)', row)
        if title_m:
            title = title_m.group(1)
            year_m = re.search(r'(\d{4})年', title)   # year embedded IN title string
            year = year_m.group(1) if year_m else "?"
            score = float(score_m.group(1)) if score_m else 0.0
            name_m = re.search(r'《([^》]+)》', title)  # extract clean name
            name = name_m.group(1) if name_m else title
            items.append((name, year, score))
    return items

# Parallel fetch all pages
all_items = []
with concurrent.futures.ThreadPoolExecutor(max_workers=20) as ex:
    futures = {ex.submit(fetch_page, p): p for p in range(1, max_page + 1)}
    for f in concurrent.futures.as_completed(futures):
        all_items.extend(f.result())

# Filter + rank
target_year_items = [(n, y, s) for n, y, s in all_items if y == TARGET_YEAR and s > 0]
target_year_items.sort(key=lambda x: x[2], reverse=True)
```

## Pagination Detection

Always check page 1 for:
- `共N条 第X/Y页` — exact counts
- `index_N.html` links — find max N
- Bottom navigation areas with page numbers

Many Chinese sites (dygod, etc.) list `index_2.html`, `index_3.html` ... up to hundreds of pages.

## Score Extraction Patterns

| Site Type | Pattern |
|-----------|---------|
| Chinese (full-width) | `豆瓣评分[\u3000\s]*(\d+\.?\d*)` |
| English | `Rating[\s:]*(\d+\.?\d*)` |
| 5-star style | `(\d+)/\d+` stars |

## Title Extraction

Chinese titles embed metadata. Extract clean name:
```python
name_match = re.search(r'《([^》]+)》', title)
name = name_match.group(1) if name_match else title
```

## Batch Download for 迅雷 (Windows)

### Method 1: Plain text drag-into-Xunlei
One magnet per line, user drags the entire file into Xunlei window:
```
magnet:?xt=urn:btih:HASH1&dn=filename1.mp4
magnet:?xt=urn:btih:HASH2&dn=filename2.mp4
```

### Method 2: Batch .bat file with ThunderPath protocol
For automatic adding via double-click:
```batch
@echo off
chcp 65001 >nul
echo Adding movies to Xunlei...
echo.
for %%i in (...) do start "" "ThunderPath://AddTask?Url=%%i"
pause
```

### Method 3: FTP-only movies
If a movie has no magnet (FTP only), write the FTP URL to a separate .txt file:
```
ftp://a.gbl.114s.com:20320/.../movie_name.mp4
```
Tell user to copy-paste into browser or Xunlei "新建任务" manually.

## Windows Path Translation

WSL path `/mnt/d/Movies/...` → tell user as `D:\\Movies\\...`

## Magnet + FTP Extraction

```python
# Magnet links (preferred)
magnets = re.findall(r'(magnet:\?xt=urn:btih:[a-fA-F0-9]{32,40}&dn=[^"\'<\s]+)', html)

# FTP / jianpian links (proprietary, site-specific domain)
ftps = re.findall(r'(ftp://[^"\'<>\s]+)', html)

#jianpian:// format (extracted separately if needed)
jianpian = re.findall(r'jianpian://pathtype=url&path=(ftp://[^"\'<>\s]+)', html)
```

## Batch Download Files for 迅雷

### Step 1: Separate magnets from FTP
```python
magnet_lines = [(name, score, link) for name, score, link in items if link.startswith('magnet')]
ftp_lines = [(name, score, link) for name, score, link in items if link.startswith('ftp')]
```

### Step 2: Write magnet .txt (drag into Xunlei)
```python
with open('movie_magnets.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join([link for _, _, link in magnet_lines]))
```

### Step 3: Write .bat for auto-adding
```python
bat = '@echo off\nchcp 65001 >nul\n'
for i, (name, score, link) in enumerate(magnet_lines, 1):
    bat += f'echo [{i}] {name} ({score})\n'
    bat += f'start "" "ThunderPath://AddTask?Url={link}"\n'
    bat += 'ping 127.0.0.1 -n 2 >nul\n\n'
# Append FTP section at end
if ftp_lines:
    bat += 'echo.\necho FTP only (copy to browser):\n'
    for name, score, link in ftp_lines:
        bat += f'echo {name}: {link}\n'
bat += 'pause\n'
```

## Known FTP-Only Movies (May 2026)

- `世界的主人` (2025, 8.9) — only has FTP, no magnet

## dygod Movie Download: Magnet vs FTP

dygod uses a split download system:

| Link Type | Format | Works in WSL? | Works in Xunlei? |
|-----------|--------|---------------|------------------|
| Magnet | `magnet:?xt=urn:btih:...` | ✗ (needs BT client) | ✓ |
| FTP | `ftp://a.gbl.114s.com:20320/...` | ✗ (domain doesn't resolve) | ✓ (copy URL) |
| jianpian | `jianpian://pathtype=url&path=ftp://...` | ✗ | ✗ (proprietary) |

**Best approach for Windows + Xunlei user**: Extract magnets → write to `.txt` → user drags into Xunlei. For FTP-only movies, write the FTP URL to a separate file and instruct user to copy manually.

## Reference Files

- `references/dygod-patterns.md` — dygod.vip specific patterns, encoding, page structure
