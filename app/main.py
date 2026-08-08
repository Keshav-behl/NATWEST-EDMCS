from fastapi import FastAPI

app = FastAPI(title="GOV-CHAIN")


@app.get("/health")
def health():
    return {"status": "ok"}
