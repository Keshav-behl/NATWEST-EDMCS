def _setup_viewpoint(client):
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
        json={
            "node_type_id": node_type_id,
            "name": "code",
            "data_type": "string",
            "required": True,
            "regex": "^[0-9]{4}$",
        },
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
        "/nodes", json={"node_type_id": node_type_id, "properties": {"code": "0001"}}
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
    return {"viewpoint_id": viewpoint_id, "root_id": root_id}


def test_full_request_lifecycle_draft_to_submit(client):
    ctx = _setup_viewpoint(client)

    create_response = client.post(
        "/requests", json={"viewpoint_id": ctx["viewpoint_id"], "created_by": "steward@bank.com"}
    )
    assert create_response.status_code == 201
    request_id = create_response.json()["id"]
    assert create_response.json()["status"] == "draft"

    # add an item missing the required "code" property -> parent placement only
    item_response = client.post(
        f"/requests/{request_id}/items",
        json={"action": "add", "field": "_parent", "new_value": str(ctx["root_id"])},
    )
    assert item_response.status_code == 201

    fail_response = client.post(f"/requests/{request_id}/validate")
    assert fail_response.status_code == 200
    assert fail_response.json()["valid"] is False
    assert any("code" in e for e in fail_response.json()["errors"])

    # fix: add the missing required property
    client.post(
        f"/requests/{request_id}/items",
        json={"action": "add", "field": "code", "new_value": "1002"},
    )

    pass_response = client.post(f"/requests/{request_id}/validate")
    assert pass_response.status_code == 200
    assert pass_response.json()["valid"] is True

    submit_response = client.post(f"/requests/{request_id}/submit")
    assert submit_response.status_code == 200
    assert submit_response.json()["status"] == "submitted"


def test_submit_fails_when_invalid(client):
    ctx = _setup_viewpoint(client)
    request_id = client.post(
        "/requests", json={"viewpoint_id": ctx["viewpoint_id"], "created_by": "steward@bank.com"}
    ).json()["id"]

    client.post(
        f"/requests/{request_id}/items",
        json={"action": "add", "field": "_parent", "new_value": str(ctx["root_id"])},
    )

    submit_response = client.post(f"/requests/{request_id}/submit")
    assert submit_response.status_code == 422


def test_cannot_add_items_to_non_draft_request(client):
    ctx = _setup_viewpoint(client)
    request_id = client.post(
        "/requests", json={"viewpoint_id": ctx["viewpoint_id"], "created_by": "steward@bank.com"}
    ).json()["id"]

    client.post(
        f"/requests/{request_id}/items",
        json={"action": "add", "field": "_parent", "new_value": str(ctx["root_id"])},
    )
    client.post(
        f"/requests/{request_id}/items",
        json={"action": "add", "field": "code", "new_value": "1003"},
    )
    client.post(f"/requests/{request_id}/submit")

    response = client.post(
        f"/requests/{request_id}/items",
        json={"action": "add", "field": "code", "new_value": "1004"},
    )
    assert response.status_code == 409


def test_update_existing_node_via_request(client):
    ctx = _setup_viewpoint(client)
    request_id = client.post(
        "/requests", json={"viewpoint_id": ctx["viewpoint_id"], "created_by": "steward@bank.com"}
    ).json()["id"]

    client.post(
        f"/requests/{request_id}/items",
        json={
            "action": "update",
            "node_id": ctx["root_id"],
            "field": "code",
            "old_value": "0001",
            "new_value": "0009",
        },
    )

    response = client.post(f"/requests/{request_id}/validate")
    assert response.json()["valid"] is True

    submit_response = client.post(f"/requests/{request_id}/submit")
    assert submit_response.status_code == 200
