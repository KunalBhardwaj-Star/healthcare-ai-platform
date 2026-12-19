from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException
from app.database.session import check_database_connection

import logging

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Healthcare AI Platform",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Healthcare AI Platform API is running"}

@app.get("/health")
async def health():
    try:
        result = await check_database_connection()

        return {
            "status": "healthy",
            "database": "connected",
            "test_query": result
        }

    except Exception:
        logger.exception("Supabase database connection failed")

        raise HTTPException(
            status_code=503,
            detail="Database connection failed"
        )