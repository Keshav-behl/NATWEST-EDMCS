from datetime import datetime, timedelta, timezone

from app.services.audit import _entry_payload


def _setup_and_submit(client, properties_payload, stages=1):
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
    client.post(
        "/properties",
        json={"node_type_id": node_type_id, "name": "name", "data_type": "string"},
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

    request_id = client.post(
        "/requests", json={"viewpoint_id": viewpoint_id, "created_by": "steward@bank.com"}
    ).json()["id"]

    client.post(
        f"/requests/{request_id}/items",
        json={"action": "add", "field": "_parent", "new_value": str(root_id)},
    )
    for field, value in properties_payload.items():
        client.post(
            f"/requests/{request_id}/items",
            json={"action": "add", "field": field, "new_value": value},
        )

    submit_response = client.post(f"/requests/{request_id}/submit")
    assert submit_response.status_code == 200

    client.post("/user-roles", json={"user_id": "approver@bank.com", "role_name": "approver"})

    approve_response = client.post(
        f"/requests/{request_id}/approve", json={"user_id": "approver@bank.com"}
    )
    assert approve_response.status_code == 200
    assert approve_response.json()["status"] == "committed"

    return request_id


def test_approve_and_commit_produces_one_audit_row_per_changed_field(client):
    request_id = _setup_and_submit(
        client, {"code": "1001", "name": "Branch Ops North"}
    )

    response = client.get("/audit-log")
    assert response.status_code == 200
    rows = [r for r in response.json() if r["request_id"] == request_id]

    # 3 items were submitted: _parent, code, name -> 3 audit rows
    assert len(rows) == 3
    fields = {r["field"] for r in rows}
    assert fields == {"_parent", "code", "name"}
    for row in rows:
        assert row["entry_hash"]
        assert row["actor"] == "approver@bank.com"


def test_committed_node_reflects_applied_changes(client):
    request_id = _setup_and_submit(client, {"code": "2002"})

    rows = client.get("/audit-log").json()
    node_id = next(r["node_id"] for r in rows if r["request_id"] == request_id)

    node = client.get(f"/nodes/{node_id}").json()
    assert node["properties"]["code"] == "2002"


def test_audit_verify_passes_on_untampered_chain(client):
    _setup_and_submit(client, {"code": "3003"})
    response = client.get("/audit-log/verify")
    assert response.status_code == 200
    assert response.json()["valid"] is True


def test_audit_verify_detects_tampered_row(client, db_session):
    from app.models.audit_log import AuditLog

    _setup_and_submit(client, {"code": "4004"})

    first_row = db_session.query(AuditLog).order_by(AuditLog.id).first()
    first_row.new_value = "TAMPERED"
    db_session.flush()

    response = client.get("/audit-log/verify")
    assert response.status_code == 200
    body = response.json()
    assert body["valid"] is False
    assert body["broken_at_id"] == first_row.id


def test_audit_hash_does_not_depend_on_database_timezone():
    utc_time = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    ist_time = utc_time.astimezone(timezone(timedelta(hours=5, minutes=30)))
    fields = (1, 1, 1, "code", None, "1001", "approver@bank.com", 1)
    assert _entry_payload(*fields, utc_time, None) == _entry_payload(
        *fields, ist_time, None
    )
