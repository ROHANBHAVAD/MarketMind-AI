from fastapi.testclient import TestClient
from app import main


def test_personal_api_requires_token_but_health_stays_public():
    original = main.settings.marketmind_access_token
    main.settings.marketmind_access_token = "test-only-token"
    try:
        client = TestClient(main.app)
        assert client.get("/api/health").status_code == 200
        assert client.get("/api/settings").status_code == 401
        response = client.get("/api/settings", headers={"Authorization": "Bearer test-only-token"})
        assert response.status_code == 200
    finally:
        main.settings.marketmind_access_token = original
