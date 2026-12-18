from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI  # noqa: E402

from app.router import router  # noqa: E402

app = FastAPI(title="Rock Paper Scissors API")
app.include_router(router)
