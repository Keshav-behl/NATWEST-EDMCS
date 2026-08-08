from fastapi import FastAPI

from app.api.applications import router as applications_router
from app.api.dimensions import router as dimensions_router

app = FastAPI(title="GOV-CHAIN")

app.include_router(applications_router)
app.include_router(dimensions_router)


@app.get("/health")
def health():
    return {"status": "ok"}
