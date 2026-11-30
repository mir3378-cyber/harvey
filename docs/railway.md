# Running Harvey on Railway

Harvey's heartbeat loop runs as an always-on Railway service. The dashboard stays loopback-only by design
(see the README) and is not exposed; you manage Harvey from a shell in the container with `railway ssh`.

Files: `railway.json` (build settings), `Dockerfile.railway` (keep in step with `Dockerfile`),
`scripts/railway-start.sh`, `scripts/harvey-as-user.sh`.

## 1. Create the service

1. Railway → your project → **+ New** → **GitHub Repo** → this repository. In the service's **Settings** →
   **Source**, choose the branch to deploy. `railway.json` selects `Dockerfile.railway`.
2. **Settings** → **Volumes** → add a volume mounted at `/app/data` (the database, tokens and caches).
3. Keep **one replica**: two loops would send twice.

## 2. Variables

Set these in the service's **Variables** tab. Never commit them: a public fork is public.

| Variable | What |
|---|---|
| `CLAUDE_CODE_OAUTH_TOKEN` | Run `claude setup-token` on your own computer and paste the token here. (Or `ANTHROPIC_API_KEY` to pay per token instead.) |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `IMAP_HOST`, `IMAP_PORT` | For `channels.email.provider: smtp`. Google Workspace: `smtp.gmail.com` 587, `imap.gmail.com` 993, the full address, and an app password. |
| `REOON_API_KEY` / `ZEROBOUNCE_API_KEY` / `HUNTER_API_KEY` | At least one verifier, or no email is ever sent. |
| `SERPER_API_KEY`, `DATAFORSEO_*`, ... | Discovery providers you use. |
| `HARVEY_LOCAL_YAML_B64` | Your `harvey.local.yaml`, base64-encoded (`base64 -w0 harvey.local.yaml`; on macOS `base64 -i harvey.local.yaml`). |
| `HARVEY_PRODUCT_KNOWLEDGE_B64` | `skills/product_knowledge.md`, base64. Optional: `HARVEY_COMPETITIVE_INTEL_B64`, `HARVEY_EMAIL_RULES_B64`. |
| `GMAIL_TOKEN_JSON_B64` | Only for `provider: gmail`: run `harvey gmail auth` on your own computer, then base64 `data/gmail_token.json`. Written on first start only; Harvey refreshes it on the volume. |

The start script writes the `_B64` files on every start, so the variables are the source of truth: change
them in Railway and redeploy, rather than editing files in the container.

## 3. Day to day

Install the Railway CLI, `railway link` to the project, then `railway ssh` into the service. `harvey`
there always runs as the `harvey` user:

```bash
harvey status            # pipeline summary
harvey outbox            # emails waiting for approval
harvey outbox --approve <id>   # or --approve-all / --reject <id>
harvey warmup            # sending-domain readiness
harvey sending pause     # stop all outbound now (resume to undo)
```

Logs are in the service's **Deployments** → **View logs**.
