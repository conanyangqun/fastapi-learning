# 测试
import json
import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from .app import app, fake_notes_db, fake_users_db, password_hash
from .models import NoteInDb, UserInDb

client = TestClient(app)

USERNAME, PASSWORD = "test01", "test01"


@pytest.fixture(autouse=True)
def reset_dbs():
    """每个测试前重置内存数据库，保证测试之间互不干扰"""
    fake_users_db.clear()
    fake_users_db[USERNAME] = UserInDb(
        username=USERNAME,
        hashed_password=password_hash.hash(PASSWORD),
    )
    fake_notes_db.clear()


@pytest.fixture
def auth_headers():
    """已登录用户 test01 的鉴权头"""
    resp = client.post(
        "/auth/login",
        data={"username": USERNAME, "password": PASSWORD},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
def other_headers():
    """另一个用户 test02 的鉴权头（用于隔离/越权测试）"""
    resp = client.post(
        "/auth/register",
        json={"username": "test02", "password": "test02"},
    )
    assert resp.status_code == 200
    resp = client.post(
        "/auth/login",
        data={"username": "test02", "password": "test02"},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
def sample_note():
    return {"title": "my note", "content": "hello fastapi", "tags": ["test"]}


@pytest.fixture
def created_note(auth_headers, sample_note):
    """通过 API 创建一条笔记，供读取/更新/删除测试复用"""
    resp = client.post("/notes", json=sample_note, headers=auth_headers)
    assert resp.status_code == 200
    return resp.json()


def _seed_note(owner=USERNAME, title="t", content="c", tags=None):
    """直接往假数据库塞一条笔记，供列表/搜索/分页测试构造数据"""
    note_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    fake_notes_db[note_id] = NoteInDb(
        id=note_id,
        owner=owner,
        title=title,
        content=content,
        tags=tags if tags is not None else [],
        created_at=now,
        updated_at=now,
    )
    return note_id


# --- 注册 ---
def test_register_success():
    resp = client.post(
        "/auth/register",
        json={"username": "test02", "password": "test02"},
    )
    assert resp.status_code == 200
    assert resp.json() == {"username": "test02"}
    assert "test02" in fake_users_db


def test_register_duplicate():
    resp = client.post(
        "/auth/register",
        json={"username": USERNAME, "password": PASSWORD},
    )
    assert resp.status_code == 409
    assert resp.json() == {"detail": "Username already registered."}


def test_register_invalid_password():
    resp = client.post(
        "/auth/register",
        json={"username": "test02", "password": "123"},
    )
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["loc"] == ["body", "password"]


# --- 登录 ---
def test_login_success():
    resp = client.post(
        "/auth/login",
        data={"username": USERNAME, "password": PASSWORD},
    )
    assert resp.status_code == 200
    assert resp.json()["token_type"] == "bearer"
    assert resp.json()["access_token"]


@pytest.mark.parametrize(
    "username,password",
    [
        ("nobody", PASSWORD),
        (USERNAME, "wrongpassword"),
    ],
)
def test_login_invalid_credentials(username, password):
    resp = client.post(
        "/auth/login",
        data={"username": username, "password": password},
    )
    assert resp.status_code == 401
    assert resp.json() == {"detail": "Incorrent username or password."}


# --- 鉴权 ---
def test_notes_requires_auth():
    assert client.get("/notes").status_code == 401
    assert client.post("/notes", json={}).status_code == 401


def test_invalid_token():
    resp = client.get(
        "/notes",
        headers={"Authorization": "Bearer not-a-valid-token"},
    )
    assert resp.status_code == 401
    assert resp.json() == {"detail": "Could not validate credentials."}


def test_process_time_header(auth_headers):
    resp = client.get("/notes", headers=auth_headers)
    assert resp.status_code == 200
    assert "X-Process-Time" in resp.headers


# --- 创建笔记 ---
def test_create_note(auth_headers, sample_note):
    resp = client.post("/notes", json=sample_note, headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert {k: data[k] for k in sample_note} == sample_note
    assert data["owner"] == USERNAME
    assert data["id"] in fake_notes_db
    assert data["created_at"] and data["updated_at"]


def test_create_note_default_tags(auth_headers):
    resp = client.post(
        "/notes",
        json={"title": "no tags", "content": "content"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["tags"] == []


def test_create_note_invalid_body(auth_headers):
    resp = client.post(
        "/notes",
        json={"title": "", "content": "x"},
        headers=auth_headers,
    )
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["loc"] == ["body", "title"]


# --- 读取与分页 ---
def test_get_note_by_id(auth_headers, created_note):
    resp = client.get(f"/notes/{created_note['id']}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json() == created_note


def test_get_note_not_found(auth_headers):
    resp = client.get("/notes/does-not-exist", headers=auth_headers)
    assert resp.status_code == 404
    assert resp.json() == {"detail": "Note not found."}


def test_get_notes_only_owner(auth_headers, other_headers):
    _seed_note(owner=USERNAME, title="mine")
    _seed_note(owner="test02", title="theirs")

    resp = client.get("/notes", headers=auth_headers)
    assert resp.status_code == 200
    assert [n["title"] for n in resp.json()] == ["mine"]

    resp = client.get("/notes", headers=other_headers)
    assert [n["title"] for n in resp.json()] == ["theirs"]


def test_get_notes_pagination(auth_headers):
    for i in range(5):
        _seed_note(title=f"note {i}")

    resp = client.get("/notes?skip=1&limit=2", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 2


# --- 搜索 ---
def test_search_notes(auth_headers):
    _seed_note(title="Python Tips", content="learn fastapi", tags=["python", "web"])
    _seed_note(title="Shopping List", content="buy milk", tags=["life"])
    _seed_note(owner="test02", title="Python Secret", content="hidden", tags=["python"])

    resp = client.get("/notes/search?q=python", headers=auth_headers)
    assert resp.status_code == 200
    assert [n["title"] for n in resp.json()] == ["Python Tips"]

    resp = client.get("/notes/search?tag=WEB", headers=auth_headers)
    assert [n["title"] for n in resp.json()] == ["Python Tips"]


# --- 更新 ---
def test_full_update_note(auth_headers, created_note):
    payload = {"title": "updated", "content": "new content", "tags": ["new"]}
    resp = client.put(
        f"/notes/{created_note['id']}",
        json=payload,
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert {k: data[k] for k in payload} == payload
    assert data["id"] == created_note["id"]
    assert data["owner"] == USERNAME


def test_partial_update_note(auth_headers, created_note):
    resp = client.patch(
        f"/notes/{created_note['id']}",
        json={"title": "patched"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["title"] == "patched"
    assert data["content"] == created_note["content"]
    assert data["tags"] == created_note["tags"]


def test_partial_update_rejects_null(auth_headers, created_note):
    resp = client.patch(
        f"/notes/{created_note['id']}",
        json={"title": None},
        headers=auth_headers,
    )
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["loc"] == ["body", "title"]


# --- 删除 ---
def test_delete_note(auth_headers, created_note):
    note_id = created_note["id"]
    resp = client.delete(f"/notes/{note_id}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json() == {"message": "note deleted"}
    assert note_id not in fake_notes_db
    assert client.get(f"/notes/{note_id}", headers=auth_headers).status_code == 404


# --- 越权访问 ---
def test_other_user_cannot_access_note(auth_headers, other_headers, created_note):
    note_id = created_note["id"]
    for method, kwargs in [
        ("get", {}),
        ("put", {"json": {"title": "hack", "content": "hack"}}),
        ("patch", {"json": {"title": "hack"}}),
        ("delete", {}),
        ("post", {}),
    ]:
        url = f"/notes/{note_id}/archive" if method == "post" else f"/notes/{note_id}"
        resp = getattr(client, method)(url, headers=other_headers, **kwargs)
        assert resp.status_code == 404, (method, resp.text)

    # 原笔记未被改动
    assert client.get(f"/notes/{note_id}", headers=auth_headers).json() == created_note


# --- 流式导出 ---
def test_export_notes_stream(auth_headers):
    for i in range(3):
        _seed_note(title=f"stream {i}")
    _seed_note(owner="test02", title="not mine")

    resp = client.get("/notes/export/stream", headers=auth_headers)
    assert resp.status_code == 200
    notes = [json.loads(line) for line in resp.text.splitlines() if line.strip()]
    assert len(notes) == 3
    assert all(n["owner"] == USERNAME for n in notes)


# --- 后台任务 ---
def test_archive_note(auth_headers, created_note):
    resp = client.post(
        f"/notes/{created_note['id']}/archive",
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json() == {"message": "note archived"}
