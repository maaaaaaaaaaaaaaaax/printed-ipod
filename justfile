check:
    uv run ruff format --check
    uv run ruff check
    uv run ty check
    uv run lint-imports
    uv run pytest

fix:
    uv run ruff format
    uv run ruff check --fix

run:
    uv run --env-file .env python -m printed_ipod

sim *args:
    uv run --env-file .env python -m printed_ipod.sim {{args}}

fake-print:
    uv run python -m printed_ipod.printing.frame_printer

play *args:
    uv run python -m printed_ipod.player.demo {{args}}

keys:
    uv run python -m printed_ipod.input.demo
