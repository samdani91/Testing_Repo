from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import os
import uvicorn

from Config.dbConfig import connect_db
from Routes.userRoutes import router as user_router

load_dotenv()
PORT = int(os.getenv("PORT", 8081))

# Connect DB
@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    yield


# Initialize app
app = FastAPI(lifespan=lifespan)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
@app.get("/")
async def root():
    return {"message": "User Service is running!"}

app.include_router(user_router, prefix="/api/users")


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=PORT, reload=True)
