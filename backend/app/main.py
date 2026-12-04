from fastapi import FastAPI

app = FastAPI(title="SmartStudy API")


@app.get("/api/health")
def health():
    return {"status": "ok"}
