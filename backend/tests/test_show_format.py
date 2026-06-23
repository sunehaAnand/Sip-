def _payload(**overrides) -> dict:
    data = {
        "name": "Panel Discussion",
        "purpose": "Multi-guest debate on a current topic",
        "format_type": "panel_discussion",
        "ideal_duration_min": 20,
        "ideal_duration_max": 35,
        "guest_count_min": 3,
        "guest_count_max": 5,
        "best_for": "Controversial topics needing multiple viewpoints",
        "segments": [
            {"name": "Intro", "duration_min": 2, "description": "Host sets up the topic"},
            {"name": "Discussion", "duration_min": 25, "description": "Main panel debate"},
            {"name": "Wrap-up", "duration_min": 3, "description": "Closing remarks"},
        ],
    }
    data.update(overrides)
    return data


def test_create_show_format_starts_at_version_one(client) -> None:
    resp = client.post("/api/v1/show-formats", json=_payload())
    assert resp.status_code == 201
    body = resp.json()
    assert body["version"] == 1
    assert body["supersedes_id"] is None
    assert body["active"] is True
    assert len(body["segments"]) == 3


def test_update_creates_new_version_and_deactivates_old(client) -> None:
    create_resp = client.post("/api/v1/show-formats", json=_payload())
    original_id = create_resp.json()["id"]

    patch_resp = client.patch(
        f"/api/v1/show-formats/{original_id}", json={"ideal_duration_max": 40}
    )
    assert patch_resp.status_code == 200
    new_version = patch_resp.json()
    assert new_version["version"] == 2
    assert new_version["supersedes_id"] == original_id
    assert new_version["active"] is True
    assert new_version["ideal_duration_max"] == 40
    # unset fields carried over from the previous version, not wiped
    assert new_version["name"] == "Panel Discussion"

    old_resp = client.get(f"/api/v1/show-formats/{original_id}")
    assert old_resp.json()["active"] is False


def test_version_history_returns_full_chain_oldest_first(client) -> None:
    create_resp = client.post("/api/v1/show-formats", json=_payload(name="Interview"))
    v1_id = create_resp.json()["id"]

    v2_resp = client.patch(f"/api/v1/show-formats/{v1_id}", json={"guest_count_max": 6})
    v2_id = v2_resp.json()["id"]

    v3_resp = client.patch(f"/api/v1/show-formats/{v2_id}", json={"guest_count_max": 7})
    v3_id = v3_resp.json()["id"]

    history_resp = client.get(f"/api/v1/show-formats/{v1_id}/history")
    assert history_resp.status_code == 200
    history = history_resp.json()
    assert [h["id"] for h in history] == [v1_id, v2_id, v3_id]
    assert [h["version"] for h in history] == [1, 2, 3]

    # history is reachable from any version in the chain, not just the root
    history_from_v3 = client.get(f"/api/v1/show-formats/{v3_id}/history").json()
    assert [h["id"] for h in history_from_v3] == [v1_id, v2_id, v3_id]


def test_list_show_formats_excludes_superseded_and_inactive(client) -> None:
    create_resp = client.post("/api/v1/show-formats", json=_payload(name="Explainer"))
    v1_id = create_resp.json()["id"]
    client.patch(f"/api/v1/show-formats/{v1_id}", json={"guest_count_max": 1})

    deactivated_resp = client.post("/api/v1/show-formats", json=_payload(name="Retired Format"))
    deactivated_id = deactivated_resp.json()["id"]
    client.delete(f"/api/v1/show-formats/{deactivated_id}")

    list_resp = client.get("/api/v1/show-formats")
    names = [f["name"] for f in list_resp.json()]
    assert "Explainer" in names  # v1 was superseded but v2 (active) should appear
    assert "Retired Format" not in names

    list_all_resp = client.get("/api/v1/show-formats", params={"active_only": False})
    all_names = [f["name"] for f in list_all_resp.json()]
    assert "Retired Format" in all_names


def test_deactivate_show_format(client) -> None:
    create_resp = client.post("/api/v1/show-formats", json=_payload())
    format_id = create_resp.json()["id"]

    delete_resp = client.delete(f"/api/v1/show-formats/{format_id}")
    assert delete_resp.status_code == 204

    get_resp = client.get(f"/api/v1/show-formats/{format_id}")
    assert get_resp.json()["active"] is False


def test_missing_show_format_returns_404(client) -> None:
    missing_id = "00000000-0000-0000-0000-000000000000"
    assert client.get(f"/api/v1/show-formats/{missing_id}").status_code == 404
    assert client.patch(f"/api/v1/show-formats/{missing_id}", json={}).status_code == 404
    assert client.delete(f"/api/v1/show-formats/{missing_id}").status_code == 404
    assert client.get(f"/api/v1/show-formats/{missing_id}/history").status_code == 404
