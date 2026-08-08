def _make_dimension(client):
    app_response = client.post("/applications", json={"name": "COA"})
    application_id = app_response.json()["id"]
    dim_response = client.post(
        "/dimensions", json={"application_id": application_id, "name": "Account"}
    )
    return dim_response.json()["id"]


def test_create_node_type_with_multiple_property_shapes(client):
    dimension_id = _make_dimension(client)

    nt_response = client.post(
        "/node-types", json={"dimension_id": dimension_id, "name": "GL Account"}
    )
    assert nt_response.status_code == 201
    node_type_id = nt_response.json()["id"]

    required_prop = client.post(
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
    assert required_prop.status_code == 201

    allowed_values_prop = client.post(
        "/properties",
        json={
            "node_type_id": node_type_id,
            "name": "status",
            "data_type": "string",
            "allowed_values": ["active", "inactive"],
        },
    )
    assert allowed_values_prop.status_code == 201

    optional_prop = client.post(
        "/properties",
        json={
            "node_type_id": node_type_id,
            "name": "notes",
            "data_type": "string",
        },
    )
    assert optional_prop.status_code == 201

    response = client.get("/properties")
    names = [p["name"] for p in response.json()]
    assert {"account_code", "status", "notes"}.issubset(set(names))

    response = client.get("/node-types")
    assert any(nt["id"] == node_type_id for nt in response.json())


def test_create_property_with_missing_node_type_fails(client):
    response = client.post(
        "/properties",
        json={"node_type_id": 999999, "name": "x", "data_type": "string"},
    )
    assert response.status_code == 404


def test_create_property_with_invalid_regex_fails(client):
    dimension_id = _make_dimension(client)
    node_type_id = client.post(
        "/node-types", json={"dimension_id": dimension_id, "name": "Cost Center"}
    ).json()["id"]

    response = client.post(
        "/properties",
        json={
            "node_type_id": node_type_id,
            "name": "bad_regex",
            "data_type": "string",
            "regex": "[unclosed",
        },
    )
    assert response.status_code == 400
