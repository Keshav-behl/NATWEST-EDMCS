def _setup_submitted_request(client, stages=2):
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

    client.post(
        "/approval-policies", json={"node_type_id": node_type_id, "stages": stages}
    )

    request_id = client.post(
        "/requests", json={"viewpoint_id": viewpoint_id, "created_by": "steward@bank.com"}
    ).json()["id"]
    client.post(
        f"/requests/{request_id}/items",
        json={"action": "add", "field": "_parent", "new_value": str(root_id)},
    )
    submit_response = client.post(f"/requests/{request_id}/submit")
    assert submit_response.status_code == 200
    assert submit_response.json()["status"] == "submitted"

    return {"request_id": request_id, "application_id": application_id}


def _grant(client, user_id, role_name, application_id=None):
    response = client.post(
        "/user-roles",
        json={"user_id": user_id, "role_name": role_name, "scope_application_id": application_id},
    )
    assert response.status_code == 201


def test_correct_role_approval_advances_stage(client):
    ctx = _setup_submitted_request(client, stages=2)
    _grant(client, "approver1@bank.com", "approver", ctx["application_id"])
    _grant(client, "approver2@bank.com", "approver", ctx["application_id"])

    r1 = client.post(
        f"/requests/{ctx['request_id']}/approve", json={"user_id": "approver1@bank.com"}
    )
    assert r1.status_code == 200
    assert r1.json()["status"] == "submitted"  # still one stage pending

    approvals = client.get(f"/requests/{ctx['request_id']}/approvals").json()
    assert approvals[0]["decision"] == "approved"
    assert approvals[1]["decision"] == "pending"

    r2 = client.post(
        f"/requests/{ctx['request_id']}/approve", json={"user_id": "approver2@bank.com"}
    )
    assert r2.status_code == 200
    # Phase 9: final approval atomically commits the request rather than
    # leaving it in an intermediate "approved" state.
    assert r2.json()["status"] == "committed"


def test_wrong_role_approval_rejected_with_403(client):
    ctx = _setup_submitted_request(client, stages=1)
    _grant(client, "viewer1@bank.com", "viewer", ctx["application_id"])

    response = client.post(
        f"/requests/{ctx['request_id']}/approve", json={"user_id": "viewer1@bank.com"}
    )
    assert response.status_code == 403


def test_rejection_at_any_stage_halts_request(client):
    ctx = _setup_submitted_request(client, stages=2)
    _grant(client, "approver1@bank.com", "approver", ctx["application_id"])

    response = client.post(
        f"/requests/{ctx['request_id']}/reject", json={"user_id": "approver1@bank.com"}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "rejected"

    # further approval attempts fail since request is no longer submitted
    response = client.post(
        f"/requests/{ctx['request_id']}/approve", json={"user_id": "approver1@bank.com"}
    )
    assert response.status_code == 409


def test_steward_cannot_approve_own_request(client):
    ctx = _setup_submitted_request(client, stages=1)
    _grant(client, "steward@bank.com", "approver", ctx["application_id"])

    response = client.post(
        f"/requests/{ctx['request_id']}/approve", json={"user_id": "steward@bank.com"}
    )
    assert response.status_code == 403
