from fastapi import status
from fastapi.testclient import TestClient


def test_create_farmer_success(client: TestClient):
    payload = {
        "name": "Basavaraj Patil",
        "phone": "9988776655",
        "language": "kn",
        "latitude": 15.3647,
        "longitude": 75.1240,
    }
    response = client.post("/api/v1/farmers", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["name"] == payload["name"]
    assert data["phone"] == payload["phone"]
    assert data["language"] == "kn"
    assert data["latitude"] == payload["latitude"]
    assert data["longitude"] == payload["longitude"]
    assert "id" in data


def test_create_farmer_validation_error(client: TestClient):
    # Missing required phone and invalid short name
    payload = {
        "name": "A",
    }
    response = client.post("/api/v1/farmers", json=payload)
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


def test_list_farmers(client: TestClient):
    # Seed a farmer first
    client.post(
        "/api/v1/farmers",
        json={"name": "Ramesh Gowda", "phone": "9123456780", "language": "kn"},
    )
    response = client.get("/api/v1/farmers")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1


def test_get_farmer_by_id_success(client: TestClient):
    created = client.post(
        "/api/v1/farmers",
        json={"name": "Suresh Kumar", "phone": "9811223344", "language": "hi"},
    ).json()
    farmer_id = created["id"]

    response = client.get(f"/api/v1/farmers/{farmer_id}")
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["name"] == "Suresh Kumar"


def test_get_farmer_not_found(client: TestClient):
    response = client.get("/api/v1/farmers/999999")
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json()["detail"] == "Farmer not found"


def test_update_farmer(client: TestClient):
    created = client.post(
        "/api/v1/farmers",
        json={"name": "Anil Reddy", "phone": "9700000001", "language": "te"},
    ).json()
    farmer_id = created["id"]

    update_payload = {"name": "Anil K. Reddy", "language": "en"}
    response = client.put(f"/api/v1/farmers/{farmer_id}", json=update_payload)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["name"] == "Anil K. Reddy"
    assert data["language"] == "en"
    assert data["phone"] == "9700000001"  # Unchanged


def test_delete_farmer(client: TestClient):
    created = client.post(
        "/api/v1/farmers",
        json={"name": "To Be Deleted", "phone": "9600000002", "language": "kn"},
    ).json()
    farmer_id = created["id"]

    del_response = client.delete(f"/api/v1/farmers/{farmer_id}")
    assert del_response.status_code == status.HTTP_204_NO_CONTENT

    get_response = client.get(f"/api/v1/farmers/{farmer_id}")
    assert get_response.status_code == status.HTTP_404_NOT_FOUND
