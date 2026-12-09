from fastapi import FastAPI

from app.routes import extract

app = FastAPI(title="Medical Records BACKEND")

#plug in each group of routes
app.include_router(extract.router)

@app.get("/")
def health():
    return "ok"