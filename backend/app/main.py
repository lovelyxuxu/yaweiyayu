import hashlib
import os
import random
import time
from collections.abc import Iterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated
from uuid import uuid4

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session, selectinload
from starlette.middleware.sessions import SessionMiddleware

from .config import database_engine, session_secret
from .media import MAX_REQUEST_SIZE, save_entry, validated_attachments
from .models import Attachment, Counter, Post, Reply, now

PAGE_SIZE = 20
REPLY_PAGE_SIZE = 50
SESSION_AGE = 7 * 24 * 60 * 60
STICKERS = (
    "red-apple", "banana", "airplane", "chair", "backpack", "alarm-clock",
    "umbrella", "soccer-ball", "soft-ice-cream", "strawberry", "shaved-ice",
    "balloon", "birthday-cake", "beach-with-umbrella", "rocket",
    "teddy-bear", "rainbow", "lady-beetle", "pencil", "crayon",
    "watermelon", "carrot", "bicycle", "snail", "sun", "kite", "mushroom",
    "candy", "duck", "artist-palette", "sport-utility-vehicle",
)


@dataclass
class Challenge:
    answer: frozenset[str]
    expires: float
    attempts: int = 0


class Guesses(BaseModel):
    first: str = Field(min_length=32, max_length=32)
    second: str = Field(min_length=32, max_length=32)


def stored_time(value):
    return value.isoformat() if value.tzinfo else value.isoformat() + "+00:00"


def media_json(item):
    return {"id": item.id, "name": item.filename, "kind": item.mime_type.split("/")[0]}


def post_json(post, *, summary=False):
    return {
        "id": post.id,
        "body": post.body[:360] if summary else post.body,
        "author": post.nickname or "匿名楼主",
        "created_at": stored_time(post.created_at),
        "active_at": stored_time(post.active_at),
        "reply_count": post.reply_count,
        "attachments": [media_json(item) for item in post.attachments],
    }


def reply_json(reply):
    label = "楼主" if reply.anon_number == 0 else f"匿名 {reply.anon_number}"
    return {
        "id": reply.id, "body": reply.body, "author": reply.nickname or label,
        "created_at": stored_time(reply.created_at), "is_owner": reply.anon_number == 0,
        "attachments": [media_json(item) for item in reply.attachments],
    }


def has_access(request: Request):
    return request.session.get("access_until", 0) > time.time()


def require_access(request: Request):
    if not has_access(request):
        raise HTTPException(401, "请先完成连连看。")


def get_db(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine) as db:
        yield db


def entry_fields(
    body: Annotated[str, Form(max_length=6000)] = "",
    nickname: Annotated[str, Form(max_length=24)] = "",
    files: Annotated[list[UploadFile] | None, File()] = None,
):
    body, nickname = body.strip(), nickname.strip()
    attachments = validated_attachments(files or [])
    if not body and not attachments:
        raise HTTPException(422, "写点内容或加一个附件再发布。")
    return body, nickname, attachments


def thread_author(request: Request, post_id: str):
    return hashlib.sha256(f"{post_id}/{request.session['guest_id']}".encode()).hexdigest()


