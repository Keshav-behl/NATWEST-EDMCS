import pytest


def _setup_viewpoint(client, stages=1):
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
    return {
        "application_id": application_id,
        "dimension_id": dimension_id,
        "node_type_id": node_type_id,
        "hierarchy_set_id": hierarchy_set_id,
        "node_set_id": node_set_id,
        "viewpoint_id": viewpoint_id,
    }


def _commit(client, viewpoint_id, items):
    request_id = client.post(
        "/requests", json={"viewpoint_id": viewpoint_id, "created_by": "steward@bank.com"}
    ).json()["id"]
    for item in items:
        client.post(f"/requests/{request_id}/items", json=item)
    submit = client.post(f"/requests/{request_id}/submit")
    assert submit.status_code == 200
    approve = client.post(
        f"/requests/{request_id}/approve", json={"user_id": "approver@bank.com"}
    )
    assert approve.status_code == 200
    assert approve.json()["status"] == "committed"
    return request_id


# --- Full lifecycle: committed update and move (exercises commit.py's update/move branch) ---


def test_committed_update_changes_property_value(client):
    ctx = _setup_viewpoint(client)
    root_id = client.post(
        "/nodes", json={"node_type_id": ctx["node_type_id"], "properties": {}}
    ).json()["id"]
    node_id = client.post(
        "/nodes",
        json={"node_type_id": ctx["node_type_id"], "properties": {"code": "0001"}},
    ).json()["id"]
    client.post(
        f"/hierarchy-sets/{ctx['hierarchy_set_id']}/edges",
        json={"parent_node_id": root_id, "child_node_id": node_id},
    )

    _commit(
        client,
        ctx["viewpoint_id"],
        [
            {
                "action": "update",
                "node_id": node_id,
                "field": "code",
                "old_value": "0001",
                "new_value": "0099",
            }
        ],
    )

    node = client.get(f"/nodes/{node_id}").json()
    assert node["properties"]["code"] == "0099"


def test_committed_move_changes_parent_edge(client):
    ctx = _setup_viewpoint(client)
    root_a = client.post(
        "/nodes", json={"node_type_id": ctx["node_type_id"], "properties": {}}
    ).json()["id"]
    root_b = client.post(
        "/nodes", json={"node_type_id": ctx["node_type_id"], "properties": {}}
    ).json()["id"]
    child = client.post(
        "/nodes", json={"node_type_id": ctx["node_type_id"], "properties": {}}
    ).json()["id"]
    client.post(
        f"/hierarchy-sets/{ctx['hierarchy_set_id']}/edges",
        json={"parent_node_id": root_a, "child_node_id": child},
    )

    _commit(
        client,
        ctx["viewpoint_id"],
        [{"action": "move", "node_id": child, "field": "_parent", "new_value": str(root_b)}],
    )

    node_set_id = client.post(
        "/node-sets",
        json={
            "hierarchy_set_id": ctx["hierarchy_set_id"],
            "root_node_id": root_b,
            "include_subtree": True,
        },
    ).json()["id"]
    viewpoint_id = client.post(
        "/viewpoints",
        json={
            "node_type_id": ctx["node_type_id"],
            "hierarchy_set_id": ctx["hierarchy_set_id"],
            "node_set_id": node_set_id,
            "name": "Root B branch",
        },
    ).json()["id"]
    tree = client.get(f"/viewpoints/{viewpoint_id}/tree").json()
    assert tree["roots"][0]["children"][0]["id"] == child


# --- 404/409 edge cases across routers ---


def test_application_duplicate_name_conflict(client):
    client.post("/applications", json={"name": "Dup App"})
    response = client.post("/applications", json={"name": "Dup App"})
    assert response.status_code == 409


def test_node_type_missing_dimension_404(client):
    response = client.post("/node-types", json={"dimension_id": 999999, "name": "X"})
    assert response.status_code == 404


def test_node_missing_node_type_404(client):
    response = client.post("/nodes", json={"node_type_id": 999999, "properties": {}})
    assert response.status_code == 404


def test_node_not_found_404(client):
    assert client.get("/nodes/999999").status_code == 404
    assert client.patch("/nodes/999999", json={"properties": {}}).status_code == 404


