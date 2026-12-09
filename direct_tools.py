"""Two ordinary LangChain tools. The agent process makes these HTTP calls."""
import httpx
import logging
from langchain_core.tools import tool

log = logging.getLogger("direct.http")


@tool
async def find_city(city: str) -> dict:
    """Find a city's latitude, longitude, country and timezone by name."""
    log.info("DIRECT HTTP GET https://geocoding-api.open-meteo.com/v1/search | city=%s", city)
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 5, "language": "en", "format": "json"},
        )
        response.raise_for_status()
        log.info("DIRECT HTTP response: status=%s", response.status_code)
        return response.json()


@tool
async def direct_current_weather(latitude: float, longitude: float) -> dict:
    """Get current temperature, wind and weather code at coordinates via a direct API call."""
    log.info("DIRECT HTTP GET https://api.open-meteo.com/v1/forecast | latitude=%s longitude=%s", latitude, longitude)
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(
            "https://api.open-meteo.com/v1/forecast",
            params={"latitude": latitude, "longitude": longitude,
                    "current": "temperature_2m,wind_speed_10m,weather_code", "timezone": "auto"},
        )
        response.raise_for_status()
        log.info("DIRECT HTTP response: status=%s", response.status_code)
        return response.json()
