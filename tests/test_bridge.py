import pytest
from fastapi.testclient import TestClient
from airbridge import server
from airbridge.storage import safe_name


@pytest.fixture
def bridge(tmp_path, monkeypatch):
    for var in ("AIRBRIDGE_INBOX", "AIRBRIDGE_CACHE"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(server, "token", iter(["invite", "secret", "session", "fresh"]).__next__)
    app = server.create_app("192.168.1.2", 8765, tmp_path)
    with TestClient(app, base_url="http://127.0.0.1:8765", client=("127.0.0.1", 123),
                    headers={"Authorization": "Bearer secret"}) as pc:
        phone = TestClient(app, base_url="http://192.168.1.2:8765")
        yield pc, phone, tmp_path / "Received"


def pair(phone):
    return phone.post("/api/pair", headers={"x-invite": "invite"})


def offer(client, name="test.txt"):
    return client.post("/api/offer", json={"name": name, "size": 3}).json()["id"]


def test_pairing(bridge):
    pc, phone, _ = bridge
    assert pc.get("/").status_code == 200
    assert b"<svg" in pc.get("/api/qr").content
    assert phone.get("/api/state", headers={"Authorization":"Bearer secret"}).status_code == 401
    assert phone.get("/api/qr").status_code == 401
    assert pair(phone).is_success
    assert pair(phone).status_code == 403
    assert phone.post("/api/reset").status_code == 403
    assert phone.post("/api/offer", headers={"Origin":"http://other"}).status_code == 403
    assert pc.post("/api/reset").is_success
    assert phone.get("/api/state").status_code == 401


def test_expired(bridge, monkeypatch):
    _, phone, _ = bridge
    import types
    monkeypatch.setattr(server, "time", types.SimpleNamespace(monotonic=lambda: float("inf")))
    assert pair(phone).status_code == 403


def test_upload(bridge):
    pc, phone, folder = bridge
    pair(phone)
    for choice in ["reject","approve","approve"]:
        key = offer(phone)
        url = "/api/upload/" + key
        assert phone.put(url, content=b"abc").status_code == 403
        assert phone.post(f"/api/decision/{key}/approve").status_code == 403
        assert pc.post(f"/api/decision/{key}/{choice}").is_success
        assert phone.put(url, content=b"abc").is_success == (choice=="approve")
        assert phone.put(url, content=b"abc").status_code == 403
    assert (folder / "test.txt").read_bytes() == b"abc"
    assert (folder / "test (1).txt").read_bytes() == b"abc"


def test_download(bridge):
    pc, phone, _ = bridge
    pair(phone)
    key = offer(pc)
    url = "/api/download/" + key
    assert phone.get(url).status_code == 403
    assert pc.put("/api/upload/"+key, content=b"abc").is_success
    assert phone.get(url).content == b"abc"
    assert phone.get(url, headers={"Range":"bytes=1-2"}).content == b"bc"
    phone.cookies.clear()
    assert phone.get(url).status_code == 401


@pytest.mark.parametrize("body", [b"xx", b"xxxx"])
def test_bad_size(bridge, body):
    pc, phone, folder = bridge
    pair(phone)
    key = offer(phone)
    pc.post(f"/api/decision/{key}/approve")
    assert phone.put("/api/upload/"+key, content=body).status_code == 409
    assert not list(folder.iterdir())


def test_names():
    assert safe_name("CON.txt") == "_CON.txt"
    assert safe_name("../../file:ads") == "_.._file_ads"
    assert safe_name("...") == "file"

