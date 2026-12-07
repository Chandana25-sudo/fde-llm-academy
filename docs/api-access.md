# Getting live Claude access (optional)

**You do not need this to finish the course.** Lessons replay example responses and every test uses
a fake client. Add credentials only when you want to see real, varying output — most useful from
module 08 onward and in the engagements.

```mermaid
flowchart TD
    Q{"Want real Claude answers?"} -->|no| OFF["Stay offline<br/>ACADEMY_MODE=offline<br/>free, nothing to set up"]
    Q -->|yes| W{"Which sign-in?"}
    W -->|"easiest"| A["Option 1: browser sign-in<br/>ant auth login"]
    W -->|"scripts and CI"| B["Option 2: API key<br/>ANTHROPIC_API_KEY"]
    W -->|"company gateway"| C["Option 3: set<br/>ANTHROPIC_BASE_URL"]
    A --> D["uv run academy doctor --live"]
    B --> D
    C --> D
```

## Option 1 — browser sign-in (recommended)

Sign in once with a **Claude Console** account (a developer account, separate from claude.ai chat).
No key to create, copy or leak:

```bash
ant auth login          # opens a browser; the SDK then finds the credential automatically
ant auth status         # shows which credential is active
```

## Option 2 — an API key

1. Create one at <https://platform.claude.com/settings/keys>.
2. Put it in your shell profile, **or** in a git-ignored `.env` file at the repo root:

```bash
cp .env.example .env     # .env is in .gitignore; never commit it
# then edit .env:  ANTHROPIC_API_KEY=sk-ant-...
```

> [!WARNING]
> An exported `ANTHROPIC_API_KEY` **overrides** a fresh `ant auth login`. If you get a 401 after
> signing in, run `echo $ANTHROPIC_API_KEY` (is an old key lingering?) and `unset` it.

## Option 3 — your organization's gateway

Some companies route Claude through their own proxy. Then set `ANTHROPIC_BASE_URL` (and whatever
credential your gateway needs). The course never prints this value.

## Check it works — one tiny call

```bash
uv run academy doctor --live     # makes ONE small request, a fraction of a cent
```

## Cost control

- Pick a cheaper model for practice: `export ACADEMY_MODEL=claude-haiku-5-5` (default is Opus 5.5).
- Set a **monthly spend limit** in the Console before running loops or evals live.
- `ACADEMY_MODE=offline` forces free replays any time, even with credentials present.
- Module 07 teaches you to read `usage` and compute cost; module 12 covers caching and batching.

## Security habits (FDE habits)

- Credentials come from the environment. **Never** put a key in code, a notebook, a screenshot or a chat.
- If a key leaks (including into a public GitHub repo), revoke it in the Console immediately; deleting the commit is not enough.
- Use a separate key per project so you can revoke one without breaking the rest.
