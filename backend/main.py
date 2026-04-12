from fastapi import FastAPI

app = FastAPI(title="STAGING_AREA API")


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "backend"
    }