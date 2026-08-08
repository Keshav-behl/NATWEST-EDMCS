from fastapi import FastAPI

from app.api.applications import router as applications_router
from app.api.dimensions import router as dimensions_router
from app.api.hierarchy_sets import router as hierarchy_sets_router
from app.api.node_sets import router as node_sets_router
from app.api.node_types import router as node_types_router
from app.api.nodes import router as nodes_router
from app.api.approval_policies import approvals_router, router as approval_policies_router
from app.api.audit_log import router as audit_log_router
from app.api.extracts import router as extracts_router
from app.api.properties import router as properties_router
from app.api.requests import router as requests_router
from app.api.roles import router as roles_router
from app.api.validation import router as validation_router
from app.api.viewpoints import router as viewpoints_router

app = FastAPI(title="GOV-CHAIN")

app.include_router(applications_router)
app.include_router(dimensions_router)
app.include_router(node_types_router)
app.include_router(properties_router)
app.include_router(nodes_router)
app.include_router(hierarchy_sets_router)
app.include_router(node_sets_router)
app.include_router(viewpoints_router)
app.include_router(validation_router)
app.include_router(requests_router)
app.include_router(roles_router)
app.include_router(approval_policies_router)
app.include_router(approvals_router)
app.include_router(audit_log_router)
app.include_router(extracts_router)


@app.get("/health")
def health():
    return {"status": "ok"}
