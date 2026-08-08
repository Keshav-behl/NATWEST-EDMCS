# GOV-CHAIN

A self-directed simulation of Oracle EDMCS's core data-governance model, built to learn
enterprise metadata management and hierarchy governance hands-on.

## What this is — and isn't

This is **not** Oracle software and does not run on Oracle Cloud. It mirrors the
*concepts* behind Oracle Enterprise Data Management Cloud Service — applications,
dimensions, node types, hierarchy sets, alternate hierarchies, viewpoints, requests,
staged approvals, validations, tamper-evident audit logging, and FDMEE-style extracts —
in a domain (a bank's chart-of-accounts / cost-center hierarchy) chosen to match a real
enterprise use case.

The value of this project is demonstrating that the concepts are genuinely understood
and can be implemented from scratch: cycle-safe hierarchy edges, a pluggable validation
rule engine, a multi-stage approval workflow, a hash-chained audit trail, and full/
incremental extracts. It is not, and does not claim to be, Oracle EDMCS experience.

## Architecture

```
                 ┌────────────┐
                 │   Client   │   (HTTP / curl / browser)
                 └─────┬──────┘
                        │ REST (JSON)
                 ┌─────▼──────┐
                 │  FastAPI   │   app/api/*  →  app/services/*
                 │  (app/)    │   validation engine, approval workflow,
                 └─────┬──────┘   commit-on-approval, audit hash chain
                        │ SQLAlchemy / Alembic
                 ┌─────▼──────┐
                 │ PostgreSQL │   applications, dimensions, node types,
                 │ (Docker)   │   nodes, hierarchy sets/edges, requests,
                 └─────┬──────┘   approvals, audit_log, ...
                        │ read via GET /extracts/full|incremental
                 ┌─────▼──────┐
                 │ Extract job│   scripts/ingest_extract.py
                 │ (FDMEE-    │   → TargetSystemRecord
                 │  style)    │      (downstream target application stand-in)
                 └────────────┘
```

## EDMCS concept mapping

| This project's object      | EDMCS concept                                      |
|-----------------------------|-----------------------------------------------------|
| `Application`               | Application                                          |
| `Dimension`                 | Dimension                                            |
| `NodeType`                  | Node Type                                            |
| `Property`                  | Property Definition                                  |
| `Node` / `NodePropertyValue`| Member                                                |
| `HierarchySet`               | Hierarchy                                             |
| `HierarchyEdge`              | Parent-child relationship within a hierarchy          |
| `NodeSet`                    | Node Set (scoping rule: single node or subtree)       |
| `Viewpoint`                  | Viewpoint                                             |
| `View` / `ViewViewpoint`     | View                                                  |
| `Request` / `RequestItem`    | Request / request line item                           |
| structural + custom rules    | Validations                                           |
| `Role` / `UserRole`          | Security role / access control                        |
| `ApprovalPolicy` / `Approval`| Approval workflow / workflow stage                     |
| `AuditLog` (hash-chained)    | Audit trail (this project adds tamper-evidence, which |
|                              | vanilla EDMCS audit logging does not provide)         |
| `GET /extracts/*`            | FDMEE-style extract (full / incremental)              |
| `scripts/ingest_extract.py` + `TargetSystemRecord` | FDMEE load into a target application |

## Setup

```bash
cp .env.example .env                     # DATABASE_URL for local Postgres
docker compose up -d                     # starts postgres:16 on 5432
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head                     # applies all migrations
uvicorn app.main:app --reload            # http://localhost:8000
```

Run the test suite (uses a separate `govchain_test` database so it never touches
the dev database managed by Alembic):

```bash
createdb govchain_test                   # once, if it doesn't exist
pytest                                    # or: pytest --cov=app --cov-report=term-missing
```

Seed the demo data (primary org hierarchy + alternate regulatory-reporting hierarchy
over the same leaf cost centers):

```bash
python -m scripts.seed_demo_data
python -m scripts.ingest_extract         # loads the full extract into TargetSystemRecord
```

## API reference

**Applications / Dimensions**
- `POST /applications` / `GET /applications`
- `POST /dimensions` / `GET /dimensions`

**Node types / Properties**
- `POST /node-types` / `GET /node-types`
- `POST /properties` / `GET /properties`

**Nodes**
- `POST /nodes` / `GET /nodes` / `GET /nodes/{id}` / `PATCH /nodes/{id}`

**Hierarchies**
- `POST /hierarchy-sets` / `GET /hierarchy-sets`
- `POST /hierarchy-sets/{id}/edges` — cycle-safe, node-type-checked
- `DELETE /hierarchy-sets/{id}/edges/{edge_id}`

**Node sets / Viewpoints**
- `POST /node-sets` / `GET /node-sets`
- `POST /viewpoints` / `GET /viewpoints`
- `GET /viewpoints/{id}/tree` — nested JSON hierarchy for the viewpoint's scope

**Validation (dry-run against a synthetic change)**
- `POST /validate` — structural checks + 8 custom rules

**Requests (change lifecycle)**
- `POST /requests` / `GET /requests` / `GET /requests/{id}`
- `POST /requests/{id}/items` / `GET /requests/{id}/items`
- `POST /requests/{id}/validate` — runs the same engine against real request items
- `POST /requests/{id}/submit` — instantiates the approval chain
- `POST /requests/{id}/approve` / `POST /requests/{id}/reject` — role-checked;
  final-stage approval atomically commits the request
- `GET /requests/{id}/approvals`

**Roles / Permissions**
- `POST /roles` / `GET /roles`
- `POST /user-roles` / `GET /user-roles`
- `POST /approval-policies` / `GET /approval-policies`

**Audit log**
- `GET /audit-log?node_id=` — filterable history
- `GET /audit-log/verify` — walks the hash chain, reports the first broken link

**Extracts**
- `GET /extracts/full` — entire committed state as JSON
- `GET /extracts/incremental?since=<ISO timestamp>` — only what changed, via the audit log

**Health**
- `GET /health`

## Status

All core phases (0–13) complete. Phase 14 (minimal browser demo UI) is an optional
stretch goal. Phase 15 tags the v1.0.0 release.
