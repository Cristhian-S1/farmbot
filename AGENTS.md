# Repository Guidelines

## Project Structure & Module Organization

This repository documents **Sabueso**, a Proyecto IV system for monitoring tomato crops. It is maintained by a single team (Unitree Go2 ground robot).

- `documentacion/`: project context. `planeacion/` holds course instructions and semester planning; `fases/` holds requirements, stage reports and assessment rubrics (see `fase1_informe_1.md` for the current stage scope); `fases/diagramas/` holds standalone HTML diagrams with SVG assets in `svg/`; `guias/` holds operator guides (VirtualBox, network and OVA export).
- `src/`: robot software (camera, detection, tracking, route, front-obstacle alert, registration and live streaming).
- `ml/`: model training and evaluation; the delivered model is versioned in `ml/modelos/`.
- `tests/`: hardware-free tests for robot code, tracker, detector, demo and ML pipeline.
- `ui/`: user interface: Flask API in `ui/api/` and React/Vite web in `ui/web/`.
- `scripts/red/`: VM/PC ↔ robot network setup (static IP, NAT, dock internet and verification).

## Build, Test, and Development Commands

CI (`.github/workflows/ci.yml`) checks whitespace, runs `shellcheck` on `scripts/red/*.sh`, compiles `src/` and `ui/api/`, runs the API tests (Python 3.8, Linux and Windows), the `tests/` suite (3.8, plus `tests/test_ml.py` on 3.11 with PyTorch), and lints and builds the web.

- `python -m pytest tests --ignore=tests/test_ml.py`: hardware-free tests; drop the `--ignore` only where PyTorch is installed.
- `cd ui/api && python -m unittest -v`: API tests.

- `shellcheck scripts/red/*.sh`: lint the network scripts.
- `python3 -m compileall -q src ui/api`: check Python syntax without hardware.
- `cd ui/web && npm ci && npm run build`: build the web interface (Node 20 or newer).
- `python3 -m http.server 8000 --bind 127.0.0.1`: optional preview server from the repository root. Open `http://127.0.0.1:8000/documentacion/fases/diagramas/contexto.html` to review a diagram.
- `git diff --check`: check unstaged changes for whitespace errors.

## Coding Style & Naming Conventions

Write project reports and diagram labels in Spanish, preserving accents and established terminology. Use Markdown headings, concise paragraphs, relative asset links, and descriptive image alt text. Preserve existing section numbering and requirement identifiers.

Follow surrounding HTML/CSS indentation, generally two spaces. Reuse existing colors, typography, and accessible SVG titles/descriptions. Use descriptive lowercase underscore filenames for new diagrams, such as `casos_uso.html`. Keep corresponding HTML and SVG diagrams consistent.

## Testing Guidelines

Validation of documentation is manual. Preview changed Markdown and HTML, verify links and image paths, and inspect SVG labels for clipping or overlap. Check report content against `documentacion/fases/rubrica_de_etapas_informes.md`. For code, run the matching commands above; the web has lint and build but no automated tests. Treat proposed software acceptance metrics as requirements, not executed tests.

## Commit & Pull Request Guidelines

Recommended messages are short and imperative, for example `docs: clarify stage 1 requirements`. Keep changes focused and within one folder when possible. PR descriptions should state the purpose, affected folders, validation performed, and related task; include screenshots for visual changes.

## Agent-Specific Instructions

graphify is the only code index, for code and semantic questions; do not use codegraph. Query `graphify-out/` with `graphify query "<question>"`. Semantic extraction uses an opencode model such as GLM 5.3. The index is local and ignored by Git.

Use claude-mem for task tracking (`work_state_write`) and persistent memory. Do not commit, push, or synchronize remote data without authorization.

## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

When the user types `/graphify`, use the installed graphify skill or instructions before doing anything else.

Rules:
- When graphify-out/graph.json exists, run `graphify query "<question>"` before your first grep, search or source-file read for a codebase question, and put this rule in every subagent prompt that explores code. Read raw files only for lines the graph or an earlier read already located. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- Dirty graphify-out/ files are expected after hooks or incremental updates; dirty graph files are not a reason to skip graphify. Only skip graphify if the task is about stale or incorrect graph output, or the user explicitly says not to use it.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
