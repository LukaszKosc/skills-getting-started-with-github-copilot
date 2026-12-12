from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

import src.app as app_module


ACTIVITY_NAME = "Chess Club"
PARTICIPANT_EMAIL = "student@mergington.edu"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(
        app_module,
        "activities",
        {
            ACTIVITY_NAME: {
                "description": "Play chess",
                "schedule": "Fridays",
                "max_participants": 12,
                "participants": [],
            }
        },
    )
    with TestClient(app_module.app) as test_client:
        yield test_client


def test_get_activities_returns_activity_data(client):
    response = client.get("/activities")

    assert response.status_code == 200
    assert response.json()[ACTIVITY_NAME]["participants"] == []


def test_signup_adds_participant(client):
    response = client.post(
        f"/activities/{quote(ACTIVITY_NAME, safe='')}/signup",
        params={"email": PARTICIPANT_EMAIL},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": f"Signed up {PARTICIPANT_EMAIL} for {ACTIVITY_NAME}"
    }
    assert client.get("/activities").json()[ACTIVITY_NAME]["participants"] == [
        PARTICIPANT_EMAIL
    ]


def test_signup_rejects_duplicate_participant(client):
    client.post(
        f"/activities/{quote(ACTIVITY_NAME, safe='')}/signup",
        params={"email": PARTICIPANT_EMAIL},
    )

    response = client.post(
        f"/activities/{quote(ACTIVITY_NAME, safe='')}/signup",
        params={"email": PARTICIPANT_EMAIL},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Student already signed up for this activity"


def test_signup_rejects_unknown_activity(client):
    response = client.post(
        "/activities/Unknown%20Club/signup",
        params={"email": PARTICIPANT_EMAIL},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_removes_participant(client):
    client.post(
        f"/activities/{quote(ACTIVITY_NAME, safe='')}/signup",
        params={"email": PARTICIPANT_EMAIL},
    )

    response = client.delete(
        f"/activities/{quote(ACTIVITY_NAME, safe='')}/unregister",
        params={"email": PARTICIPANT_EMAIL},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": f"Unregistered {PARTICIPANT_EMAIL} from {ACTIVITY_NAME}"
    }
    assert client.get("/activities").json()[ACTIVITY_NAME]["participants"] == []


def test_unregister_rejects_unknown_activity(client):
    response = client.delete(
        "/activities/Unknown%20Club/unregister",
        params={"email": PARTICIPANT_EMAIL},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_rejects_unregistered_participant(client):
    response = client.delete(
        f"/activities/{quote(ACTIVITY_NAME, safe='')}/unregister",
        params={"email": PARTICIPANT_EMAIL},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Student not registered for this activity"


def test_root_redirects_to_static_index(client):
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_static_index_is_served(client):
    response = client.get("/static/index.html")

    assert response.status_code == 200
    assert "<title>Mergington High School Activities</title>" in response.text
