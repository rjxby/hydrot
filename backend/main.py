import uvicorn
from fastapi import FastAPI
from backend.config import log
from backend.api import inferences, jobs

app = FastAPI()

app.include_router(jobs.router)
app.include_router(inferences.router)

if __name__ == "__main__":
    log.setup_logging()

    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)