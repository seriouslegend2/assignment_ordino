"""A separate MCP server: three tools, backed by the public Open-Meteo APIs."""
import httpx
import logging
import sys
from fastmcp import FastMCP

mcp = FastMCP("Weather learning server")
logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(asctime)s %(levelname)-5s [%(name)s] %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger("mcp.server")


async def get_json(url: str, params: dict) -> dict:
    log.info("MCP SERVER HTTP GET %s | params=%s", url, params)
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(url, params=params)
        response.raise_for_status()
        log.info("MCP SERVER HTTP response: status=%s", response.status_code)
        return response.json()


@mcp.tool
async def mcp_current_weather(latitude: float, longitude: float) -> dict:
    """Get current temperature, wind and weather code at coordinates through MCP."""
    return await get_json("https://api.open-meteo.com/v1/forecast", {
        "latitude": latitude, "longitude": longitude,
        "current": "temperature_2m,wind_speed_10m,weather_code", "timezone": "auto",
    })


@mcp.tool
async def mcp_daily_forecast(latitude: float, longitude: float) -> dict:
    """Get the next three days of high and low temperatures and precipitation probability."""
    return await get_json("https://api.open-meteo.com/v1/forecast", {
        "latitude": latitude, "longitude": longitude,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "forecast_days": 3, "timezone": "auto",
    })


@mcp.tool
async def mcp_air_quality(latitude: float, longitude: float) -> dict:
    """Get current European air quality index and particulate matter at coordinates."""
    return await get_json("https://air-quality-api.open-meteo.com/v1/air-quality", {
        "latitude": latitude, "longitude": longitude,
        "current": "european_aqi,pm2_5,pm10", "timezone": "auto",
    })


if __name__ == "__main__":
    mcp.run(transport="stdio")
