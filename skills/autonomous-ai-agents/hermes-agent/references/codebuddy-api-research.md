# Tencent CodeBuddy API Research

**Date:** 2026-05-09  
**Finding:** CodeBuddy Open Platform is NOT a standard OpenAI-compatible LLM API.

## API Structure

| Component | URL |
|-----------|-----|
| Token (OAuth2) | `https://copilot.tencent.com/oauth2/token` |
| Agent API | `https://copilot.tencent.com/v2/backgroundagent/agentmgmt/agents` |
| Auth endpoint | `https://tencent.sso.copilot.tencent.com/authorize` |

## Authentication

OAuth 2.0 — two flows:
- **Client Credentials** — app-level access
- **Authorization Code** — user-level + OIDC

Requires `client_id` + `client_secret` from [copilot.tencent.com/profile/apps](https://copilot.tencent.com/profile/apps).

## What it actually does

Creates/manages **Background Agents** (sandboxed coding environments), not direct LLM chat completions.

Endpoints are for:
- Creating/deleting agent sandboxes
- Managing repo access
- Agent lifecycle control

## Why it doesn't fit Hermes's OpenAI-compatible provider pattern

Hermes expects: `POST /v1/chat/completions` with Bearer token auth.

CodeBuddy provides: OAuth 2.0 token exchange + `POST /backgroundagent/agentmgmt/agents` JSON API with sandbox lifecycle.

## Verdict

**Not configurable as a Hermes model provider** unless Tencent releases a separate OpenAI-compatible chat API endpoint. If you need CodeBuddy integration, the correct approach is:
1. Use their OAuth flow to obtain access tokens
2. Call the Background Agent API to spawn sandboxed coding agents
3. Not a drop-in replacement for `hermes chat -m <model>`

## Docs

- Handbook: `https://www.codebuddy.cn/apiDocs/CodeBuddy-Open-Platform-Handbook.md`
- API doc: linked from handbook via `@file:API 文档.md`
