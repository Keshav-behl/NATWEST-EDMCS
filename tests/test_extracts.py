def _setup_and_commit(client, field, value, stages=1):
    application_id = client.post("/applications", json={"name": "Cost Center App"}).json()[
        "id"
    ]
    dimension_id = client.post(
        "/dimensions", json={"application_id": application_id, "name": "Cost Center"}
    ).json()["id"]
    node_type_id = client.post(
        "/node-types", json={"dimension_id": dimension_id, "name": "Cost Center"}
    ).json()["id"]
    client.post(
        "/properties",
        json={"node_type_id": node_type_id, "name": "code", "data_type": "string"},
    )
    hierarchy_set_id = client.post(
        "/hierarchy-sets",
        json={
            "dimension_id": dimension_id,
            "name": "Org Structure",
            "parent_node_type_id": node_type_id,
            "child_node_type_id": node_type_id,
        },
    ).json()["id"]
    root_id = client.post(
        "/nodes", json={"node_type_id": node_type_id, "properties": {}}
    ).json()["id"]
    node_set_id = client.post(
        "/node-sets", json={"hierarchy_set_id": hierarchy_set_id}
    ).json()["id"]
    viewpoint_id = client.post(
        "/viewpoints",
        json={
            "node_type_id": node_type_id,
            "hierarchy_set_id": hierarchy_set_id,
            "node_set_id": node_set_id,
            "name": "Org view",
        },
    ).json()["id"]
    client.post("/approval-policies", json={"node_type_id": node_type_id, "stages": stages})
    client.post("/user-roles", json={"user_id": "approver@bank.com", "role_name": "approver"})

    def _commit(items):
        request_id = client.post(
            "/requests",
            json={"viewpoint_id": viewpoint_id, "created_by": "steward@bank.com"},
        ).json()["id"]
        for item in items:
            client.post(f"/requests/{request_id}/items", json=item)
        client.post(f"/requests/{request_id}/submit")
        response = client.post(
            f"/requests/{request_id}/approve", json={"user_id": "approver@bank.com"}
        )
        assert response.json()["status"] == "committed"
        return request_id

    _commit(
        [
            {"action": "add", "field": "_parent", "new_value": str(root_id)},
            {"action": "add", "field": field, "new_value": value},
        ]
    )

    return {"root_id": root_id, "node_type_id": node_type_id, "commit": _commit}


def test_full_extract_contains_committed_nodes_and_edges(client):
    ctx = _setup_and_commit(client, "code", "1001")

    response = client.get("/extracts/full")
    assert response.status_code == 200
    body = response.json()
    node_ids = {n["id"] for n in body["nodes"]}
    assert ctx["root_id"] in node_ids
    assert len(body["edges"]) >= 1


def test_incremental_extract_after_single_change_returns_exactly_that_change(client):
    ctx = _setup_and_commit(client, "code", "1001")

    audit_rows = client.get("/audit-log").json()
    since = audit_rows[-1]["timestamp"]

    new_node_id = next(r["node_id"] for r in audit_rows if r["field"] == "code")

    ctx["commit"](
        [
            {
                "action": "update",
                "node_id": new_node_id,
                "field": "code",
                "old_value": "1001",
                "new_value": "9999",
            }
        ]
    )

    response = client.get("/extracts/incremental", params={"since": since})
    assert response.status_code == 200
    body = response.json()

    assert len(body["nodes"]) == 1
    assert body["nodes"][0]["id"] == new_node_id
    assert body["nodes"][0]["properties"]["code"] == "9999"
    assert body["edges"] == []
    assert body["deleted_node_ids"] == []


def test_incremental_extract_reflects_deletion(client):
    ctx = _setup_and_commit(client, "code", "2002")

    audit_rows = client.get("/audit-log").json()
    since = audit_rows[-1]["timestamp"]
    deleted_id = next(r["node_id"] for r in audit_rows if r["field"] == "code")

    ctx["commit"]([{"action": "delete", "node_id": deleted_id}])

    response = client.get("/extracts/incremental", params={"since": since})
    body = response.json()
    assert body["deleted_node_ids"] == [deleted_id]
    assert all(n["id"] != deleted_id for n in body["nodes"])
