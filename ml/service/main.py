from fastapi import FastAPI, HTTPException

app = FastAPI(title="SmartStudy ML service")


@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": False}


@app.post("/predict")
def predict():
    # Replaced in Phase 3. No fake predictions before a model exists.
    raise HTTPException(status_code=503, detail="Model not trained yet")
