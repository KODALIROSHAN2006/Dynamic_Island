"""Weather forecast widget renderer using centralized Light/Dark Apple tokens."""

from __future__ import annotations

import math
import time

from ...core.strings import LABELS as S
from ...core.strings import SKY
from .. import resources as res
from ..primitives import BackButton, Surface


def render_weather(c: Surface) -> None:
    u = c.u
    pal = c.pal
    BackButton(c)
    c.text(S["Weather"], 50, 9, 138, 30, 16, pal.text)
    c.button(
        "Place",
        206,
        10,
        132,
        28,
        u.cfg.place.name if u.cfg.place else S["Local"],
        color=pal.text,
    )
    report = u.coordinator.forecast
    if not u.cfg.weather_enabled:
        c.text("Choose a location to enable forecasts", 18, 75, c.w - 36, 34, 14, pal.second)
        return
    if not report.get("current"):
        c.text(S["Forecast" if report else "Waiting"], 18, 75, c.w - 36, 34, 14, pal.second)
        c.button("Try", 111, 135, 130, 34, color=pal.text)
        return

    row = report["current"]
    name = res.sky(row["weather_code"], bool(row.get("is_day", 1)))
    c.card(14, 46, c.w - 28, 72, r=16)
    c.glyph(
        name,
        56,
        82 + 2 * math.sin(time.monotonic() * 2) if u.motion else 82,
        58,
        weather=True,
    )
    c.text(f"{round(row['temperature_2m'])}°", 94, 52, 88, 60, 34, pal.text, fit=True)
    condition = "Mainly clear" if row["weather_code"] == 1 else SKY[name]
    c.text(condition, 196, 51, 134, 22, 16, pal.text, align="left", fit=True)
    c.text(
        f"{S['Feels']} {round(row['apparent_temperature'])}°",
        196,
        74,
        134,
        19,
        12,
        pal.second,
        "left",
    )
    c.text(
        f"{S['Wind']} {row['wind_speed_10m']} m/s",
        196,
        93,
        134,
        19,
        12,
        pal.second,
        "left",
    )
    hourly = report.get("hourly", {})
    for i, stamp in enumerate(hourly.get("time", [])[1:6], 1):
        if i >= min(
            len(hourly.get("temperature_2m", [])),
            len(hourly.get("weather_code", [])),
        ):
            break
        day = hourly.get("is_day", [])
        x = 14 + (i - 1) * 66
        c.card(x, 125, 60, 72, r=14)
        c.text(stamp[-5:], x, 128, 60, 16, 11, pal.second)
        c.glyph(
            res.sky(
                hourly["weather_code"][i],
                bool(day[i]) if i < len(day) else 6 <= int(stamp[11:13]) < 18,
            ),
            x + 30,
            160,
            26,
            weather=True,
        )
        c.text(f"{round(hourly['temperature_2m'][i])}°", x, 174, 60, 20, 14, pal.text)
