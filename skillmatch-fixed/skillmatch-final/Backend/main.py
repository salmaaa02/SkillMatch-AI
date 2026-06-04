from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import Base, engine
from routes.candidate import router as candidate_router
from routes.job import router as job_router
from routes.linkedin import router as linkedin_router

app = FastAPI(title="SkillMatch AI", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000", "http://localhost:80"],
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
