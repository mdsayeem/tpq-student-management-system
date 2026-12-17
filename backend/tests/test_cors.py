from fastapi.testclient import TestClient


ALLOWED_ORIGIN = "http://localhost:5173"

SECOND_ALLOWED_ORIGIN = (
    "http://127.0.0.1:5173"
)

DISALLOWED_ORIGIN = (
    "http://unauthorized-example.com"
)


def test_allowed_origin_receives_cors_header(
    client: TestClient
):
    response = client.get(
        "/health",
        headers={
            "Origin": ALLOWED_ORIGIN
        }
    )

    assert response.status_code == 200

    assert (
        response.headers[
            "access-control-allow-origin"
        ]
        == ALLOWED_ORIGIN
    )

    assert (
        response.headers[
            "access-control-allow-credentials"
        ]
        == "true"
    )


def test_second_allowed_origin_receives_cors_header(
    client: TestClient
):
    response = client.get(
        "/health",
        headers={
            "Origin": SECOND_ALLOWED_ORIGIN
        }
    )

    assert response.status_code == 200

    assert (
        response.headers[
            "access-control-allow-origin"
        ]
        == SECOND_ALLOWED_ORIGIN
    )


def test_disallowed_origin_does_not_receive_allow_origin(
    client: TestClient
):
    response = client.get(
        "/health",
        headers={
            "Origin": DISALLOWED_ORIGIN
        }
    )

    assert response.status_code == 200

    assert (
        "access-control-allow-origin"
        not in response.headers
    )


def test_cors_preflight_request_is_allowed(
    client: TestClient
):
    response = client.options(
        "/auth/login",
        headers={
            "Origin": ALLOWED_ORIGIN,
            "Access-Control-Request-Method": (
                "POST"
            ),
            "Access-Control-Request-Headers": (
                "content-type,authorization"
            )
        }
    )

    assert response.status_code == 200

    assert (
        response.headers[
            "access-control-allow-origin"
        ]
        == ALLOWED_ORIGIN
    )

    allowed_methods = (
        response.headers[
            "access-control-allow-methods"
        ]
    )

    assert "POST" in allowed_methods

    allowed_headers = (
        response.headers[
            "access-control-allow-headers"
        ]
        .lower()
    )

    assert "content-type" in allowed_headers
    assert "authorization" in allowed_headers


def test_disallowed_origin_preflight_is_rejected(
    client: TestClient
):
    response = client.options(
        "/auth/login",
        headers={
            "Origin": DISALLOWED_ORIGIN,
            "Access-Control-Request-Method": (
                "POST"
            ),
            "Access-Control-Request-Headers": (
                "content-type"
            )
        }
    )

    assert response.status_code == 400

    assert (
        "access-control-allow-origin"
        not in response.headers
    )
