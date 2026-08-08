def _build_tree(client):
    """Root -> {ChildA -> GrandchildA, ChildB}"""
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

    def make_node():
        return client.post(
            "/nodes", json={"node_type_id": node_type_id, "properties": {}}
        ).json()["id"]

    root = make_node()
    child_a = make_node()
    grandchild_a = make_node()
    child_b = make_node()

    for parent, child in [(root, child_a), (child_a, grandchild_a), (root, child_b)]:
        client.post(
            f"/hierarchy-sets/{hierarchy_set_id}/edges",
            json={"parent_node_id": parent, "child_node_id": child},
        )

    return {
        "node_type_id": node_type_id,
        "hierarchy_set_id": hierarchy_set_id,
        "root": root,
        "child_a": child_a,
        "grandchild_a": grandchild_a,
        "child_b": child_b,
    }


def _count_nodes(tree_node):
    return 1 + sum(_count_nodes(c) for c in tree_node["children"])


def test_full_tree_scope_returns_everything(client):
    ids = _build_tree(client)

    node_set_id = client.post(
        "/node-sets", json={"hierarchy_set_id": ids["hierarchy_set_id"]}
    ).json()["id"]
    viewpoint_id = client.post(
        "/viewpoints",
        json={
            "node_type_id": ids["node_type_id"],
            "hierarchy_set_id": ids["hierarchy_set_id"],
            "node_set_id": node_set_id,
            "name": "Full org view",
        },
    ).json()["id"]

    response = client.get(f"/viewpoints/{viewpoint_id}/tree")
    assert response.status_code == 200
    body = response.json()
    assert len(body["roots"]) == 1
    assert body["roots"][0]["id"] == ids["root"]
    assert _count_nodes(body["roots"][0]) == 4


def test_subtree_scope_returns_only_that_branch(client):
    ids = _build_tree(client)

    node_set_id = client.post(
        "/node-sets",
        json={
            "hierarchy_set_id": ids["hierarchy_set_id"],
            "root_node_id": ids["child_a"],
            "include_subtree": True,
        },
    ).json()["id"]
    viewpoint_id = client.post(
        "/viewpoints",
        json={
            "node_type_id": ids["node_type_id"],
            "hierarchy_set_id": ids["hierarchy_set_id"],
            "node_set_id": node_set_id,
            "name": "Child A branch",
        },
    ).json()["id"]

    response = client.get(f"/viewpoints/{viewpoint_id}/tree")
    assert response.status_code == 200
    body = response.json()
    assert len(body["roots"]) == 1
    assert body["roots"][0]["id"] == ids["child_a"]
    assert _count_nodes(body["roots"][0]) == 2

    child_ids = {c["id"] for c in body["roots"][0]["children"]}
    assert child_ids == {ids["grandchild_a"]}
    assert ids["child_b"] not in child_ids
    assert ids["root"] != body["roots"][0]["id"]


def test_node_set_without_subtree_returns_single_node(client):
    ids = _build_tree(client)

    node_set_id = client.post(
        "/node-sets",
        json={
            "hierarchy_set_id": ids["hierarchy_set_id"],
            "root_node_id": ids["child_a"],
            "include_subtree": False,
        },
    ).json()["id"]
    viewpoint_id = client.post(
        "/viewpoints",
        json={
            "node_type_id": ids["node_type_id"],
            "hierarchy_set_id": ids["hierarchy_set_id"],
            "node_set_id": node_set_id,
            "name": "Single node view",
        },
    ).json()["id"]

    response = client.get(f"/viewpoints/{viewpoint_id}/tree")
    body = response.json()
    assert len(body["roots"]) == 1
    assert body["roots"][0]["id"] == ids["child_a"]
    assert body["roots"][0]["children"] == []
