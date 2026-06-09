# Suite Cleanup Workflow

When the user provides an interface whitelist and wants to strip everything else.

## Steps

### 1. Move unwanted test files

Archive (don't delete) all .robot files not in the whitelist:

```python
keep_prefixes = {'10301105', '10388101', ...}  # from user's list
archive_dir = os.path.join(base, '_archived_tests')
os.makedirs(archive_dir, exist_ok=True)

for f in os.listdir(base):
    if not f.endswith('.robot'): continue
    prefix = f.split('_')[0]
    if prefix in keep_prefixes or f.startswith('转发'):
        continue  # keep
    shutil.move(os.path.join(base, f), os.path.join(archive_dir, f))
```

### 2. Trim field_definitions.robot

Remove `Get Interface {func_id}` blocks for deleted interfaces:

```python
keep_ids = {'10301105', ...}  # same whitelist
blocks = re.split(r'(?=Get Interface \d+\s*\n)', content)
kept = [blocks[0]]  # header
for block in blocks[1:]:
    m = re.match(r'Get Interface (\d+)', block)
    if m and m.group(1) in keep_ids:
        kept.append(block)
new_fd = ''.join(kept)
```

Typical savings: 96→26 blocks, ~600KB→180KB.

### 3. Trim business_keywords.robot

Remove `接口_XXXX_名称` keywords for deleted interfaces. Use **line-based parsing**, NOT regex splitting — splitting on `\n(?=\S)` can mangle `*** Keywords ***` headers:

```python
lines = content.split('\n')
new_lines = []
skip = False
for line in lines:
    stripped = line.strip()
    # Non-indented line starting with 接口_ = keyword definition to skip
    if stripped.startswith('接口_') and not line[0] in ('\t', ' '):
        skip = True
        continue
    # Next non-indented, non-empty line = end of skipped keyword
    if skip and stripped and line[0] not in ('\t', ' '):
        skip = False
    if not skip:
        new_lines.append(line)
```

### 4. Trim common.robot OUT_PARAMS_JSON

Keep only forwarding target interface entries (the 12xxxxx interfaces that 转发_*.robot files reference via `Verify Out Params Structure`):

```python
keep_out = {'12000001', '12000030', ...}  # forwarding targets
data = json.loads(json_str)
new_data = {k: v for k, v in data.items() if k in keep_out}
new_json = json.dumps(new_data, ensure_ascii=False, separators=(', ', ': '))
```

### 5. Verify

- All kept files reference only kept Get Interface blocks
- No `接口_` keywords remain that reference deleted interfaces
- `old_to_new_mapping.robot` blocks all correspond to remaining forwarding files
