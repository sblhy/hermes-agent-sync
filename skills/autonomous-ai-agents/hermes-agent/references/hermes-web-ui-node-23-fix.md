# hermes-web-ui Node.js 23 / node-pty Segfault — Root Cause

**Date:** 2026-05-10  
**Symptom:** `hermes-web-ui start` reports "✗ Failed to start hermes-web-ui" with empty log. Direct server run shows segfault (exit 139).

## Full Error Chain

```
# Original error (Node 18)
Error [ERR_UNKNOWN_BUILTIN_MODULE]: No such built-in module: node:sqlite
    at Module._load (node:internal/modules/cjs/loader:968:13)
    at /usr/local/lib/node_modules/hermes-web-ui/dist/server/index.js:115:5593
node:internal/modules/cjs/loader:968
      throw new ERR_UNKNOWN_BUILTIN_MODULE(request: 'node:sqlite'
Node.js v18.19.1

# After upgrading to Node 23 (no more sqlite error, but segfault)
timeout 3 node dist/server/index.js
# => Segmentation fault (core dump)
# exit code: 139
```

## Root Cause

`hermes-web-ui` ships a prebuilt `node-pty` native addon (`build/Release/pty.node`) that was compiled against Node 18 (`libnode.so.109`). When Node 23 is installed, the existing `pty.node` still dynamically links to the old Node 18 `libnode.so.109`. This ABI mismatch causes the segfault.

**Key diagnostic commands:**
```bash
# Shows the problem — pty.node still linked to old libnode
ldd /usr/local/lib/node_modules/hermes-web-ui/node_modules/node-pty/build/Release/pty.node | grep libnode
# => libnode.so.109 => /lib/x86_64-linux-gnu/libnode.so.109

# After fix — no libnode dependency
ldd .../pty.node | grep libnode
# => (empty — rebuilt against Node 23)
```

## Fix Applied

```bash
cd /usr/local/lib/node_modules/hermes-web-ui
npm rebuild
```

This recompiles all native modules (primarily `node-pty`) against the currently-running Node 23 headers at `/usr/local/include/node`.

## Alternative Fix (if npm rebuild blocked)

```bash
cd /usr/local/lib/node_modules/hermes-web-ui/node_modules/node-pty
rm -rf build
node-gyp rebuild --nodedir=/usr/local
```

## Verification

```bash
hermes-web-ui start --port 3000 --host 0.0.0.0
# Expected output:
#   ⏳ Starting hermes-web-ui (PID: ..., port: 3000)...
#   ✓ hermes-web-ui started
#     http://localhost:3000/#/?token=<TOKEN>
```

## hermes-web-ui Engine Requirements

| Version | Engine |
|---------|--------|
| 0.5.16 | `node >= 23.0.0` |

Note: the CLI wrapper (`hermes-web-ui start`) silently detaches and polls a health endpoint. If the child server process crashes, the wrapper reports "Failed to start" with no stderr captured. Always check the log file (`~/.hermes-web-ui/server.log`) and/or run the server entry point directly to see the real error:

```bash
node /usr/local/lib/node_modules/hermes-web-ui/dist/server/index.js
```
