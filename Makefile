.DEFAULT_GOAL := help
.PHONY: help setup doctor list progress test solutions lint fmt typecheck verify clean diagrams mermaid preview

help:  ## show this menu
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

setup:  ## install everything (needs uv: https://docs.astral.sh/uv/)
	uv sync

doctor:  ## check your setup
	uv run academy doctor

list:  ## the course map
	uv run academy list

progress:  ## scoreboard of your exercise tests
	uv run academy progress

test:  ## run ALL exercise tests (they fail until you implement them -- that's the point)
	uv run pytest

solutions:  ## run every test against the reference solutions (should all pass)
	ACADEMY_SOLUTIONS=1 uv run pytest

lint:  ## ruff lint + format check
	uv run ruff check .
	uv run ruff format --check .

fmt:  ## auto-format
	uv run ruff check --fix .
	uv run ruff format .

typecheck:  ## pyright
	uv run pyright

verify:  ## what CI runs: solutions pass, stubs fail, lint is clean
	uv run python scripts/verify_course.py

diagrams:  ## rebuild every animated SVG from the diagrams.py specs
	uv run python scripts/build_diagrams.py

preview:  ## screenshot an animation to check it: make preview NAME=m07-one-api-call
	uv run python scripts/preview_diagram.py $(NAME)

mermaid:  ## check every ```mermaid block parses (needs node; first run installs deps)
	cd tools/mermaid-check && npm install --no-audit --no-fund --silent && node check.mjs

clean:  ## remove caches
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
	rm -rf .pytest_cache .ruff_cache .pyright .coverage htmlcov
