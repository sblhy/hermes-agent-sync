# mmx-cli Batch Image Generation Reference

## The `--out` redirection problem

`mmx image --out /path/to/file.jpg` appears to work (JSON says "saved") but the file is actually written to `image_001.jpg` in the **current working directory**. This affects both images and videos.

**Safe pattern for single files:**
```bash
cd /target/directory
mmx image "prompt" --aspect-ratio 16:9
mv image_001.jpg desired_name.jpg
```

## Batch generation in a Python loop

When generating N images sequentially (e.g., illustrating a poem), use `subprocess.run` with explicit `--out` flag AND `cwd` set to output directory. The `--out` flag value goes into the JSON response but the file lands in `cwd`. After each generation, immediately rename `image_001.jpg` to the target name — otherwise the next generation will overwrite it.

**Working pattern:**
```python
import subprocess, os, time

output_dir = "/path/to/output"
segments = [
    ("01_title", "description of scene 1"),
    ("02_title", "description of scene 2"),
]

for i, (name, prompt) in enumerate(segments):
    out_file = f"{output_dir}/{name}.jpg"
    print(f"Generating {name}")
    result = subprocess.run(
        ["mmx", "image", prompt, "--aspect-ratio", "16:9", "--out", out_file],
        capture_output=True, text=True, cwd=output_dir, timeout=60
    )
    if os.path.exists(out_file):
        sz = os.path.getsize(out_file) / 1024
        print(f"  OK ({sz:.0f} KB)")
    time.sleep(4)  # be nice to the API
```

## Naming strategy for batch output

Use `num_name.jpg` format (e.g., `01_豫章故郡.jpg`) sorted lexicographically — this produces a clean ordered list when opened in file browsers or presented to users.

## Polling video tasks

Video generation requires `--async`, then polling `mmx video task get --task-id <id>` every 20-30 seconds. Status transitions: `Preparing` → `Processing` → `Success`. Download with `mmx video download --file-id <id> --out <filename>.mp4`.

## Copying to Windows paths (WSL)

```bash
cp /path/to/file.mp4 /mnt/c/Users/<Username>/Desktop/filename.mp4
```

Use `/mnt/d/` for D: drive, `/mnt/c/` for C: drive.