from app.models.node import Node
from scripts.seed_demo_data import seed


def _collect_ids(tree_node):
    found = {tree_node["id"]}
    for child in tree_node["children"]:
        found |= _collect_ids(child)
    return found


def _get_full_tree(client, node_type_id, hierarchy_set_id):
    node_set_id = client.post(
        "/node-sets", json={"hierarchy_set_id": hierarchy_set_id}
    ).json()["id"]
    viewpoint_id = client.post(
        "/viewpoints",
        json={
            "node_type_id": node_type_id,
            "hierarchy_set_id": hierarchy_set_id,
            "node_set_id": node_set_id,
            "name": "Demo view",
        },
    ).json()["id"]
    return client.get(f"/viewpoints/{viewpoint_id}/tree").json()


def test_alternate_hierarchies_resolve_independently_over_shared_leaves(client, db_session):
    ids = seed(db_session)
    db_session.flush()

    shared_leaves = {
        ids["cc_1001_id"],
        ids["cc_1002_id"],
        ids["cc_2001_id"],
        ids["cc_2002_id"],
    }

    org_tree = _get_full_tree(client, ids["node_type_id"], ids["org_hierarchy_set_id"])
    assert len(org_tree["roots"]) == 1
    assert org_tree["roots"][0]["id"] == ids["natwest_group_id"]
    org_node_ids = _collect_ids(org_tree["roots"][0])
    assert shared_leaves.issubset(org_node_ids)
    assert ids["cc_3001_id"] in org_node_ids  # Finance only exists in org hierarchy

    regulatory_tree = _get_full_tree(
        client, ids["node_type_id"], ids["regulatory_hierarchy_set_id"]
    )
    assert len(regulatory_tree["roots"]) == 1
    assert regulatory_tree["roots"][0]["id"] == ids["regulatory_reporting_root_id"]
    regulatory_node_ids = _collect_ids(regulatory_tree["roots"][0])
    assert shared_leaves.issubset(regulatory_node_ids)
    assert ids["cc_3001_id"] not in regulatory_node_ids  # not part of the alternate hierarchy

    # same leaves, different parents in each hierarchy set -> different shapes
    assert org_tree != regulatory_tree


def test_seed_creates_expected_node_count(db_session):
    seed(db_session)
    db_session.flush()

    # 4 org categories + 5 leaf cost centers + 3 regulatory categories = 12
    assert db_session.query(Node).count() == 12
