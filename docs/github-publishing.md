# Publishing this repo to your personal GitHub (and studying from it)

You will learn from this repo **on GitHub**: the lectures render with diagrams and animations, your
commits record your progress, and CI proves the course still works. This page gets you there safely.

```mermaid
flowchart LR
    A["1 · Create an EMPTY repo<br/>on github.com"] --> B["2 · git init<br/>+ personal identity"]
    B --> C["3 · Secrets check"]
    C --> D["4 · First commit and push"]
    D --> E["5 · Check the README,<br/>animations and CI"]
    E --> F["6 · Study loop:<br/>branch per module"]
```

## 1. Create the empty repository

On github.com, signed in to your **personal** account: **New repository** →
name `fde-llm-academy` → **do not** add a README, `.gitignore` or license (you already have them)
→ Create. Choose **Private** while you study; make it **Public** later if you want it as a portfolio piece.

## 2. Initialise git with your personal identity

> [!WARNING]
> If this laptop is also used for work, git may default to a **work name, email or GitHub login**.
> Set the identity *for this repo only* so your personal commits never carry it.

```bash
cd fde-llm-academy
git init -b main
git config user.name  "Your Name"
git config user.email "<id>+<username>@users.noreply.github.com"   # GitHub Settings → Emails → keep my email private
git config --local --list | grep user                              # confirm it is YOUR identity
```

## 3. Secrets check (30 seconds that can save you a rotated key)

```bash
git status --short | head -30                  # skim: is anything here that should not be public?
git check-ignore -v .env                       # should print the .gitignore rule that ignores it
git add -A && git ls-files | grep -E '(^|/)\.env$' || echo "no .env tracked: good"
git grep -nE 'sk-ant-[A-Za-z0-9_-]{10,}' || echo "no API keys found: good"
```

## 4. First commit and push

Pick **one** authentication method:

| Method | Setup |
|---|---|
| **GitHub CLI** (easiest) | `brew install gh && gh auth login` → choose *GitHub.com* → sign in as your personal account. Check with `gh auth status`. |
| **HTTPS + token** | create a fine-grained Personal Access Token (Contents: read/write on this repo only); git asks for it as the password and your keychain remembers it. |
| **SSH** | `ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_personal`, add the `.pub` to GitHub → Settings → SSH keys, then use a `Host github-personal` alias in `~/.ssh/config` so it doesn't clash with a work key. |

```bash
git add -A
git commit -m "Initial commit: FDE LLM Academy"
git remote add origin https://github.com/<your-username>/fde-llm-academy.git   # or the SSH URL
git remote -v                                                                    # right account?
git push -u origin main
```

## 5. Check what GitHub shows

- Open the repo front page: the animated journey diagram should be moving; Mermaid should render.
- Open `modules/07_claude_api_basics/README.md`: animations, callouts and collapsible quiz answers.
- **Actions** tab: the CI workflow should run and go green (it runs `make verify`).
- Optional: add the CI badge to the top of `README.md`:
  `![CI](https://github.com/<your-username>/fde-llm-academy/actions/workflows/ci.yml/badge.svg)`

## 6. The study loop on GitHub

```bash
git switch -c learn/07-claude-api-basics     # one branch per module
# ...read, run, implement exercises.py...
uv run academy test 7
git add -A && git commit -m "Module 07: exercises 1-7 passing"
git switch main && git merge --no-ff learn/07-claude-api-basics
git push
```

Make it a habit:
- **One commit per module** (more is fine). A green history is a portfolio.
- Use **Issues** as a study log: one issue per module with a checklist (lecture, lessons, exercises, quiz, teach-back). Close it when done.
- Use a **Project board** (Todo / Doing / Done) for the 15 modules and 3 engagements.
- Write your `notes/` as Markdown in the repo. Three lines per module: *what clicked, what I got wrong, how I'd explain it to a customer*.
- Tag milestones: `git tag milestone-07-api && git push --tags`.

## What not to publish

- API keys or `.env` files (revoke and rotate immediately if you ever do).
- Anything from an employer or a real customer: data, tickets, names, internal URLs, architecture. The engagements use fictional companies on purpose — keep it that way in your notes.

## Troubleshooting

| Problem | Fix |
|---|---|
| `remote: Permission denied` / `403` | you are signed in as a different GitHub account: `gh auth status`, `gh auth login`, or fix the remote URL |
| commits show the wrong author | `git config user.email` in this repo; rewrite the last commit with `git commit --amend --reset-author` (before pushing) |
| `rejected ... non-fast-forward` | you created the repo with a README: `git pull --rebase origin main` then push |
| CI red on first push | open the failing step in the Actions tab; most often a missing `uv.lock` in the commit |
| a key was pushed | revoke it in the Claude Console **now**; then clean history (`git filter-repo`) or recreate the repo |
