def _setup(client, max_depth=None):
    application_id = client.post("/applications", json={"name": "Cost Center App"}).json()[
        "id"
    ]
    dimension_id = client.post(
        "/dimensions", json={"application_id": application_id, "name": "Cost Center"}
    ).json()["id"]
    node_type_id = client.post(
        "/node-types", json={"dimension_id": dimension_id, "name": "Cost Center"}
    ).json()["id"]
    hs_payload = {
        "dimension_id": dimension_id,
        "name": "Org Structure",
        "parent_node_type_id": node_type_id,
        "child_node_type_id": node_type_id,
    }
    if max_depth is not None:
        hs_payload["max_depth"] = max_depth
    hierarchy_set_id = client.post("/hierarchy-sets", json=hs_payload).json()["id"]

    return {"dimension_id": dimension_id, "node_type_id": node_type_id, "hierarchy_set_id": hierarchy_set_id}


def _make_node(client, node_type_id, properties=None, active=True):
    return client.post(
        "/nodes",
        json={"node_type_id": node_type_id, "properties": properties or {}, "active": active},
    ).json()["id"]


def _link(client, hierarchy_set_id, parent_id, child_id):
    resp = client.post(
        f"/hierarchy-sets/{hierarchy_set_id}/edges",
        json={"parent_node_id": parent_id, "child_node_id": child_id},
    )
    assert resp.status_code == 201


def _validate(client, **kwargs):
    payload = {"action": "add", "properties": {}, **kwargs}
    return client.post("/validate", json=payload)


# --- Rule 1: Required property present ---


def test_required_property_passing(client):
    ctx = _setup(client)
    client.post(
        "/properties",
        json={"node_type_id": ctx["node_type_id"], "name": "code", "data_type": "string", "required": True},
    )
    response = _validate(client, node_type_id=ctx["node_type_id"], properties={"code": "1001"})
    assert response.json()["valid"] is True


def test_required_property_failing(client):
    ctx = _setup(client)
    client.post(
        "/properties",
        json={"node_type_id": ctx["node_type_id"], "name": "code", "data_type": "string", "required": True},
    )
    response = _validate(client, node_type_id=ctx["node_type_id"], properties={})
    body = response.json()
    assert body["valid"] is False
    assert any("required" in e for e in body["errors"])


# --- Rule 2: Regex format match ---


def test_regex_format_passing(client):
    ctx = _setup(client)
    client.post(
        "/properties",
        json={"node_type_id": ctx["node_type_id"], "name": "code", "data_type": "string", "regex": "^[0-9]{4}$"},
    )
    response = _validate(client, node_type_id=ctx["node_type_id"], properties={"code": "1234"})
    assert response.json()["valid"] is True


def test_regex_format_failing(client):
    ctx = _setup(client)
    client.post(
        "/properties",
        json={"node_type_id": ctx["node_type_id"], "name": "code", "data_type": "string", "regex": "^[0-9]{4}$"},
    )
    response = _validate(client, node_type_id=ctx["node_type_id"], properties={"code": "abcd"})
    body = response.json()
    assert body["valid"] is False
    assert any("format" in e for e in body["errors"])


# --- Rule 3: Unique-in-dimension ---


def test_unique_in_dimension_passing(client):
    ctx = _setup(client)
    client.post(
        "/properties",
        json={
            "node_type_id": ctx["node_type_id"],
            "name": "code",
            "data_type": "string",
            "unique_in_dimension": True,
        },
    )
    response = _validate(client, node_type_id=ctx["node_type_id"], properties={"code": "9999"})
    assert response.json()["valid"] is True


def test_unique_in_dimension_failing(client):
    ctx = _setup(client)
    client.post(
        "/properties",
        json={
            "node_type_id": ctx["node_type_id"],
            "name": "code",
            "data_type": "string",
            "unique_in_dimension": True,
        },
    )
    _make_node(client, ctx["node_type_id"], properties={"code": "5555"})
    response = _validate(client, node_type_id=ctx["node_type_id"], properties={"code": "5555"})
    body = response.json()
    assert body["valid"] is False
    assert any("unique" in e for e in body["errors"])


# --- Rule 4: Allowed-values membership ---


def test_allowed_values_passing(client):
    ctx = _setup(client)
    client.post(
        "/properties",
        json={
            "node_type_id": ctx["node_type_id"],
            "name": "status",
            "data_type": "string",
            "allowed_values": ["active", "inactive"],
        },
    )
    response = _validate(client, node_type_id=ctx["node_type_id"], properties={"status": "active"})
    assert response.json()["valid"] is True


def test_allowed_values_failing(client):
    ctx = _setup(client)
    client.post(
        "/properties",
        json={
            "node_type_id": ctx["node_type_id"],
            "name": "status",
            "data_type": "string",
            "allowed_values": ["active", "inactive"],
        },
    )
    response = _validate(client, node_type_id=ctx["node_type_id"], properties={"status": "bogus"})
    body = response.json()
    assert body["valid"] is False
    assert any("allowed value" in e for e in body["errors"])


# --- Rule 5: Leaf-only flag ---


def test_leaf_only_passing(client):
    ctx = _setup(client)
    client.post(
        "/properties",
        json={
            "node_type_id": ctx["node_type_id"],
            "name": "gl_posting_allowed",
            "data_type": "boolean",
            "leaf_only": True,
        },
    )
    leaf = _make_node(client, ctx["node_type_id"])
    response = _validate(
        client,
        action="update",
        node_id=leaf,
        node_type_id=ctx["node_type_id"],
        hierarchy_set_id=ctx["hierarchy_set_id"],
        properties={"gl_posting_allowed": "true"},
    )
    assert response.json()["valid"] is True


