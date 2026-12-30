import pytest

from fastapi.testclient import TestClient

from services.accounts.main import app as accounts_app
from services.intelligence.main import app as intelligence_app
from services.repositories.main import app as repositories_app
from services.scans.main import app as scans_app

@pytest.mark.parametrize(
    ('app', 'expected_service'),
    [
        (accounts_app, 'accounts'),
        (repositories_app, 'repositories'),
        (scans_app, 'scans'),
        (intelligence_app, 'intelligence'),
    ]
)
def test_health_endpoints(app, expected_service: str):
    client = TestClient(app)

    response = client.get('/health')

    assert response.status_code == 200
    assert response.json() == {'status': 'healthy', 'service': expected_service}

    """ 'assert' is a built-in Python keyword that raises an 'AssertionError' if the condition is False.
    Basically shorthand for if not condition: raise AssertionError(...). """

""" 'parametrize' is the decorator inside the 'pytest' library that runs the bound function multiple times.

The first argument is the parameter names of the bound function written as strings.
A test function can also have other parameters (called fixtures) that pytest injects separately.
So pytest needs you to name which parameters belong to your list ('app', 'expected_service'),
and in what order ('app' gets the 1st item of each tuple, 'expected_service' gets the 2nd).

The second argument is list of values—one tuple for each run. """
