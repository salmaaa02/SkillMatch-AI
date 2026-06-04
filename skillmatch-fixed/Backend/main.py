import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from Backend/ first, then fall back to project root
_env_backend = Path(__file__).parent / ".env"
_env_root    = Path(__file__).parent.parent / ".env"

if _env_backend.exists():
    load_dotenv(dotenv_path=_env_backend)
elif _env_root.exists():
    load_dotenv(dotenv_path=_env_root)
else:
    load_dotenv()  # last resort: search CWD

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import Base, engine
from routes.candidate import router as candidate_router
from routes.job import router as job_router
from routes.linkedin import router as linkedin_router

app = FastAPI(title="SkillMatch AI", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://localhost:80",
        os.getenv("FRONTEND_URL", "http://localhost:5173"),
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)

@app.get("/")
def root():
    return {"message": "SkillMatch AI backend is running", "version": "2.0.0"}

@app.get("/health")
def health():
    return {"status": "healthy"}

app.include_router(candidate_router)
app.include_router(job_router)
app.include_router(linkedin_router)
