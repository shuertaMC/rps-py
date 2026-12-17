from fastapi import FastAPI

from app.router import router

app = FastAPI(title="Rock Paper Scissors API")
app.include_router(router)
// uc39-edit-1
