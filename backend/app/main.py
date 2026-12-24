from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.routers import auth, comments, friendships, posts, users
from app.security import signing_key


@asynccontextmanager
async def lifespan(app: FastAPI):
    signing_key()
    yield


app = FastAPI(title="BautroBook API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"],
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(auth.router, prefix="/api")
app.include_router(users.router, prefix="/api")
app.include_router(posts.router, prefix="/api")
app.include_router(comments.router, prefix="/api")
app.include_router(friendships.router, prefix="/api")

@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, exc: RequestValidationError):
    detail = [{key: err[key] for key in ("loc", "msg", "type")} for err in exc.errors()]
    return JSONResponse({"detail": detail}, status_code=422)


@app.get("/")
def root():
    return {"message": "BautroBook API"}
