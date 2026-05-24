# dygod.vip Page Structure Reference

Tested May 2026. Subject to site changes.

## URL Patterns

- Page 1: `https://www.dygod.vip/html/gndy/dyzz/index.html`
- Page N: `https://www.dygod.vip/html/gndy/dyzz/index_N.html`
- Total pages: 487 (as of May 2026)

## Encoding

Always GB2312/GBK/GB18030 fallback loop.

## Page Structure

```
co_content8 section → contains 25 <table class="tbspan"> rows
Each row = one movie entry
```

## Key Regex Patterns

```python
# Title (full string with metadata)
title_match = re.search(r'<a[^>]+title="([^"]+)"', row)
# Returns: "2025年日本电影《去海边的路》HD中字"

# Extract movie name only
name_match = re.search(r'《([^》]+)》', title)
# Returns: "去海边的路"

# Extract year from title
year_match = re.search(r'(\d{4})年', title)
# Returns: "2025"

# Score (full-width space U+3000 between 评分 and number)
score_match = re.search(r'豆瓣评分[\u3000\s]*(\d+\.?\d*)', row)
# Returns: "7.5" (as string)
```

## Content Block Extraction

```python
content_match = re.search(r'co_content8">(.*?)</div>\s*</div>', html, re.DOTALL)
content = content_match.group(1)
rows = re.findall(r'<table[^>]*class="tbspan"[^>]*>(.*?)</table>', content, re.DOTALL)
```

## Field Locations Within Row

```
<tr class="title row">: <a title="..."> contains full title
<tr class="date row">: date info (not needed)
<tr class="info row">: ◎年　　代　YYYY | ◎豆瓣评分　X.X | etc.
```

## Notes

- 2026 movies on page 1: mostly unreviewed (score 0.0)
- 2025 movies spread across first ~10 pages with valid scores
- "本站推荐电影" section has curated picks but they are not sorted by score
- Movie name deduplication needed — same movie can appear across category pages

---

## Downloading from dygod (May 2026)

dygod uses a proprietary download system with two link types:

### 1. Magnet Links (preferred for Windows users with Xunlei/迅雷)

```python
magnets = re.findall(r'(magnet:\?xt=urn:btih:[a-fA-F0-9]{32,40}&dn=[^"\'<\s]+)', html)
```

Sample working magnets:
```
magnet:?xt=urn:btih:5e04e0bf4e249a10b0a4dc16961efd6595de89d5&dn=[电影天堂www.dytt8899.com]黑箱日记-2024_BD日语中字.mp4
magnet:?xt=urn:btih:cc37ef315917c096d2c85e1b5fabf6930875a802&dn=[电影天堂www.dytt8899.com]好东西-2024_BD国语中字.mp4
```

### 2. FTP / jianpian Links (proprietary — won't work in WSL)

```html
<a href="jianpian://pathtype=url&path=ftp://a.gbl.114s.com:20320/...">BD日语中字</a>
```
- Domain `a.gbl.114s.com` **does not resolve in WSL** — wget fails with "unable to resolve host address"
- These only work with the site's own browser plugin or in Windows with Xunlei
- If user has 迅雷 on Windows, provide magnet links instead

### 3. Batch Download for 迅雷

Plain `.txt` with one magnet per line — user drags into Xunlei:
```
magnet:?xt=urn:btih:HASH1&dn=filename1.mp4
magnet:?xt=urn:btih:HASH2&dn=filename2.mp4
```

### 4. Windows Path Translation

WSL path `/mnt/d/Movies/...` → tell user as `D:\Movies\...`
