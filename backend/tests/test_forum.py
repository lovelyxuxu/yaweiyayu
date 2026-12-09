import base64
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.main import create_app

HEADERS = {"X-Forum-Request": "1"}
IMAGE = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a9lUAAAAASUVORK5CYII="
)


class ForumTest(unittest.TestCase):
    def enter(self, visitor, *, try_wrong=False):
        cards = visitor.get("/api/puzzle?size=16").json()["stickers"]
        self.assertEqual(len(cards), 16)
        if try_wrong:
            wrong = [card["token"] for card in cards if card["icon"] not in {"boss", "dog-face"}][:2]
            failed = visitor.post("/api/puzzle/verify", json={"first": wrong[0], "second": wrong[1]}, headers=HEADERS)
            self.assertEqual(failed.json(), {"matched": False})
        first, second = [card["token"] for card in cards if card["icon"] in {"boss", "dog-face"}]
        response = visitor.post("/api/puzzle/verify", json={"first": first, "second": second}, headers=HEADERS)
        self.assertEqual(response.json(), {"matched": True})

    def test_guest_post_thread_gate_attachments_and_counters(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {
            "FORUM_DATA_DIR": folder,
            "FORUM_DATABASE_URL": "sqlite:///" + (Path(folder) / "forum.db").as_posix(),
            "FORUM_SECURE_COOKIES": "false",
        }):
            command.upgrade(Config("alembic.ini"), "head")
            app = create_app()
            with TestClient(app) as owner, TestClient(app) as guest:
                self.assertEqual(owner.get("/api/health").status_code, 200)
                self.assertEqual(owner.get("/api/posts").status_code, 401)
                self.assertEqual(owner.post("/api/posts", data={"body": "blocked"}, headers=HEADERS).status_code, 401)
                self.enter(owner, try_wrong=True)
                self.assertEqual(owner.post("/api/counter/kicks").status_code, 403)
                bad_media = owner.post("/api/posts", files={"files": ("fake.png", b"<html>", "image/png")}, headers=HEADERS)
                self.assertEqual(bad_media.status_code, 422)
                post = owner.post("/api/posts", files={"files": ("pixel.png", IMAGE, "image/png")}, headers=HEADERS)
                self.assertEqual(post.status_code, 201)
                post_id = post.json()["id"]
                endpoint = f"/api/posts/{post_id}"
                detail = owner.get(endpoint).json()
                media = "/api/media/" + detail["post"]["attachments"][0]["id"]
                self.assertEqual(detail["post"]["author"], "匿名楼主")
                self.assertEqual(guest.get(media).status_code, 401)
                self.enter(guest)
                partial = guest.get(media, headers={"Range": "bytes=0-7"})
                self.assertEqual(partial.status_code, 206)
                self.assertEqual(partial.content, IMAGE[:8])
                for visitor, content, nickname in ((guest, "reply-keyword_1", ""), (guest, "again", ""), (owner, "me", "园丁")):
                    result = visitor.post(endpoint + "/replies", data={"body": content, "nickname": nickname}, headers=HEADERS)
                    self.assertEqual(result.status_code, 201)
                thread = guest.get(endpoint).json()
                self.assertEqual(thread["post"]["reply_count"], 3)
                self.assertEqual([reply["author"] for reply in thread["replies"]], ["匿名 1", "匿名 1", "园丁"])
                self.assertTrue(thread["replies"][-1]["is_owner"])
                found = owner.get("/api/posts", params={"q": "keyword_1"}).json()["posts"]
                self.assertEqual([item["id"] for item in found], [post_id])
                self.assertEqual(owner.get("/api/posts", params={"q": "keyword%"}).json()["posts"], [])
                self.assertEqual(owner.post("/api/counter/kicks", headers=HEADERS).json(), {"kicks": 1, "stomps": 0})
                self.assertEqual(guest.post("/api/counter/stomps", headers=HEADERS).json(), {"kicks": 1, "stomps": 1})
                self.assertEqual(owner.get("/api/counter").json(), {"kicks": 1, "stomps": 1})
