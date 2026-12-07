# Setting up a new laptop

Goal: from a bare machine to `uv run academy doctor` all green. About 10 minutes.

## 1. Install the tools

| Tool | Why | macOS | Windows | Linux |
|---|---|---|---|---|
| **git** | version control | `brew install git` | [git-scm.com](https://git-scm.com/download/win) | `sudo apt install git` |
| **uv** | Python + packages (like `pnpm`) | `brew install uv` | `powershell -c "irm https://astral.sh/uv/install.ps1 \| iex"` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| **VS Code** (recommended) | editor | [code.visualstudio.com](https://code.visualstudio.com) | same | same |
| **Node 20+** (optional) | only the Mermaid checker (`make mermaid`) | `brew install node` | nodejs.org | your package manager |
| **Docker** (optional) | only module 14 | Docker Desktop | Docker Desktop | `docker.io` |

You do **not** need to install Python yourself: `uv` downloads the version the project pins (3.12).

## 2. Get the repo and install dependencies

```bash
git clone <your-repo-url> fde-llm-academy
cd fde-llm-academy
uv sync                       # creates .venv and installs everything
uv run academy doctor         # green = ready
uv run academy list           # the course map
```

## 3. VS Code (optional but nice)

Open the folder and accept the recommended extensions (Python, Ruff, Markdown Mermaid). Then
`Cmd/Ctrl+Shift+P` → *Python: Select Interpreter* → `.venv`. The Markdown preview
(`Cmd/Ctrl+Shift+V`) renders Mermaid and the animated SVGs.

## 4. Prefer the browser? Use a Codespace

On GitHub: **Code → Codespaces → Create codespace on main**. The `.devcontainer/` config installs
everything automatically, so you can study with nothing installed locally.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `uv: command not found` | PATH not refreshed | open a new terminal; or `brew install uv` |
| `Python >= 3.11` check fails | ran outside `uv run` | use `uv run academy doctor`, not `python` |
| `ModuleNotFoundError: academy` | skipped install | `uv sync` from the repo root |
| `package: x missing` in doctor | partial install | `uv sync` again |
| 401 / `AuthenticationError` | old key overriding login | see [`api-access.md`](api-access.md) |
| `APIConnectionError` | proxy / VPN / gateway | check `ANTHROPIC_BASE_URL`; or use `ACADEMY_MODE=offline` |
| Animated diagrams don't move | viewer lacks SVG animation | open on GitHub or in a browser; the text list under each still tells the story |
| Mermaid shows an error box | bad diagram syntax | run `make mermaid` to find the block |
