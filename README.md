# flabs-remote-mcp-starter

Minimal, production-ready **Python FastAPI + Vercel Streamable HTTP Remote MCP Server** template (`MIT`).

- Free 11-Tool Live Example: https://eu-compliance-suite-api-w9d7.vercel.app/mcp
- One-Click Client Config Generator: https://eu-compliance-suite-api-w9d7.vercel.app/mcp-config
- Security & Token-Bloat Auditor: https://eu-compliance-suite-api-w9d7.vercel.app/mcp-audit
- CI Gate Action: https://github.com/fungfungfung/flabs-mcp-security-action
- Bulk Apify Actor: https://apify.com/deft_pumice/mcp-server-security-auditor

## Deploy to Vercel in 5 Minutes

1. Click **Use this template** (or fork) on GitHub.
2. Import into Vercel (free Hobby tier works — uses `@vercel/python`).
3. Your live Streamable HTTP MCP endpoint is `https://<your-app>.vercel.app/mcp`.
4. Add to Claude Code / Cursor / Claude Desktop:
   ```bash
   claude mcp add --transport http my-mcp https://<your-app>.vercel.app/mcp
   ```

## Included Features
- JSON-RPC 2.0 `initialize`, `notifications/initialized`, `tools/list`, `tools/call`
- 2 safe read-only example tools (`word_stats`, `json_minify`) with `readOnlyHint: true`
- Sliding-window per-IP rate limiter (`60 calls/hr/IP`)
- `/.well-known/mcp.json` & `/server.json` discovery routes
- `examples/mcp-security-audit.yml` (copy to `.github/workflows/` to run `flabs-mcp-security-action@v1.0.0`)

## License
MIT (c) 2026 F Labs.
