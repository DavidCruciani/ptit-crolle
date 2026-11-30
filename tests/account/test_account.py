import pytest


def create_test_user(client):
    """Helper function to create a test user"""
    response = client.post("/api/admin/add_user", 
            content_type='application/json',
            json={"first_name": "test", "last_name": "test", "email": "test@test.test", "password": "test", "role": 2}
        )
    return response


@pytest.mark.parametrize("first_name", ["Alice", "Bob"])
def test_account_commits_are_visible_only_within_each_test(client, first_name):
    # Each case should be able to create an account with the same email.
    account = {
        "first_name": first_name,
        "last_name": "Test",
        "email": "fixture@example.test",
        "password": "test-password",
    }

    response = client.post("/api/account/add_user", json=account)
    assert response.status_code == 201

    duplicate = client.post("/api/account/add_user", json=account)
    assert duplicate.status_code == 400
    assert duplicate.json["message"] == "Email already exists"
