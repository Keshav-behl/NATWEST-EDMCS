def _make_node_type_with_properties(client):
    application_id = client.post("/applications", json={"name": "COA"}).json()["id"]
    dimension_id = client.post(
        "/dimensions", json={"application_id": application_id, "name": "Account"}
    ).json()["id"]
    node_type_id = client.post(
        "/node-types", json={"dimension_id": dimension_id, "name": "GL Account"}
    ).json()["id"]

    client.post(
        "/properties",
        json={
            "node_type_id": node_type_id,
            "name": "account_code",
            "data_type": "string",
            "required": True,
            "unique_in_dimension": True,
            "regex": "^[0-9]{4}$",
        },
    )
    client.post(
        "/properties",
        json={
            "node_type_id": node_type_id,
            "name": "status",
            "data_type": "string",
            "allowed_values": ["active", "inactive"],
        },
    )
    return node_type_id


def test_create_node_missing_required_property_is_rejected(client):
    node_type_id = _make_node_type_with_properties(client)

    response = client.post(
        "/nodes",
        json={"node_type_id": node_type_id, "properties": {"status": "active"}},
    )
    assert response.status_code == 422
    assert any("account_code" in e for e in response.json()["detail"])


def test_create_valid_node(client):
    node_type_id = _make_node_type_with_properties(client)

    response = client.post(
        "/nodes",
        json={
            "node_type_id": node_type_id,
            "properties": {"account_code": "1001", "status": "active"},
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["properties"]["account_code"] == "1001"
    assert body["properties"]["status"] == "active"


def test_create_node_with_duplicate_unique_value_is_rejected(client):
    node_type_id = _make_node_type_with_properties(client)

    client.post(
        "/nodes",
        json={"node_type_id": node_type_id, "properties": {"account_code": "2002"}},
    )
    response = client.post(
        "/nodes",
        json={"node_type_id": node_type_id, "properties": {"account_code": "2002"}},
    )
    assert response.status_code == 422
    assert any("unique" in e for e in response.json()["detail"])


def test_create_node_with_bad_regex_value_is_rejected(client):
    node_type_id = _make_node_type_with_properties(client)

    response = client.post(
        "/nodes",
        json={"node_type_id": node_type_id, "properties": {"account_code": "abcd"}},
    )
    assert response.status_code == 422


def test_create_node_with_disallowed_value_is_rejected(client):
    node_type_id = _make_node_type_with_properties(client)

    response = client.post(
        "/nodes",
        json={
            "node_type_id": node_type_id,
            "properties": {"account_code": "3003", "status": "bogus"},
        },
    )
    assert response.status_code == 422


def test_patch_node_updates_property_and_revalidates(client):
    node_type_id = _make_node_type_with_properties(client)
    node_id = client.post(
        "/nodes",
        json={"node_type_id": node_type_id, "properties": {"account_code": "4004"}},
    ).json()["id"]

    response = client.patch(f"/nodes/{node_id}", json={"properties": {"status": "active"}})
    assert response.status_code == 200
    body = response.json()
    assert body["properties"]["status"] == "active"
    assert body["properties"]["account_code"] == "4004"

    response = client.patch(
        f"/nodes/{node_id}", json={"properties": {"account_code": "9999"}}
    )
    assert response.status_code == 200
    assert response.json()["properties"]["account_code"] == "9999"
