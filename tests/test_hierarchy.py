def _make_self_hierarchy(client):
    application_id = client.post("/applications", json={"name": "Cost Center App"}).json()[
        "id"
    ]
    dimension_id = client.post(
        "/dimensions", json={"application_id": application_id, "name": "Cost Center"}
    ).json()["id"]
    node_type_id = client.post(
        "/node-types", json={"dimension_id": dimension_id, "name": "Cost Center"}
    ).json()["id"]
    hierarchy_set_id = client.post(
        "/hierarchy-sets",
        json={
            "dimension_id": dimension_id,
            "name": "Org Structure",
            "parent_node_type_id": node_type_id,
            "child_node_type_id": node_type_id,
        },
    ).json()["id"]
    return node_type_id, hierarchy_set_id


def _make_node(client, node_type_id):
    return client.post("/nodes", json={"node_type_id": node_type_id, "properties": {}}).json()[
        "id"
    ]


def test_valid_multi_level_tree_builds_correctly(client):
    node_type_id, hierarchy_set_id = _make_self_hierarchy(client)
    root = _make_node(client, node_type_id)
    child = _make_node(client, node_type_id)
    grandchild = _make_node(client, node_type_id)

    r1 = client.post(
        f"/hierarchy-sets/{hierarchy_set_id}/edges",
        json={"parent_node_id": root, "child_node_id": child},
    )
    assert r1.status_code == 201

    r2 = client.post(
        f"/hierarchy-sets/{hierarchy_set_id}/edges",
        json={"parent_node_id": child, "child_node_id": grandchild},
    )
    assert r2.status_code == 201


def test_cycle_attempt_is_rejected(client):
    node_type_id, hierarchy_set_id = _make_self_hierarchy(client)
    a = _make_node(client, node_type_id)
    b = _make_node(client, node_type_id)
    c = _make_node(client, node_type_id)

    client.post(
        f"/hierarchy-sets/{hierarchy_set_id}/edges",
        json={"parent_node_id": a, "child_node_id": b},
    )
    client.post(
        f"/hierarchy-sets/{hierarchy_set_id}/edges",
        json={"parent_node_id": b, "child_node_id": c},
    )

    response = client.post(
        f"/hierarchy-sets/{hierarchy_set_id}/edges",
        json={"parent_node_id": c, "child_node_id": a},
    )
    assert response.status_code == 422
    assert any("cycle" in e for e in response.json()["detail"])


def test_self_parent_is_rejected(client):
    node_type_id, hierarchy_set_id = _make_self_hierarchy(client)
    a = _make_node(client, node_type_id)

    response = client.post(
        f"/hierarchy-sets/{hierarchy_set_id}/edges",
        json={"parent_node_id": a, "child_node_id": a},
    )
    assert response.status_code == 422


def test_child_cannot_have_two_parents(client):
    node_type_id, hierarchy_set_id = _make_self_hierarchy(client)
    a = _make_node(client, node_type_id)
    b = _make_node(client, node_type_id)
    c = _make_node(client, node_type_id)

    r1 = client.post(
        f"/hierarchy-sets/{hierarchy_set_id}/edges",
        json={"parent_node_id": a, "child_node_id": c},
    )
    assert r1.status_code == 201

    r2 = client.post(
        f"/hierarchy-sets/{hierarchy_set_id}/edges",
        json={"parent_node_id": b, "child_node_id": c},
    )
    assert r2.status_code == 422


def test_delete_edge(client):
    node_type_id, hierarchy_set_id = _make_self_hierarchy(client)
    a = _make_node(client, node_type_id)
    b = _make_node(client, node_type_id)

    edge_id = client.post(
        f"/hierarchy-sets/{hierarchy_set_id}/edges",
        json={"parent_node_id": a, "child_node_id": b},
    ).json()["id"]

    response = client.delete(f"/hierarchy-sets/{hierarchy_set_id}/edges/{edge_id}")
    assert response.status_code == 204

    # can now be re-parented since the edge is gone
    c = _make_node(client, node_type_id)
    response = client.post(
        f"/hierarchy-sets/{hierarchy_set_id}/edges",
        json={"parent_node_id": c, "child_node_id": b},
    )
    assert response.status_code == 201
