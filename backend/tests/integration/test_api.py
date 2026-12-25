"""HTTP contract: status codes, response shapes, validation and error format."""

import pytest


def create(client, key="new-checkout", **body):
    return client.post("/flags", json={"key": key, **body})


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_create_returns_201_and_full_flag(client):
    response = create(client, environments={"dev": {"enabled": True, "tenants": ["acme"]}})

    assert response.status_code == 201
    assert response.json() == {
        "key": "new-checkout",
        "environments": {
            "dev": {"enabled": False, "tenant_overrides": {"acme": True}},
            "staging": {"enabled": False, "tenant_overrides": {}},
            "prod": {"enabled": False, "tenant_overrides": {}},
        },
    }


def test_duplicate_key_returns_409(client):
    create(client)
    response = create(client)
    assert response.status_code == 409
    assert response.json() == {"detail": "Flag 'new-checkout' already exists"}


@pytest.mark.parametrize(
    "body",
    [
        {"key": "Has Spaces"},
        {"key": "-leading-dash"},
        {"key": ""},
        {"key": "x" * 65},
        {"key": "ok", "environments": {"qa": {"enabled": True}}},  # unknown env
        {"key": "ok", "environments": {"dev": {"enabled": True, "tenants": ["bad id"]}}},
        {"key": "ok", "description": "not a field anymore"},
        {"key": "ok", "enabld": True},  # unknown field
    ],
)
def test_invalid_create_returns_422_with_consistent_shape(client, body):
    response = client.post("/flags", json=body)

    assert response.status_code == 422
    data = response.json()
    assert isinstance(data["detail"], str)
    assert data["errors"] and {"field", "message"} <= data["errors"][0].keys()


def test_tenants_are_deduplicated(client):
    create(client)
    response = client.patch(
        "/flags/new-checkout/environments/prod", json={"enabled": True, "tenants": ["a", "a", "b"]}
    )
    assert response.json()["environments"]["prod"]["tenant_overrides"] == {"a": True, "b": True}


def test_get_missing_flag_returns_404(client):
    response = client.get("/flags/missing")
    assert response.status_code == 404
    assert response.json() == {"detail": "Flag 'missing' not found"}


def test_list_filters(client):
    create(client, "checkout", environments={"prod": {"enabled": True, "tenants": ["acme"]}})
    create(client, "dark-mode")

    assert [f["key"] for f in client.get("/flags").json()] == ["checkout", "dark-mode"]
    assert [f["key"] for f in client.get("/flags?tenant_id=acme").json()] == ["checkout"]
    assert client.get("/flags?tenant_id=acme&env=dev").json() == []

    only_prod = client.get("/flags?env=prod").json()
    assert all(list(f["environments"]) == ["prod"] for f in only_prod)


def test_uppercase_keys_are_allowed_and_case_sensitive(client):
    assert create(client, "L").status_code == 201
    assert create(client, "New-Checkout").status_code == 201
    assert create(client, "l").status_code == 201  # different key from "L"
    assert client.get("/flags/L").status_code == 200
    assert [f["key"] for f in client.get("/flags").json()] == ["L", "New-Checkout", "l"]


def test_evaluate_end_to_end(client):
    create(client, environments={"prod": {"enabled": True}})
    client.patch(
        "/flags/new-checkout/environments/prod", json={"enabled": False, "tenants": ["acme"]}
    )

    response = client.get("/flags/new-checkout/evaluate?env=prod")
    assert (response.status_code, response.json()) == (200, True)  # a bare boolean
    assert client.get("/flags/new-checkout/evaluate?env=prod&tenant_id=acme").json() is False
    assert client.get("/flags/new-checkout/evaluate?env=prod&tenant_id=other").json() is True


@pytest.mark.parametrize(
    ("url", "status"),
    [
        ("/flags/new-checkout/evaluate", 422),  # env is required
        ("/flags/new-checkout/evaluate?env=qa", 422),  # unknown env
        ("/flags/new-checkout/evaluate?env=prod&tenant_id=bad%20id", 422),  # invalid tenant ID
        ("/flags/bad%20key/evaluate?env=prod", 422),  # invalid key
        ("/flags/missing/evaluate?env=prod", 404),  # unknown flag
    ],
)
def test_evaluate_errors(client, url, status):
    create(client)
    response = client.get(url)
    assert response.status_code == status
    assert isinstance(response.json()["detail"], str)


def test_remove_override_and_delete_return_204(client):
    create(client, environments={"prod": {"enabled": True, "tenants": ["acme"]}})

    assert client.delete("/flags/new-checkout/environments/prod/tenants/acme").status_code == 204
    assert client.delete("/flags/new-checkout/environments/prod/tenants/acme").status_code == 404
    assert client.delete("/flags/new-checkout").status_code == 204
    assert client.get("/flags/new-checkout/evaluate?env=prod").status_code == 404


def test_audit_records_actor_and_supports_filter_and_limit(client):
    create(client, "a")
    create(client, "b")
    client.patch(
        "/flags/a/environments/dev",
        json={"enabled": True, "tenants": ["acme"]},
        headers={"X-User-Name": "J%C3%BCrgen"},  # URI-encoded non-ASCII name
    )

    entries = client.get("/audit").json()
    assert [(e["actor"], e["action"], e["flag_key"]) for e in entries] == [
        ("Jürgen", "environment_updated", "a"),
        ("alex", "created", "b"),
        ("alex", "created", "a"),
    ]
    assert entries[0]["tenants"] == ["acme"] and entries[0]["enabled"] is True
    assert len(client.get("/audit?limit=1").json()) == 1
    assert [e["flag_key"] for e in client.get("/audit?flag_key=b").json()] == ["b"]


def test_missing_user_header_uses_default_actor(client):
    client.post("/flags", json={"key": "f"}, headers={"X-User-Name": ""})
    assert client.get("/audit").json()[0]["actor"] == "demo-user"


def test_apps_are_isolated(client):
    from fastapi.testclient import TestClient

    from app.main import create_app

    create(client)
    assert TestClient(create_app()).get("/flags").json() == []


def test_unexpected_error_returns_json_500_that_the_dashboard_can_read(client, monkeypatch, caplog):
    def boom(**_):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(client.app.state.flag_service, "list_flags", boom)
    response = client.get("/flags", headers={"Origin": "http://localhost:5173"})

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}  # no internals leaked
    assert "secret internal detail" in caplog.text  # but the full error is in the server log
    # Without this header the browser hides the response, and the UI reports "cannot reach backend".
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


@pytest.mark.parametrize("value", ["yes", "off", 1, 0, None])
def test_enabled_accepts_only_true_or_false(client, value):
    create(client)
    response = client.patch("/flags/new-checkout/environments/dev", json={"enabled": value})
    assert response.status_code == 422


def test_user_name_is_not_written_to_the_logs(client, caplog):
    caplog.set_level("DEBUG", logger="app")
    client.post("/flags", json={"key": "f"}, headers={"X-User-Name": "dana%0AINFO fake line"})
    client.post("/flags", json={"key": "f"}, headers={"X-User-Name": "dana%0AINFO fake line"})

    assert len(caplog.records) == 2  # created, then rejected
    assert "dana" not in caplog.text
    assert client.get("/audit").json()[0]["actor"].startswith("dana")  # still in the audit log
