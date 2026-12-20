"""English geocoding, indexed GeoNames short-prefix autocomplete, and Open-Meteo forecasts."""

from __future__ import annotations

import asyncio
import json
import unicodedata
from collections.abc import Callable
from dataclasses import replace
from functools import lru_cache
from typing import Any, cast
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from . import __version__
from .model import Place

EXONYMS: dict[int, str] = {
    524901: "Moscow",
    498817: "Saint Petersburg",
    2950159: "Berlin",
    2867714: "Munich",
    2886242: "Cologne",
    2761369: "Vienna",
    3067696: "Prague",
    2759794: "Amsterdam",
    3169070: "Rome",
    3173435: "Milan",
    3176959: "Florence",
    703448: "Kyiv",
    1816670: "Beijing",
    1850147: "Tokyo",
    756135: "Warsaw",
    2618425: "Copenhagen",
    264371: "Athens",
    745044: "Istanbul",
}


def fetch_json(url: str, params: dict[str, Any] | None = None) -> Any:
    if params:
        url = f"{url}?{urlencode(params)}"
    req = Request(
        url,
        headers={
            "User-Agent": f"DynamicIslandPython/{__version__}",
            "Accept-Language": "en",
        },
    )
    with urlopen(req, timeout=8.0) as response:
        return json.load(response)


def folded(value: str) -> str:
    return "".join(
        ch
        for ch in unicodedata.normalize("NFKD", value.casefold())
        if not unicodedata.combining(ch)
    )


def latin(value: str) -> bool:
    return bool(value) and all(
        "LATIN" in unicodedata.name(ch, "") for ch in value if ch.isalpha()
    )


def display_name(row: dict[str, Any]) -> str:
    ident = int(row.get("id", row.get("geonameid", 0)) or 0)
    raw_name = str(row.get("name", ""))
    english = row.get("name_en") or EXONYMS.get(ident)
    if english:
        return str(english)
    if latin(raw_name):
        return raw_name
    for candidate in [
        row.get("asciiname"),
        row.get("ascii_name"),
        *(row.get("alternatenames") or []),
    ]:
        if candidate and latin(str(candidate)):
            return str(candidate)
    return raw_name


@lru_cache(maxsize=1)
def city_index() -> dict[str, list[tuple[str, Place]]]:
    from geonamescache import GeonamesCache

    cache = GeonamesCache(min_city_population=15000)
    countries = cache.get_countries()
    cities = sorted(cache.get_cities().values(), key=lambda c: -c["population"])
    index: dict[str, list[tuple[str, Place]]] = {}
    for row in cities:
        name = display_name(row)
        country_code = row["countrycode"]
        region = countries.get(country_code, {}).get("name", country_code)
        place = Place(
            name=name,
            region=region,
            latitude=row["latitude"],
            longitude=row["longitude"],
            id=row["geonameid"],
        )
        for alias in {folded(name), folded(row["name"])}:
            if alias:
                index.setdefault(alias[0], []).append((alias, place))
    return index


def local_places(query: str) -> list[Place]:
    key = folded(query.strip())
    if not key:
        return []
    matches: list[Place] = []
    for alias, place in city_index().get(key[0], ()):
        if alias.startswith(key) and place not in matches:
            matches.append(place)
            if len(matches) == 5:
                break
    return matches


def live_places(query: str) -> list[Place]:
    rows = fetch_json(
        "https://geocoding-api.open-meteo.com/v1/search",
        {
            "name": query.strip(),
            "count": 15,
            "format": "json",
            "language": "en",
        },
    ).get("results", [])
    results: list[Place] = []
    for row in rows:
        name = display_name(row)
        region = ", ".join(
            dict.fromkeys(
                part
                for part in (row.get("admin1"), row.get("country"))
                if part and part != name
            )
        )
        results.append(
            Place(
                name=name,
                region=region,
                latitude=row["latitude"],
                longitude=row["longitude"],
                id=row.get("id", 0),
            )
        )
    return results


def merge_places(local: list[Place], live: list[Place]) -> list[Place]:
    found: dict[object, Place] = {}
    for place in [*local, *live]:
        key: object = place.id or (place.name, place.latitude, place.longitude)
        earlier = found.get(key)
        if earlier is not None and latin(earlier.name) and not latin(place.name):
            place = replace(place, name=earlier.name)
        found[key] = place
    return list(found.values())[:5]


async def windows_position() -> tuple[float, float]:
    from winrt.windows.devices.geolocation import GeolocationAccessStatus, Geolocator

    locator = Geolocator()
    if await Geolocator.request_access_async() != GeolocationAccessStatus.ALLOWED:
        raise PermissionError
    position = (
        await asyncio.wait_for(locator.get_geoposition_async(), 20)
    ).coordinate.point.position
    return position.latitude, position.longitude


def forecast(
    place: Place | None,
    locate_fn: Callable[[], tuple[float, float]] | None = None,
) -> dict[str, Any]:
    if place is not None:
        lat, lon = place.latitude, place.longitude
    elif locate_fn is not None:
        lat, lon = locate_fn()
    else:
        lat, lon = asyncio.run(windows_position())

    return cast(
        dict[str, Any],
        fetch_json(
            "https://api.open-meteo.com/v1/forecast",
            {
                "latitude": round(lat, 2),
                "longitude": round(lon, 2),
                "timezone": "auto",
                "current": "temperature_2m,apparent_temperature,weather_code,wind_speed_10m,is_day",
                "hourly": "temperature_2m,weather_code,is_day",
                "forecast_hours": 6,
                "wind_speed_unit": "ms",
            },
        ),
    )
