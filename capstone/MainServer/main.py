from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
import os
from MainServer.analyze_router import router as analyze_router

app = FastAPI()

# 정적 파일 경로 설정 (절대 경로, Docker/로컬 모두 안전)
BASE_DIR = Path(__file__).resolve().parent.parent  # /app
STATIC_DIR = BASE_DIR / "MainServer/static"

# static 디렉토리 없으면 생성
if not STATIC_DIR.exists():
    STATIC_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Created static directory: {STATIC_DIR}")

# 정적 파일 mount
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# 루트 요청 시 index.html 반환
@app.get("/")
async def serve_index():
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"message": "index.html not found in /static"}

# API 라우터 등록
app.include_router(analyze_router, prefix="/api")


