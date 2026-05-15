from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import health, jobs, summarize, youtube
from app.config import get_settings

settings = get_settings()

app = FastAPI(
    title="Media Summary API",
    description="Summarize audio and video with Google Gemini",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(summarize.router)
app.include_router(youtube.router)
app.include_router(jobs.router)


@app.get("/")
async def root():
    return {"message": "Media Summary API", "docs": "/docs"}