def test_leaf_only_failing(client):
    ctx = _setup(client)
    client.post(
        "/properties",
        json={
            "node_type_id": ctx["node_type_id"],
            "name": "gl_posting_allowed",
            "data_type": "boolean",
            "leaf_only": True,
        },
    )
    parent = _make_node(client, ctx["node_type_id"])
    child = _make_node(client, ctx["node_type_id"])
    _link(client, ctx["hierarchy_set_id"], parent, child)

    response = _validate(
        client,
        action="update",
        node_id=parent,
        node_type_id=ctx["node_type_id"],
        hierarchy_set_id=ctx["hierarchy_set_id"],
        properties={"gl_posting_allowed": "true"},
    )
    body = response.json()
    assert body["valid"] is False
    assert any("leaf" in e for e in body["errors"])


# --- Rule 6: Inactive nodes cannot gain new children ---


def test_inactive_no_new_children_passing(client):
    ctx = _setup(client)
    active_parent = _make_node(client, ctx["node_type_id"], active=True)
    response = _validate(
        client,
        action="add",
        node_type_id=ctx["node_type_id"],
        hierarchy_set_id=ctx["hierarchy_set_id"],
        parent_node_id=active_parent,
        properties={},
    )
    assert response.json()["valid"] is True


def test_inactive_no_new_children_failing(client):
    ctx = _setup(client)
    inactive_parent = _make_node(client, ctx["node_type_id"], active=False)
    response = _validate(
        client,
        action="add",
        node_type_id=ctx["node_type_id"],
        hierarchy_set_id=ctx["hierarchy_set_id"],
        parent_node_id=inactive_parent,
        properties={},
    )
    body = response.json()
    assert body["valid"] is False
    assert any("Inactive" in e for e in body["errors"])


# --- Rule 7: Max hierarchy depth ---


def test_max_depth_passing(client):
    ctx = _setup(client, max_depth=3)
    root = _make_node(client, ctx["node_type_id"])
    response = _validate(
        client,
        action="add",
        node_type_id=ctx["node_type_id"],
        hierarchy_set_id=ctx["hierarchy_set_id"],
        parent_node_id=root,
        properties={},
    )
    assert response.json()["valid"] is True


def test_max_depth_failing(client):
    ctx = _setup(client, max_depth=2)
    root = _make_node(client, ctx["node_type_id"])
    child = _make_node(client, ctx["node_type_id"])
    _link(client, ctx["hierarchy_set_id"], root, child)

    response = _validate(
        client,
        action="add",
        node_type_id=ctx["node_type_id"],
        hierarchy_set_id=ctx["hierarchy_set_id"],
        parent_node_id=child,
        properties={},
    )
    body = response.json()
    assert body["valid"] is False
    assert any("depth" in e for e in body["errors"])


# --- Rule 8: No duplicate sibling names ---


def test_no_duplicate_sibling_names_passing(client):
    ctx = _setup(client)
    client.post(
        "/properties", json={"node_type_id": ctx["node_type_id"], "name": "name", "data_type": "string"}
    )
    parent = _make_node(client, ctx["node_type_id"])
    sibling = _make_node(client, ctx["node_type_id"], properties={"name": "Branch Ops"})
    _link(client, ctx["hierarchy_set_id"], parent, sibling)

    response = _validate(
        client,
        action="add",
        node_type_id=ctx["node_type_id"],
        hierarchy_set_id=ctx["hierarchy_set_id"],
        parent_node_id=parent,
        properties={"name": "Technology"},
    )
    assert response.json()["valid"] is True


def test_no_duplicate_sibling_names_failing(client):
    ctx = _setup(client)
    client.post(
        "/properties", json={"node_type_id": ctx["node_type_id"], "name": "name", "data_type": "string"}
    )
    parent = _make_node(client, ctx["node_type_id"])
    sibling = _make_node(client, ctx["node_type_id"], properties={"name": "Branch Ops"})
    _link(client, ctx["hierarchy_set_id"], parent, sibling)

    response = _validate(
        client,
        action="add",
        node_type_id=ctx["node_type_id"],
        hierarchy_set_id=ctx["hierarchy_set_id"],
        parent_node_id=parent,
        properties={"name": "Branch Ops"},
    )
    body = response.json()
    assert body["valid"] is False
    assert any("Duplicate sibling" in e for e in body["errors"])


# --- Structural: cycle & orphan checks (also exercised via /validate) ---


def test_structural_cycle_detected_via_validate(client):
    ctx = _setup(client)
    a = _make_node(client, ctx["node_type_id"])
    b = _make_node(client, ctx["node_type_id"])
    _link(client, ctx["hierarchy_set_id"], a, b)

    response = _validate(
        client,
        action="move",
        node_id=a,
        node_type_id=ctx["node_type_id"],
        hierarchy_set_id=ctx["hierarchy_set_id"],
        parent_node_id=b,
        properties={},
    )
    body = response.json()
    assert body["valid"] is False
    assert any("cycle" in e for e in body["errors"])


def test_structural_delete_with_children_rejected(client):
    ctx = _setup(client)
    a = _make_node(client, ctx["node_type_id"])
    b = _make_node(client, ctx["node_type_id"])
    _link(client, ctx["hierarchy_set_id"], a, b)

    response = _validate(client, action="delete", node_id=a, node_type_id=ctx["node_type_id"])
    body = response.json()
    assert body["valid"] is False
    assert any("orphan" in e for e in body["errors"])
