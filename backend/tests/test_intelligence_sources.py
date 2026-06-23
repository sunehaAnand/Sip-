def test_create_list_get_update_delete_source(client) -> None:
    payload = {
        "name": "Test RSS Feed",
        "type": "rss",
        "url": "https://example.com/feed.xml",
        "language": "en",
        "region": "national",
        "reliability_grade": "A",
        "active": True,
    }

    create_resp = client.post("/api/v1/intelligence-sources", json=payload)
    assert create_resp.status_code == 201
    created = create_resp.json()
    source_id = created["id"]
    assert created["name"] == payload["name"]
    assert created["type"] == "rss"

    list_resp = client.get("/api/v1/intelligence-sources")
    assert list_resp.status_code == 200
    assert any(s["id"] == source_id for s in list_resp.json())

    get_resp = client.get(f"/api/v1/intelligence-sources/{source_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == source_id

    patch_resp = client.patch(
        f"/api/v1/intelligence-sources/{source_id}", json={"active": False}
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["active"] is False

    delete_resp = client.delete(f"/api/v1/intelligence-sources/{source_id}")
    assert delete_resp.status_code == 204

    get_after_delete = client.get(f"/api/v1/intelligence-sources/{source_id}")
    assert get_after_delete.status_code == 404


def test_get_missing_source_returns_404(client) -> None:
    resp = client.get("/api/v1/intelligence-sources/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404
