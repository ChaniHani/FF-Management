"""User journeys over real HTTP. The server is shared by the module, so each test uses its own keys."""

import uuid

import pytest


@pytest.fixture
def key() -> str:
    return f"e2e-{uuid.uuid4().hex[:8]}"


def evaluate(http, key, env, tenant=None):
    params = {"env": env} | ({"tenant_id": tenant} if tenant else {})
    response = http.get(f"/flags/{key}/evaluate", params=params)
    assert response.status_code == 200
    return response.json()  # true / false


def test_server_is_healthy(http):
    assert http.get("/health").json() == {"status": "ok"}


def test_full_flag_lifecycle(http, key):
    # 1. Create: on for everyone in dev; in prod an "off" override for acme.
    created = http.post(
        "/flags",
        json={
            "key": key,
            "environments": {
                "dev": {"enabled": True},
                "prod": {"enabled": False, "tenants": ["acme"]},
            },
        },
    )
    assert created.status_code == 201

    # Seen in the dashboard list and on the evaluation path.
    assert key in [f["key"] for f in http.get("/flags").json()]
    assert evaluate(http, key, "dev") is True
    assert evaluate(http, key, "prod") is False
    assert evaluate(http, key, "prod", "acme") is False  # created as an "off" override

    # 2. Turn prod on for acme only; everyone else stays off.
    http.patch(f"/flags/{key}/environments/prod", json={"enabled": True, "tenants": ["acme"]})
    assert evaluate(http, key, "prod", "acme") is True
    assert evaluate(http, key, "prod", "globex") is False

    # 3. Turn prod on for everyone, but switch acme off. The override still wins.
    http.patch(f"/flags/{key}/environments/prod", json={"enabled": True})
    http.patch(f"/flags/{key}/environments/prod", json={"enabled": False, "tenants": ["acme"]})
    assert evaluate(http, key, "prod", "acme") is False
    assert evaluate(http, key, "prod", "globex") is True

    # 4. Remove the override: acme falls back to the environment value.
    assert http.delete(f"/flags/{key}/environments/prod/tenants/acme").status_code == 204
    assert evaluate(http, key, "prod", "acme") is True  # back to the environment value

    # 5. Delete: gone from evaluation and from the list.
    assert http.delete(f"/flags/{key}").status_code == 204
    assert http.get(f"/flags/{key}/evaluate", params={"env": "prod"}).status_code == 404
    assert key not in [f["key"] for f in http.get("/flags").json()]


def test_every_change_is_audited_with_the_acting_user(http, key):
    http.post("/flags", json={"key": key})
    http.patch(
        f"/flags/{key}/environments/staging",
        json={"enabled": True},
        headers={"X-User-Name": "J%C3%BCrgen"},  # how the UI sends non-ASCII names
    )
    http.get(f"/flags/{key}/evaluate", params={"env": "staging"})  # reads are not audited
    http.delete(f"/flags/{key}", headers={"X-User-Name": "bob"})

    entries = http.get("/audit", params={"flag_key": key}).json()
    assert [(e["actor"], e["action"], e["environment"]) for e in entries] == [
        ("bob", "deleted", None),
        ("Jürgen", "environment_updated", "staging"),
        ("alex", "created", None),
    ]


def test_errors_have_one_shape_over_the_wire(http, key):
    http.post("/flags", json={"key": key})

    duplicate = http.post("/flags", json={"key": key})
    missing = http.get("/flags/does-not-exist")
    invalid = http.post("/flags", json={"key": "has spaces"})

    assert (duplicate.status_code, missing.status_code, invalid.status_code) == (409, 404, 422)
    for response in (duplicate, missing, invalid):
        assert response.headers["content-type"] == "application/json"
        assert isinstance(response.json()["detail"], str)
    assert invalid.json()["errors"][0]["field"] == "body.key"


def test_cors_allows_the_local_dashboard(http):
    response = http.options(
        "/flags",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "PATCH",
            "Access-Control-Request-Headers": "x-user-name,content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
