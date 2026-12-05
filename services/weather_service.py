"""Open-Meteo weather client and separated agricultural advisory rules."""

from typing import Any, Dict, List, Tuple

import requests

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
REQUEST_TIMEOUT_SECONDS = 8

WMO_CODE_LABELS: Dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


class WeatherServiceError(RuntimeError):
    """Raised when location lookup or Open-Meteo retrieval fails."""


def describe_wmo_code(code: Any) -> str:
    """Convert a numeric WMO weather code into a readable condition label."""
    try:
        numeric = int(code)
    except (TypeError, ValueError):
        return "Unknown conditions"
    return WMO_CODE_LABELS.get(numeric, f"Weather code {numeric}")


def geocode_location(location_query: str) -> Dict[str, Any]:
    """Resolve a city or place name to coordinates via Open-Meteo Geocoding API."""
    cleaned = location_query.strip()
    if not cleaned:
        raise WeatherServiceError("Please enter a valid city or location name.")

    try:
        response = requests.get(
            GEOCODING_URL,
            params={"name": cleaned, "count": 1, "language": "en", "format": "json"},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise WeatherServiceError(
            "Unable to reach the Open-Meteo geocoding service. Check your internet connection."
        ) from exc
    except ValueError as exc:
        raise WeatherServiceError("Received an unexpected response from the location service.") from exc

    results = payload.get("results") or []
    if not results:
        raise WeatherServiceError(
            f"Location '{cleaned}' was not found. Try a nearby city or town name."
        )

    place = results[0]
    parts = [p for p in (place.get("name"), place.get("admin1"), place.get("country")) if p]
    return {
        "latitude": float(place["latitude"]),
        "longitude": float(place["longitude"]),
        "resolved_location": ", ".join(parts) if parts else cleaned,
    }


def fetch_weather(location_query: str) -> Tuple[Dict[str, Any], List[str]]:
    """Retrieve live weather and 3-day forecast from Open-Meteo and generate advisories."""
    geo = geocode_location(location_query)

    try:
        response = requests.get(
            FORECAST_URL,
            params={
                "latitude": geo["latitude"],
                "longitude": geo["longitude"],
                "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum",
                "forecast_days": 3,
                "timezone": "auto",
            },
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise WeatherServiceError(
            "Unable to connect to Open-Meteo weather API right now. Please try again later."
        ) from exc
    except ValueError as exc:
        raise WeatherServiceError("Received malformed weather data from Open-Meteo.") from exc

    current = payload.get("current")
    if not isinstance(current, dict):
        raise WeatherServiceError("Current weather details were missing in the Open-Meteo response.")

    daily = payload.get("daily") or {}
    dates = daily.get("time") or []
    codes = daily.get("weather_code") or []
    tmax_list = daily.get("temperature_2m_max") or []
    tmin_list = daily.get("temperature_2m_min") or []
    precip_list = daily.get("precipitation_sum") or []

    forecast = []
    for idx, day_str in enumerate(dates):
        forecast.append(
            {
                "date": day_str,
                "condition": describe_wmo_code(codes[idx] if idx < len(codes) else None),
                "temp_max": tmax_list[idx] if idx < len(tmax_list) else "N/A",
                "temp_min": tmin_list[idx] if idx < len(tmin_list) else "N/A",
                "precip_sum": precip_list[idx] if idx < len(precip_list) else 0.0,
            }
        )

    weather_data = {
        "resolved_location": geo["resolved_location"],
        "latitude": geo["latitude"],
        "longitude": geo["longitude"],
        "temperature": float(current.get("temperature_2m", 0.0)),
        "humidity": float(current.get("relative_humidity_2m", 0.0)),
        "precipitation": float(current.get("precipitation", 0.0)),
        "wind_speed": float(current.get("wind_speed_10m", 0.0)),
        "condition_label": describe_wmo_code(current.get("weather_code")),
        "forecast": forecast,
    }

    advisories = generate_weather_advisories(weather_data)
    return weather_data, advisories


def generate_weather_advisories(weather_data: Dict[str, Any]) -> List[str]:
    """Generate rule-based agricultural advisories purely from weather conditions."""
    advisories: List[str] = []
    temp = float(weather_data.get("temperature", 0.0))
    humidity = float(weather_data.get("humidity", 0.0))
    precipitation = float(weather_data.get("precipitation", 0.0))
    wind_speed = float(weather_data.get("wind_speed", 0.0))

    forecast_rain = max(
        (float(day.get("precip_sum") or 0.0) for day in weather_data.get("forecast", [])),
        default=0.0,
    )

    if humidity >= 75.0:
        advisories.append(
            f"High humidity ({humidity:.0f}%): Monitor crops closely for fungal leaf spots or blights "
            "and maintain spacing/airflow to speed foliage drying."
        )

    if precipitation > 0.0 or forecast_rain >= 2.0:
        advisories.append(
            f"Rainfall detected or expected ({precipitation:.1f} mm now; up to {forecast_rain:.1f} mm/day forecast): "
            "Inspect leaves after rain for splash-spread lesions and avoid unnecessary overhead irrigation."
        )

    if temp <= 20.0 and humidity >= 80.0:
        advisories.append(
            f"Cool and damp conditions ({temp:.1f} °C, {humidity:.0f}% RH): "
            "Pay special attention to Tomato and Potato foliage, as cool wet weather favors late blight."
        )
    elif temp >= 32.0:
        advisories.append(
            f"High temperature ({temp:.1f} °C): Water at the soil base during early morning or evening, "
            "use mulch to retain moisture, and watch for spider mite or heat stress."
        )

    if wind_speed >= 25.0:
        advisories.append(
            f"Strong wind ({wind_speed:.1f} km/h): Check stakes, trellises, and young plants for physical wind bruising or lodging."
        )

    return advisories
