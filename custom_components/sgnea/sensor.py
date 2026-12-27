"""SG NEA 2-hour nowcast sensor.

Primary source: scrape the weather.gov.sg 2-hr nowcast and 24-hr
forecast pages. The data.gov.sg real-time API is retained solely as a
fallback: its nowcast has repeatedly lagged behind the official
weather.gov.sg publication and has at times been stale or unavailable,
so it is not suitable as the primary source.
"""
from datetime import datetime, timedelta
from html.parser import HTMLParser
import logging
import re
from zoneinfo import ZoneInfo

import requests

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import CONF_NAME
from homeassistant.util import dt as dt_util

from .const import (
    CONF_AREA,
    DEFAULT_NAME,
    FORECAST_24H_URL,
    NOWCAST_URL,
    WEATHER_GOV_24H_URL,
    WEATHER_GOV_URL,
)

_LOGGER = logging.getLogger(__name__)

SCAN_INTERVAL = timedelta(minutes=5)
PARALLEL_UPDATES = 1
TIMEOUT = 10
SGT = ZoneInfo("Asia/Singapore")
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0 Safari/537.36"
    )
}





async def async_setup_entry(hass, entry, async_add_entities):
    """Set up the nowcast sensor from a config entry (web UI)."""
    async_add_entities(
        [
            NeaNowcastSensor(
                entry.data.get(CONF_NAME, DEFAULT_NAME),
                entry.data[CONF_AREA],
                unique_id=entry.unique_id,
            )
        ],
        True,
    )


def _fetch(url):
    """Return the data part of a data.gov.sg response."""
    response = requests.get(url, timeout=TIMEOUT)
    response.raise_for_status()
    return response.json()["data"]


class _NowcastTableParser(HTMLParser):
    """Collect table rows (list of cell texts) from the nowcast page."""

    def __init__(self):
        super().__init__()
        self.rows = []
        self._row = None
        self._cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._cell is not None:
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if self._row:
                self.rows.append(self._row)
            self._row = None

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)


def _parse_weather_gov(html):
    """Return ({area_lower: forecast}, valid_until) from the scraped page."""
    parser = _NowcastTableParser()
    parser.feed(html)
    forecasts = {}
    for row in parser.rows:
        if len(row) >= 2 and row[0] and row[1] and row[0].lower() != "town":
            forecasts[row[0].lower()] = row[1].strip().title()
    if not forecasts:
        raise ValueError("no nowcast table found on weather.gov.sg page")

    valid_until = None
    match = re.search(
        r"(\d{1,2})\.(\d{2})\s*([ap]m)\s+to\s+(\d{1,2})\.(\d{2})\s*([ap]m)",
        html,
        re.IGNORECASE,
    )
    if match:
        now = datetime.now(SGT)

        def _at(hour, minute, ampm):
            hour = int(hour) % 12 + (12 if ampm.lower() == "pm" else 0)
            return now.replace(
                hour=hour, minute=int(minute), second=0, microsecond=0
            )

        start = _at(match.group(1), match.group(2), match.group(3))
        valid_until = _at(match.group(4), match.group(5), match.group(6))
        if valid_until <= start:
            valid_until += timedelta(days=1)
    return forecasts, valid_until


class _TextParser(HTMLParser):
    """Collect visible text chunks from a page."""

    def __init__(self):
        super().__init__()
        self.chunks = []

    def handle_data(self, data):
        text = " ".join(data.split())
        if text:
            self.chunks.append(text)


def _parse_weather_gov_24h(html):
    """Return (forecast_text, temp_high, temp_low) from the 24-hr page."""
    parser = _TextParser()
    parser.feed(html)
    forecast = None
    for index, chunk in enumerate(parser.chunks):
        if chunk.lower() == "24-hour forecast":
            # The forecast sentence follows the heading, but short label
            # chunks (e.g. "Forecast") may sit between them; take the
            # first sentence-length chunk after the heading.
            for candidate in parser.chunks[index + 1 : index + 6]:
                if len(candidate) > 30:
                    forecast = candidate
                    break
            if forecast:
                break
    temps = re.findall(r"(\d+)\s*°C", " ".join(parser.chunks))
    if not forecast or len(temps) < 2:
        raise ValueError("no 24-hour forecast found on weather.gov.sg page")
    high, low = int(temps[0]), int(temps[1])
    if high < low:
        raise ValueError(f"implausible temperatures high={high} low={low}")
    return forecast, high, low


