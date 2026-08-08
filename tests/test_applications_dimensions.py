def test_create_and_list_application(client):
    response = client.post(
        "/applications", json={"name": "Chart of Accounts", "description": "COA app"}
    )
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Chart of Accounts"
    assert body["id"] is not None

    response = client.get("/applications")
    assert response.status_code == 200
    names = [a["name"] for a in response.json()]
    assert "Chart of Accounts" in names


def test_create_dimension_under_application(client):
    app_response = client.post("/applications", json={"name": "Cost Center App"})
    application_id = app_response.json()["id"]

    dim_response = client.post(
        "/dimensions",
        json={
            "application_id": application_id,
            "name": "Cost Center",
            "description": "Cost center dimension",
        },
    )
    assert dim_response.status_code == 201
    body = dim_response.json()
    assert body["application_id"] == application_id
    assert body["name"] == "Cost Center"

    response = client.get("/dimensions")
    assert response.status_code == 200
    names = [d["name"] for d in response.json()]
    assert "Cost Center" in names


def test_create_dimension_with_missing_application_fails(client):
    response = client.post(
        "/dimensions", json={"application_id": 999999, "name": "Orphan Dimension"}
    )
    assert response.status_code == 404
