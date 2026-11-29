from fastapi.testclient import TestClient

from wefluence_api.main import app
from wefluence_api.service import Platform

LENA = {
    "name": "Lena Grünwald",
    "bio": "Vegane Rezepte, saisonal und regional, Zero-Waste-Küche für jeden Tag.",
    "values": ["Nachhaltigkeit", "Ehrlichkeit", "Tierwohl"],
    "style": ["ruhig", "warm", "natürlich"],
    "topics": ["vegan", "food", "sustainability"],
    "channels": [{"platform": "instagram", "followers": 18000, "engagement_rate": 0.07}],
}
MAX = {
    "name": "Max Hardstyle",
    "bio": "Supercars, Partys und Krypto Gewinne.",
    "values": ["Luxus", "Status"],
    "style": ["laut", "provokant"],
    "topics": ["luxury", "automotive"],
    "channels": [{"platform": "tiktok", "followers": 2400000, "engagement_rate": 0.01}],
}


def h(actor: str) -> dict[str, str]:
    return {"X-Actor-Id": actor}


def test_end_to_end_collaboration():
    app.state.platform = Platform()
    client = TestClient(app)

    lena = client.post("/creators", json=LENA).json()["id"]
    max_ = client.post("/creators", json=MAX).json()["id"]
    co = client.post(
        "/companies",
        json={
            "name": "Haferhof",
            "mission": "Pflanzliche Lebensmittel, regional und fair.",
            "values": ["Nachhaltigkeit", "Ehrlichkeit"],
            "tone_of_voice": ["warm", "ruhig"],
        },
    ).json()["id"]
    ent = client.post(
        "/entities",
        headers=h(co),
        json={
            "name": "Bio-Haferdrink",
            "description": "Hafer aus Brandenburg, Mehrwegflasche",
        },
    ).json()["id"]
    offer = client.post(
        "/offers",
        headers=h(co),
        json={
            "title": "Launch veganer Haferdrink",
            "entity_id": ent,
            "briefing": "Vegane Rezepte mit dem Haferdrink, ehrlich und nachhaltig.",
            "topics": ["vegan", "food"],
            "fee_cents": 500_00,
            "requirements": {"min_engagement_rate": 0.02},
            "min_fit": 0.0,
        },
    ).json()["id"]

    preview = client.get(f"/offers/{offer}/preview", headers=h(co)).json()
    assert preview[0]["id"] == lena

    published = client.post(f"/offers/{offer}/publish", headers=h(co)).json()
    assert published["status"] == "published"
    assert lena in published["matched_creator_ids"]
    assert max_ not in published["matched_creator_ids"]  # engagement below requirement

    # Max does not even see the offer and cannot apply.
    assert client.get("/me/offers", headers=h(max_)).json() == []
    assert client.post(f"/offers/{offer}/apply", headers=h(max_), json={}).status_code == 403

    assert [o["id"] for o in client.get("/me/offers", headers=h(lena)).json()] == [offer]
    application = client.post(f"/offers/{offer}/apply", headers=h(lena), json={"message": "Gern!"})
    assert application.status_code == 201
    app_id = application.json()["id"]
    assert client.post(f"/offers/{offer}/apply", headers=h(lena), json={}).status_code == 409

    collab = client.post(f"/applications/{app_id}/accept", headers=h(co)).json()
    cid = collab["id"]
    assert collab["status"] == "confirmed" and collab["escrow_cents"] == 500_00

    # Strangers cannot see the collaboration (A-7).
    assert client.get(f"/collaborations/{cid}", headers=h(max_)).status_code == 403

    r = client.post(
        f"/collaborations/{cid}/content", headers=h(lena), json={"url": "https://example.org/reel"}
    )
    assert r.json()["status"] == "content_submitted"
    assert client.post(f"/collaborations/{cid}/fulfil", headers=h(co)).status_code == 409
    client.post(f"/collaborations/{cid}/review", headers=h(co), json={"approve": True})
    done = client.post(f"/collaborations/{cid}/fulfil", headers=h(co)).json()
    assert done["status"] == "paid_out"
    assert done["creator_paid_cents"] + done["platform_paid_cents"] == 500_00

    kinds = [n["kind"] for n in client.get("/me/notifications", headers=h(lena)).json()]
    assert kinds == ["new_offer", "application_accepted", "content_approved", "paid_out"]


def test_errors_are_mapped():
    app.state.platform = Platform()
    client = TestClient(app)
    assert client.get("/health").json()["status"] == "ok"
    assert client.post("/entities", headers=h("nope"), json={"name": "x"}).status_code == 404
    assert client.post("/entities", json={"name": "x"}).status_code == 422
