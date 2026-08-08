# CLAUDE.md — GOV-CHAIN (Oracle EDMCS/EPM Cloud Hands-On Learning Project)

**Repo:** https://github.com/Keshav-behl/NATWEST-EDMCS
**Owner:** Keshav Behl (github: `Keshav-behl`)
**Stack:** Python 3.11+, FastAPI, PostgreSQL, SQLAlchemy, Alembic, pytest, Docker Compose

## What this project is

A self-directed simulation of Oracle EDMCS's core data-governance model, built to learn
enterprise metadata management and hierarchy governance hands-on. It is **not** Oracle
software and does not run on Oracle Cloud — it mirrors the *concepts* (applications,
dimensions, node types, hierarchy sets, alternate hierarchies, viewpoints, requests,
staged approvals, validations, tamper-evident audit logging, FDMEE-style extracts) in a
domain (a bank's chart-of-accounts / cost-center hierarchy) chosen to match a real
enterprise use case. Every README and commit should keep this framing honest — this
project's value is demonstrating that the concepts are genuinely understood and can be
implemented, not pretending to be Oracle experience.

---

## How to use this file

This is a Claude Code project file. Open this repo in Claude Code and say:
`"Read CLAUDE.md and start Phase 0."` Claude Code should complete one phase at a time,
run the tests for that phase, commit, and stop to let you review before continuing to
the next phase (say `"continue to Phase N"` when ready). Don't let it batch multiple
phases into one commit — the point of this structure is a clean, reviewable,
phase-by-phase history you can actually explain in an interview.

---

## Global rules for every phase (read this before Phase 0)

1. **Git identity — set once, locally, at the start of Phase 0 (not `--global`):**
   ```bash
   git config user.name "Keshav-behl"
   git config user.email "keshavbehl.bt23ece@pec.edu.in"
   ```
   This is a local (repo-scoped) config change only — it must not touch global git
   settings or any other repository on this machine.

2. **Remote:**
   ```bash
   git remote add origin https://github.com/Keshav-behl/NATWEST-EDMCS.git
   ```
   (skip if already set).

3. **One commit per phase.** Each phase below ends with an exact commit message to use.
   Do not squash phases together and do not split a single phase across multiple commits.

4. **Commit messages must be clean — no AI attribution.** Do not add `Co-Authored-By:
   Claude`, `Generated with Claude Code`, or any similar trailer. This is Keshav's
   repository, directed and reviewed by him at every phase; commits should read as
   ordinary engineering commits under his name and email as configured above.

5. **Tests before commit.** Every phase that adds logic must add or update `pytest`
   tests for that logic, and all tests must pass before the commit for that phase is made.

6. **Don't push automatically.** Stop after each commit. Keshav will review the diff and
   push manually (`git push origin main`) once he's comfortable explaining what was built.

7. **Update `README.md`'s status line** at the end of every phase (see Phase 0) so the
   repo always shows honest, current progress.

---

## Phase 0 — Project scaffolding & environment

- `git init` (if not already a repo), then apply the git identity/remote steps above.
- Folder structure:
  ```
  app/
    api/
    models/
    core/
    services/
  tests/
  scripts/
  alembic/
  docker-compose.yml
  requirements.txt
  .env.example
  .gitignore
  README.md
  ```
- `docker-compose.yml`: one `postgres:16` service, exposed on 5432, with a named volume.
- `requirements.txt`: `fastapi`, `uvicorn[standard]`, `sqlalchemy`, `psycopg2-binary`,
  `alembic`, `pydantic`, `python-dotenv`, `pytest`, `httpx`.
- `.env.example`: `DATABASE_URL=postgresql://govchain:govchain@localhost:5432/govchain`.
- `.gitignore`: standard Python + `.env` + `__pycache__` + `.venv`.
- `README.md` v0: project title, the two-paragraph honest description from the top of
  this file, a `## Status` section reading `Phase 0 complete — scaffolding only.`
- Verify: `docker compose up -d`, app boots (even as a bare FastAPI `/health` endpoint
  returning `{"status": "ok"}`), then `docker compose down`.

**Commit message:** `Phase 0: project scaffolding, Docker/Postgres setup, and tooling`

---

## Phase 1 — Applications & Dimensions

- SQLAlchemy models: `Application(id, name, description, created_at)`,
  `Dimension(id, application_id, name, description)`.
- Alembic migration for both tables.
- API: `POST/GET /applications`, `POST/GET /dimensions`.
- Tests: create an application, create a dimension under it, list both.

**Commit message:** `Phase 1: applications and dimensions data model + CRUD API`

---

## Phase 2 — Node Types & Properties

- Models: `NodeType(id, dimension_id, name)`, `Property(id, node_type_id, name, data_type,
  required, unique_in_dimension, regex, allowed_values)`.
- API: `POST/GET /node-types`, `POST/GET /properties`.
- Tests: create a node type with 3+ properties of different validation shapes.

**Commit message:** `Phase 2: node types and configurable properties`

---

## Phase 3 — Nodes & property validation

- Models: `Node(id, node_type_id, created_at)`, `NodePropertyValue(node_id, property_id, value)`.
- On node create/update: enforce `required`, `regex`, `unique_in_dimension`,
  `allowed_values` from Phase 2.
- API: `POST/GET/PATCH /nodes`.
- Tests: a node missing a required property is rejected; a duplicate "unique" value is
  rejected; a valid node is created cleanly.

**Commit message:** `Phase 3: node records with property validation`

---

## Phase 4 — Hierarchy Sets & Hierarchy Edges

- Models: `HierarchySet(id, dimension_id, name, parent_node_type_id, child_node_type_id)`,
  `HierarchyEdge(id, hierarchy_set_id, parent_node_id, child_node_id)`.
- Cycle-detection check before any edge is written (walk ancestors of the proposed
  parent; reject if the child appears in that chain).
- Orphan check: every non-root node must have exactly one parent edge *within a given
  hierarchy set* (a node can appear in more than one hierarchy set — that's how alternate
  hierarchies work, see Phase 10).
- API: `POST /hierarchy-sets`, `POST /hierarchy-sets/{id}/edges`, `DELETE .../edges/{id}`.
- Tests: cycle attempt is rejected; valid multi-level tree builds correctly.

**Commit message:** `Phase 4: hierarchy sets with cycle-safe parent-child edges`

---

## Phase 5 — Node Sets, Viewpoints, Views

- Models: `NodeSet(id, hierarchy_set_id, root_node_id, include_subtree: bool)`,
  `Viewpoint(id, node_type_id, hierarchy_set_id, node_set_id, name)`,
  `View(id, name)`, `ViewViewpoint(view_id, viewpoint_id)`.
- API: `GET /viewpoints/{id}/tree` → nested JSON hierarchy for that viewpoint's scope.
- Tests: a node_set scoped to a subtree returns only that branch; full-tree scope returns
  everything.

**Commit message:** `Phase 5: node sets, viewpoints, and tree-view API`

---

## Phase 6 — Validation engine (structural + custom)

- Structural validations (always on): no orphans, no cycles, parent/child node-type
  compatibility per hierarchy set (already partly in Phase 4 — consolidate here into a
  reusable `validate_structure()` service).
- Custom validation rules — implement at least these 8, each as a small rule class with
  a shared interface:
  1. Required property present
  2. Regex format match
  3. Unique-in-dimension
  4. Allowed-values membership
  5. Leaf-only flag (e.g. `gl_posting_allowed` can only be true on nodes with no children)
  6. Inactive nodes cannot gain new children
  7. Max hierarchy depth (configurable per hierarchy set)
  8. No duplicate sibling names under the same parent
- API: `POST /requests/{id}/validate` (dry-run — see Phase 7 for what a request is; this
  phase can validate against a synthetic payload if requests don't exist yet, then be
  wired into the real request flow in Phase 7).
- Tests: one test per rule, both a passing and failing case.

**Commit message:** `Phase 6: structural + custom validation engine (8 rules)`

---

## Phase 7 — Requests & change lifecycle

- Models: `Request(id, viewpoint_id, status: draft|submitted|approved|rejected|committed,
  created_by, created_at)`, `RequestItem(id, request_id, action: add|move|update|delete,
  node_id, field, old_value, new_value)`.
- API: `POST /requests`, `POST /requests/{id}/items`, `POST /requests/{id}/validate`
  (now runs Phase 6's engine against the actual request_items), `POST /requests/{id}/submit`.
- Tests: full draft → add items → validate (fail case + fix + pass) → submit lifecycle.

**Commit message:** `Phase 7: request model and change lifecycle`

---

## Phase 8 — Roles, permissions & approval workflow

- Models: `Role(id, name: viewer|steward|approver|admin)`, `UserRole(user_id, role_id,
  scope_application_id)`, `ApprovalPolicy(id, node_type_id, stages: int)`,
  `Approval(id, request_id, stage, approver_user_id, decision: pending|approved|rejected,
  decided_at)`.
- Submitting a request instantiates its approval chain from the policy attached to its
  node type (e.g. 2-stage: Steward submits → Approver stage 1 → Approver stage 2).
- API: `POST /requests/{id}/approve`, `POST /requests/{id}/reject` — both role-checked
  against the current stage's required role/scope.
- Tests: correct-role approval advances the stage; wrong-role approval is rejected with
  403; rejection at any stage halts the request; a Steward cannot approve their own request.

**Commit message:** `Phase 8: role-based multi-stage approval workflow`

---

## Phase 9 — Commit logic & tamper-evident audit log

- On the final approval of a request: apply all `RequestItem`s to `Node` /
  `NodePropertyValue` / `HierarchyEdge` atomically (single DB transaction; roll back
  entirely on any failure), then set `Request.status = committed`.
- Model: `AuditLog(id, request_id, node_id, field, old_value, new_value, actor,
  stage, timestamp, entry_hash, prev_hash)` — `entry_hash` is a hash of this row's
  content chained to `prev_hash` (the previous row's `entry_hash`), so any retroactive
  edit to a past row breaks the chain.
- API: `GET /audit-log?node_id=...`, `GET /audit-log/verify` (walks the chain and
  reports the first broken link, if any).
- Tests: a normal approve-and-commit produces one audit row per changed field; manually
  mutating a historical row in the test DB causes `/audit-log/verify` to detect the break.

**Commit message:** `Phase 9: atomic commit-on-approval + hash-chained audit log`

---

## Phase 10 — Alternate hierarchy + demo seed data

- `scripts/seed_demo_data.py`: seeds a "Cost Center" dimension with a primary
  organizational hierarchy —
  ```
  NatWest Group (root)
   ├─ Retail Banking
   │    ├─ CC-1001 Branch Ops North
   │    └─ CC-1002 Branch Ops South
   ├─ Technology
   │    ├─ CC-2001 Software Engineering
   │    └─ CC-2002 Data & Platform Engineering
   └─ Corporate Functions
        └─ CC-3001 Finance
  ```
  and a **second hierarchy set** over the same four leaf nodes, regrouped by
  "Regulatory Reporting" category instead of org structure — this is the concrete
  alternate-hierarchy example.
- Tests: both hierarchy sets resolve independently over the same underlying nodes.

**Commit message:** `Phase 10: alternate hierarchy example + demo seed data`

---

## Phase 11 — Extracts (full & incremental)

- API: `GET /extracts/full` (entire committed state as JSON), `GET
  /extracts/incremental?since=<ISO timestamp>` (only nodes/edges changed since then, via
  the audit log).
- Optional mock target: a `TargetSystemRecord` table that an `ingest_extract.py` script
  loads the extract into, logging a row count — a loose stand-in for an FDMEE-style load
  into a downstream target application.
- Tests: incremental extract after a single change returns exactly that change.

**Commit message:** `Phase 11: full and incremental extract endpoints (FDMEE-style export)`

---

## Phase 12 — CI + test hardening

- `.github/workflows/ci.yml`: on push/PR, spin up Postgres service container, install
  deps, run `pytest` with coverage.
- Review all prior phases for missing edge-case tests; fill gaps.

**Commit message:** `Phase 12: CI pipeline + test coverage hardening`

---

## Phase 13 — Documentation

- Full `README.md` rewrite:
  - What this project is / is not (keep the honest framing from the top of this file)
  - Architecture diagram (ASCII, client → FastAPI → Postgres → extract job)
  - **EDMCS term-mapping table** (this table's own object name ↔ EDMCS's real term)
  - Setup instructions (`docker compose up`, `alembic upgrade head`, `uvicorn app.main:app`)
  - API reference (endpoint list, one line each)
  - `## Status` updated to `All phases complete.`

**Commit message:** `Phase 13: full documentation and EDMCS concept-mapping README`

---

## Phase 14 (optional, only if time remains) — Minimal demo UI

- One static `index.html` + vanilla JS (no framework) that hits `/viewpoints/{id}/tree`
  and renders it as a nested list, plus a simple form to submit a request. This is a
  stretch goal purely for a live demo in an interview — skip if short on time.

**Commit message:** `Phase 14: minimal browser demo UI`

---

## Phase 15 — Release

- `git tag v1.0.0 -m "GOV-CHAIN v1.0.0 — EDMCS concept simulation, all core phases complete"`
- `git push origin main --tags`

**Commit message:** `Phase 15: v1.0.0 release`
