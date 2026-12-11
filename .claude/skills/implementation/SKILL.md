---
name: implementation
description: Use when implementing or modifying application code, tests, architecture, or build-plan phases in this repository.
---

# Implementation

- Read the architecture draft in `docs/architecture.md` before changing project structure or layer boundaries, and propose architecture changes before implementing them.
- Follow the layer contracts in `pyproject.toml`. If a change needs a forbidden import, introduce a port at the appropriate boundary.
- Keep domain logic pure where possible
- Do not write comments or docstrings. 
- Run `just check` before finishing.
- Work on one build-plan phase at a time and stop when its acceptance criteria are met.
- For UI components and screens phases, you must also follow the ui-implementation skill.