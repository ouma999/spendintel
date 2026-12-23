# Security

## Controls in place

- **API key for data loading.** When `SPENDINTEL_API_KEY` is set, `POST /ingest` requires the header `X-API-Key`. The key is compared in constant time. Read endpoints stay open so the dashboard works.
- **Upload limits.** Only `.csv` and `.xlsx` files are accepted, files over `SPENDINTEL_MAX_UPLOAD_MB` (default 20) are refused, and empty or unreadable files return a clear error.
- **Safe SQL.** Values are passed to DuckDB as parameters or registered data frames, never pasted into SQL strings.
- **Safe dashboard output.** All values shown in the dashboard are HTML escaped.
- **Dependency audit.** `pip-audit` runs in GitHub Actions on every push.

## Audit log

| Date | Check | Result |
|---|---|---|
| 2026-11-27 | `pip-audit -r requirements.txt` | No known vulnerabilities found |

Run the audit locally with:

```bash
pip install pip-audit
pip-audit -r requirements.txt
```