def _icon_for(forecast):
    """Pick an icon for a forecast text."""
    text = forecast.lower()
    for word, icon in (
        ("thunder", "mdi:weather-lightning-rainy"),
        ("heavy", "mdi:weather-pouring"),
        ("rain", "mdi:weather-rainy"),
        ("shower", "mdi:weather-rainy"),
        ("drizzle", "mdi:weather-rainy"),
        ("haz", "mdi:weather-hazy"),
        ("mist", "mdi:weather-fog"),
        ("fog", "mdi:weather-fog"),
        ("wind", "mdi:weather-windy"),
        ("partly cloudy (night)", "mdi:weather-night-partly-cloudy"),
        ("partly cloudy", "mdi:weather-partly-cloudy"),
        ("cloudy", "mdi:weather-cloudy"),
        ("overcast", "mdi:weather-cloudy"),
        ("night", "mdi:weather-night"),
    ):
        if word in text:
            return icon
    return "mdi:weather-sunny"


class NeaNowcastSensor(SensorEntity):
    """Two-hour forecast for one area of Singapore."""

    def __init__(self, name, area, unique_id=None):
        """Initialize the sensor."""
        self._attr_name = name
        self._attr_unique_id = unique_id
        self._area = area.strip()
        self._attr_available = False
        self._attr_extra_state_attributes = {}
        self._valid_until = None
        self._warned = False

    def update(self):
        """Fetch the latest forecast."""
        try:
            self._update_nowcast()
            self._warned = False
        except (requests.RequestException, KeyError, IndexError, TypeError, ValueError) as err:
            if not self._warned:
                _LOGGER.warning("Unable to update the NEA nowcast: %r", err)
                self._warned = True
            # Keep the last forecast only while it is still valid.
            if self._valid_until is None or dt_util.utcnow() > self._valid_until:
                self._attr_available = False

        try:
            self._update_24h()
        except (requests.RequestException, KeyError, IndexError, TypeError, ValueError) as err:
            _LOGGER.debug("Unable to update the NEA 24-hour forecast: %r", err)

    def _set_forecast(self, forecast, valid_until, source):
        self._valid_until = valid_until
        self._attr_native_value = forecast
        self._attr_icon = _icon_for(forecast)
        self._attr_available = True
        self._attr_extra_state_attributes = {
            **self._attr_extra_state_attributes,
            "Source": source,
        }

    def _update_nowcast(self):
        try:
            self._update_nowcast_scrape()
        except (requests.RequestException, ValueError) as err:
            _LOGGER.debug(
                "weather.gov.sg scrape failed (%r), falling back to data.gov.sg API",
                err,
            )
            self._update_nowcast_api()

    def _update_nowcast_scrape(self):
        response = requests.get(WEATHER_GOV_URL, headers=HEADERS, timeout=TIMEOUT)
        response.raise_for_status()
        forecasts, valid_until = _parse_weather_gov(response.text)
        if self._area.lower() not in forecasts:
            raise ValueError(f"no forecast for area '{self._area}'")
        if valid_until is None:
            valid_until = dt_util.utcnow() + timedelta(hours=2)
        self._set_forecast(
            forecasts[self._area.lower()], valid_until, "weather.gov.sg"
        )

    def _update_nowcast_api(self):
        item = _fetch(NOWCAST_URL)["items"][0]
        forecasts = {f["area"].lower(): f["forecast"].strip() for f in item["forecasts"]}
        if self._area.lower() not in forecasts:
            raise ValueError(f"no forecast for area '{self._area}'")
        self._set_forecast(
            forecasts[self._area.lower()],
            dt_util.parse_datetime(item["valid_period"]["end"]),
            "data.gov.sg",
        )

    def _update_24h(self):
        try:
            self._update_24h_scrape()
        except (requests.RequestException, ValueError) as err:
            _LOGGER.debug(
                "weather.gov.sg 24h scrape failed (%r), "
                "falling back to data.gov.sg API",
                err,
            )
            self._update_24h_api()

    def _set_24h(self, forecast, high, low, source):
        self._attr_extra_state_attributes = {
            **self._attr_extra_state_attributes,
            "24H Forecast": forecast,
            "Temperature High": high,
            "Temperature Low": low,
            "24H Source": source,
        }

    def _update_24h_scrape(self):
        response = requests.get(
            WEATHER_GOV_24H_URL, headers=HEADERS, timeout=TIMEOUT
        )
        response.raise_for_status()
        forecast, high, low = _parse_weather_gov_24h(response.text)
        self._set_24h(forecast, high, low, "weather.gov.sg")

    def _update_24h_api(self):
        general = _fetch(FORECAST_24H_URL)["records"][0]["general"]
        self._set_24h(
            general["forecast"]["text"],
            general["temperature"]["high"],
            general["temperature"]["low"],
            "data.gov.sg",
        )
