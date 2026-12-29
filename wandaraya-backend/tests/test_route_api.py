import pytest
import httpx
from app.schemas.route import RouteRequest, Coordinate
from app.services.route_api_client import RouteAPIClient
from app.services.route_validation import RouteValidationService

@pytest.fixture(autouse=True)
def set_test_api_key(monkeypatch):
    monkeypatch.setattr("app.config.settings.ROUTE_API_KEY", "test_key_mock")

def test_coordinate_validation():
    with pytest.raises(ValueError):
        Coordinate(latitude=100.0, longitude=0.0)
    with pytest.raises(ValueError):
        Coordinate(latitude=0.0, longitude=200.0)
    
    valid = Coordinate(latitude=6.9271, longitude=79.8612)
    assert valid.latitude == 6.9271

@pytest.mark.asyncio
async def test_route_api_timeout(monkeypatch):
    import app.services.component2.routing_optimization.route_api_client as rac
    rac._ORS_COOLDOWN_UNTIL = 0.0
    async def mock_post(*args, **kwargs):
        raise httpx.TimeoutException("Timeout")
    async def no_osrm(*args, **kwargs):
        return None
    monkeypatch.setattr(httpx.AsyncClient, "post", mock_post)
    
    client = RouteAPIClient()
    client.api_key = "dummy_key"
    monkeypatch.setattr(client, "_try_osrm", no_osrm)
    req = RouteRequest(
        origin=Coordinate(latitude=6.9271, longitude=79.8612),
        destination=Coordinate(latitude=7.2906, longitude=80.6337)
    )
    result = await client.get_route(req)
    
    assert result.source == "route_api_timeout"

@pytest.mark.asyncio
async def test_route_api_success_and_validation(monkeypatch):
    import app.services.component2.routing_optimization.route_api_client as rac
    rac._ORS_COOLDOWN_UNTIL = 0.0
    from unittest.mock import MagicMock
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "routes": [{
            "summary": {
                "distance": 115000, # meters
                "duration": 7200
            },
            "geometry": "encodedpolyline"
        }]
    }
    async def mock_post(*args, **kwargs):
        return mock_response
    monkeypatch.setattr(httpx.AsyncClient, "post", mock_post)
    
    validator = RouteValidationService()
    validator.api_client.api_key = "dummy_key"
    req = RouteRequest(
        origin=Coordinate(latitude=6.9271, longitude=79.8612),
        destination=Coordinate(latitude=7.2906, longitude=80.6337)
    )
    result = await validator.validate_route(req, local_distance_km=116.0)
    
    assert result.source == "route_api"
    assert result.distance == 115.0 # converted to km
    assert result.duration == 7200
    assert result.geometry == "encodedpolyline"
    
@pytest.mark.asyncio
async def test_route_api_fallback(monkeypatch):
    import app.services.component2.routing_optimization.route_api_client as rac
    rac._ORS_COOLDOWN_UNTIL = 0.0
    async def mock_post(*args, **kwargs):
        raise httpx.ConnectError("No connection")
    async def no_osrm(*args, **kwargs):
        return None
    monkeypatch.setattr(httpx.AsyncClient, "post", mock_post)
    
    validator = RouteValidationService()
    validator.api_client.api_key = "dummy_key"
    monkeypatch.setattr(validator.api_client, "_try_osrm", no_osrm)
    req = RouteRequest(
        origin=Coordinate(latitude=6.0, longitude=80.0),
        destination=Coordinate(latitude=7.0, longitude=81.0)
    )
    result = await validator.validate_route(req, local_distance_km=150.0, local_duration=10000.0)
    
    assert result.source == "local_database_fallback"
    assert result.distance == 150.0
    assert result.duration == 10000.0
    assert result.geometry is None