def create_app():
    data = Path(os.getenv("FORUM_DATA_DIR", "forum-data")).resolve()
    media_dir = data / "uploads"
    media_dir.mkdir(parents=True, exist_ok=True)
    engine = database_engine()
    challenges: dict[str, Challenge] = {}

    @asynccontextmanager
    async def lifespan(_):
        yield
        engine.dispose()

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.state.engine = engine

    @app.middleware("http")
    async def request_limits(request: Request, call_next):
        path = request.url.path
        if path.startswith("/api/") and request.method == "POST":
            if request.headers.get("x-forum-request") != "1":
                return JSONResponse({"detail": "请从论坛页面操作。"}, status_code=403)
            if path != "/api/puzzle/verify" and not has_access(request):
                return JSONResponse({"detail": "请先完成连连看。"}, status_code=401)
            content_type = request.headers.get("content-type", "").lower()
            multipart = content_type.startswith("multipart/")
            limit = MAX_REQUEST_SIZE if multipart else 8192
            try:
                length = int(request.headers.get("content-length", "" if content_type else "0"))
            except (KeyError, ValueError):
                return JSONResponse({"detail": "请求缺少文件大小。"}, status_code=411)
            if not 0 <= length <= limit:
                return JSONResponse({"detail": "附件总大小超过限制。"}, status_code=413)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Robots-Tag"] = "noindex, nofollow"
        if path.startswith("/api/"):
            response.headers["Cache-Control"] = "private, no-store"
        return response

    # Session middleware must run before the request checks access.
    app.add_middleware(
        SessionMiddleware, secret_key=session_secret(data), session_cookie="forum_session",
        max_age=SESSION_AGE, same_site="lax",
        https_only=os.getenv("FORUM_SECURE_COOKIES", "false").lower() == "true",
    )

    @app.get("/api/health")
    def health(db: Annotated[Session, Depends(get_db)]):
        db.execute(select(Counter.id).where(Counter.id == 1)).scalar_one()
        return {"ok": True}

    @app.get("/api/session")
    async def session_status(request: Request):
        return {"authorized": has_access(request)}

    @app.get("/api/puzzle")
    async def puzzle(request: Request, size: int = Query(28, ge=12, le=30)):
        moment = time.monotonic()
        if old := request.session.get("challenge"):
            challenges.pop(old, None)
        for key in list(challenges):
            if challenges[key].expires < moment:
                del challenges[key]
        if len(challenges) >= 4096:
            challenges.pop(next(iter(challenges)))
        objects = random.sample(STICKERS, size - 2) + ["dog-face", "boss"]
        random.shuffle(objects)
        stickers = [{"token": uuid4().hex, "icon": name} for name in objects]
        answer = frozenset(item["token"] for item in stickers if item["icon"] in {"dog-face", "boss"})
        key = uuid4().hex
        challenges[key] = Challenge(answer, moment + 600)
        request.session["challenge"] = key
        return {"stickers": stickers}

    @app.post("/api/puzzle/verify")
    async def verify(guesses: Guesses, request: Request):
        key = request.session.get("challenge", "")
        challenge = challenges.get(key)
        if challenge is None or challenge.expires < time.monotonic():
            raise HTTPException(409, "这局过期了，请重新摆放。")
        if {guesses.first, guesses.second} != challenge.answer:
            challenge.attempts += 1
            if challenge.attempts >= 8:
                challenges.pop(key)
                raise HTTPException(409, "换一组贴纸再试吧。")
            return {"matched": False}
        challenges.pop(key)
        request.session.pop("challenge", None)
        request.session.setdefault("guest_id", uuid4().hex)
        request.session["access_until"] = int(time.time()) + SESSION_AGE
        return {"matched": True}

    web_only = [Depends(require_access)]

    @app.get("/api/posts", dependencies=web_only)
    def list_posts(
        db: Annotated[Session, Depends(get_db)],
        q: str = Query("", max_length=100), order: str = "active", page: int = Query(1, ge=1, le=10000),
    ):
        order_column = Post.created_at if order == "new" else Post.active_at
        query = select(Post).options(selectinload(Post.attachments))
        if keyword := q.strip():
            replies = select(Reply.id).where(Reply.post_id == Post.id, Reply.body.icontains(keyword, autoescape=True))
            query = query.where(or_(Post.body.icontains(keyword, autoescape=True), replies.exists()))
        query = query.order_by(order_column.desc(), Post.id.desc()).offset((page - 1) * PAGE_SIZE).limit(PAGE_SIZE + 1)
        posts = list(db.scalars(query))
        return {"posts": [post_json(post, summary=True) for post in posts[:PAGE_SIZE]], "has_more": len(posts) > PAGE_SIZE}

    @app.post("/api/posts", status_code=201, dependencies=web_only)
    def create_post(request: Request, db: Annotated[Session, Depends(get_db)], entry: Annotated[tuple, Depends(entry_fields)]):
        body, nickname, attachments = entry
        post_id = uuid4().hex
        post = Post(id=post_id, body=body, nickname=nickname, author_key=thread_author(request, post_id))
        db.add(post)
        for record, _ in attachments:
            record.post_id = post_id
        save_entry(db, attachments, media_dir)
        return {"id": post_id}

    @app.get("/api/posts/{post_id}", dependencies=web_only)
    def get_post(post_id: str, db: Annotated[Session, Depends(get_db)], page: int = Query(1, ge=1, le=100000)):
        post = db.get(Post, post_id)
        if not post:
            raise HTTPException(404, "这条帖子不存在。")
        pages = max(1, (post.reply_count + REPLY_PAGE_SIZE - 1) // REPLY_PAGE_SIZE)
        page = min(page, pages)
        replies = db.scalars(
            select(Reply).options(selectinload(Reply.attachments)).where(Reply.post_id == post_id)
            .order_by(Reply.id).offset((page - 1) * REPLY_PAGE_SIZE).limit(REPLY_PAGE_SIZE)
        )
        return {"post": post_json(post), "replies": [reply_json(reply) for reply in replies], "page": page, "pages": pages}

    @app.post("/api/posts/{post_id}/replies", status_code=201, dependencies=web_only)
    def create_reply(
        post_id: str, request: Request, db: Annotated[Session, Depends(get_db)],
        entry: Annotated[tuple, Depends(entry_fields)],
    ):
        post = db.scalar(select(Post).where(Post.id == post_id).with_for_update())
        if not post:
            raise HTTPException(404, "这条帖子不存在。")
        body, nickname, attachments = entry
        author = thread_author(request, post.id)
        anon_number = 0
        if author != post.author_key:
            anon_number = db.scalar(select(Reply.anon_number).where(
                Reply.post_id == post.id, Reply.author_key == author,
            ).limit(1))
            if anon_number is None:
                anon_number = 1 + (db.scalar(select(func.max(Reply.anon_number)).where(Reply.post_id == post.id)) or 0)
        timestamp = now()
        reply = Reply(post_id=post.id, body=body, nickname=nickname, author_key=author, anon_number=anon_number, created_at=timestamp)
        post.active_at = timestamp
        post.reply_count += 1
        page = (post.reply_count + REPLY_PAGE_SIZE - 1) // REPLY_PAGE_SIZE
        db.add(reply)
        db.flush()
        for record, _ in attachments:
            record.reply_id = reply.id
        reply_id = reply.id
        save_entry(db, attachments, media_dir)
        return {"id": reply_id, "page": page}

    @app.api_route("/api/media/{media_id}", methods=["GET", "HEAD"], dependencies=web_only)
    def media(media_id: str, db: Annotated[Session, Depends(get_db)]):
        attachment = db.get(Attachment, media_id)
        if not attachment or not (path := media_dir / attachment.id).is_file():
            raise HTTPException(404, "附件不存在。")
        return FileResponse(path, media_type=attachment.mime_type, filename=attachment.filename, content_disposition_type="inline")

    @app.get("/api/counter", dependencies=web_only)
    def counter(db: Annotated[Session, Depends(get_db)]):
        record = db.get(Counter, 1)
        return {"kicks": record.kicks, "stomps": record.stomps}

    @app.post("/api/counter/{action}", dependencies=web_only)
    def add_count(action: str, db: Annotated[Session, Depends(get_db)]):
        if action not in ("kicks", "stomps"):
            raise HTTPException(404)
        column = getattr(Counter, action)
        record = db.execute(update(Counter).where(Counter.id == 1).values(
            {column: column + 1},
        ).returning(Counter.kicks, Counter.stomps)).one()
        db.commit()
        return {"kicks": record.kicks, "stomps": record.stomps}

    static_dir = Path(os.getenv("FORUM_STATIC_DIR", "../frontend/dist")).resolve()
    if (static_dir / "index.html").is_file():
        app.mount("/assets", StaticFiles(directory=static_dir / "assets"), name="assets")
        app.mount("/stickers", StaticFiles(directory=static_dir / "stickers"), name="stickers")

        @app.get("/")
        @app.get("/forum")
        @app.get("/posts/new")
        @app.get("/posts/{post_id}")
        def frontend():
            return FileResponse(
                static_dir / "index.html",
                headers={"Cache-Control": "no-cache", "Content-Security-Policy":
                         "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'"},
            )

    return app
