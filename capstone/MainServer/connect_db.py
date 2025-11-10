from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv

load_dotenv()

# ✅ 환경변수명 docker-compose와 통일
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://mongodb:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "db")  # 기본값을 "db"로 변경

client = AsyncIOMotorClient(MONGODB_URI)
db = client[MONGODB_DB_NAME]
