def test_cors_headers(client):
    response = client.options("/auth/login", headers={
        "Origin": "http://example.com",
        "Access-Control-Request-Method": "POST"
    })
    assert response.status_code == 200
    assert "access-control-allow-origin" in response.headers
