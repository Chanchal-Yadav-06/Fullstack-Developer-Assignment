import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine, Base
from app.routes import chat

load_dotenv()

# Create tables on startup (fine for a small project; use Alembic migrations for production)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI Customer Support Assistant API",
    description="Backend for an AI-powered customer support chatbot.",
    version="1.0.0",
)

origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)


@app.get("/")
def root():
    return {"status": "ok", "message": "AI Customer Support Assistant API is running."}


@app.get("/health")
def health():
    return {"status": "healthy"}