def test_hierarchy_set_missing_refs_404(client):
    application_id = client.post("/applications", json={"name": "App"}).json()["id"]
    dimension_id = client.post(
        "/dimensions", json={"application_id": application_id, "name": "Dim"}
    ).json()["id"]

    assert (
        client.post(
            "/hierarchy-sets",
            json={
                "dimension_id": 999999,
                "name": "X",
                "parent_node_type_id": 1,
                "child_node_type_id": 1,
            },
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/hierarchy-sets",
            json={
                "dimension_id": dimension_id,
                "name": "X",
                "parent_node_type_id": 999999,
                "child_node_type_id": 999999,
            },
        ).status_code
        == 404
    )


def test_hierarchy_edge_missing_refs_404(client):
    ctx = _setup_viewpoint(client)
    assert (
        client.post(
            "/hierarchy-sets/999999/edges", json={"parent_node_id": 1, "child_node_id": 2}
        ).status_code
        == 404
    )
    node_id = client.post(
        "/nodes", json={"node_type_id": ctx["node_type_id"], "properties": {}}
    ).json()["id"]
    assert (
        client.post(
            f"/hierarchy-sets/{ctx['hierarchy_set_id']}/edges",
            json={"parent_node_id": 999999, "child_node_id": node_id},
        ).status_code
        == 404
    )
    assert (
        client.delete(f"/hierarchy-sets/{ctx['hierarchy_set_id']}/edges/999999").status_code
        == 404
    )


def test_node_set_and_viewpoint_missing_refs_404(client):
    ctx = _setup_viewpoint(client)
    assert client.post("/node-sets", json={"hierarchy_set_id": 999999}).status_code == 404
    assert (
        client.post(
            "/node-sets", json={"hierarchy_set_id": ctx["hierarchy_set_id"], "root_node_id": 999999}
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/viewpoints",
            json={
                "node_type_id": 999999,
                "hierarchy_set_id": ctx["hierarchy_set_id"],
                "node_set_id": ctx["node_set_id"],
                "name": "X",
            },
        ).status_code
        == 404
    )
    assert client.get("/viewpoints/999999/tree").status_code == 404


def test_approval_policy_duplicate_conflict(client):
    ctx = _setup_viewpoint(client)
    response = client.post(
        "/approval-policies", json={"node_type_id": ctx["node_type_id"], "stages": 2}
    )
    assert response.status_code == 409


def test_approval_policy_missing_node_type_404(client):
    response = client.post("/approval-policies", json={"node_type_id": 999999, "stages": 1})
    assert response.status_code == 404


def test_user_role_missing_application_404(client):
    response = client.post(
        "/user-roles",
        json={"user_id": "x@bank.com", "role_name": "viewer", "scope_application_id": 999999},
    )
    assert response.status_code == 404


def test_request_not_found_variants_404(client):
    assert client.get("/requests/999999").status_code == 404
    assert client.post("/requests/999999/items", json={"action": "add"}).status_code == 404
    assert client.get("/requests/999999/items").status_code == 404
    assert client.post("/requests/999999/validate").status_code == 404
    assert client.post("/requests/999999/submit").status_code == 404
    assert (
        client.post("/requests/999999/approve", json={"user_id": "x"}).status_code == 404
    )
    assert client.post("/requests/999999/reject", json={"user_id": "x"}).status_code == 404


def test_request_create_missing_viewpoint_404(client):
    response = client.post(
        "/requests", json={"viewpoint_id": 999999, "created_by": "steward@bank.com"}
    )
    assert response.status_code == 404


def test_approve_reject_non_submitted_request_conflict(client):
    ctx = _setup_viewpoint(client)
    request_id = client.post(
        "/requests", json={"viewpoint_id": ctx["viewpoint_id"], "created_by": "steward@bank.com"}
    ).json()["id"]

    assert (
        client.post(f"/requests/{request_id}/approve", json={"user_id": "x"}).status_code
        == 409
    )
    assert (
        client.post(f"/requests/{request_id}/reject", json={"user_id": "x"}).status_code
        == 409
    )
