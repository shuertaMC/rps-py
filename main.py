from dotenv import load_dotenv
from fastapi import FastAPI

from app.router import router

load_dotenv()

app = FastAPI(title="Rock Paper Scissors API")
app.include_router(router)
