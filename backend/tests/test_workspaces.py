from fastapi.testclient import TestClient


def test_create_and_list_workspaces(client: TestClient) -> None:
    create_resp = client.post(
        "/api/v1/workspaces",
        json={
            "name": "RouteWise Backend",
            "description": "Shared architectural context for RouteWise.",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["id"] == 1
    assert created["name"] == "RouteWise Backend"
    assert created["description"] == "Shared architectural context for RouteWise."

    list_resp = client.get("/api/v1/workspaces")
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) == 1
    assert items[0]["name"] == "RouteWise Backend"


def test_create_workspace_rejects_duplicate_name_case_insensitive(client: TestClient) -> None:
    first = client.post("/api/v1/workspaces", json={"name": "Interview Prep"})
    assert first.status_code == 201

    duplicate = client.post("/api/v1/workspaces", json={"name": "interview prep"})
    assert duplicate.status_code == 409
    assert "already exists" in duplicate.json()["detail"]


def test_create_workspace_validates_short_or_blank_name(client: TestClient) -> None:
    response = client.post("/api/v1/workspaces", json={"name": "   "})
    assert response.status_code == 422


def test_get_update_and_delete_workspace(client: TestClient) -> None:
    created = client.post(
        "/api/v1/workspaces",
        json={"name": "Tolongin App", "description": "Initial description"},
    ).json()
    workspace_id = created["id"]

    get_resp = client.get(f"/api/v1/workspaces/{workspace_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["name"] == "Tolongin App"

    patch_resp = client.patch(
        f"/api/v1/workspaces/{workspace_id}",
        json={"name": "Tolongin Platform", "description": "Updated scope"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["name"] == "Tolongin Platform"
    assert patch_resp.json()["description"] == "Updated scope"

    delete_resp = client.delete(f"/api/v1/workspaces/{workspace_id}")
    assert delete_resp.status_code == 204

    not_found_resp = client.get(f"/api/v1/workspaces/{workspace_id}")
    assert not_found_resp.status_code == 404
