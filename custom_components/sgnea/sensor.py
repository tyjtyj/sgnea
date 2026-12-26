"""SG NEA 2-hour nowcast sensor, using the official data.gov.sg API."""
from datetime import timedelta
import logging

import requests
import voluptuous as vol

from homeassistant.components.sensor import PLATFORM_SCHEMA, SensorEntity
from homeassistant.const import CONF_NAME
import homeassistant.helpers.config_validation as cv
from homeassistant.util import dt as dt_util

from .const import CONF_AREA, DEFAULT_NAME, FORECAST_24H_URL, NOWCAST_URL

_LOGGER = logging.getLogger(__name__)

SCAN_INTERVAL = timedelta(minutes=5)
PARALLEL_UPDATES = 1
TIMEOUT = 10

PLATFORM_SCHEMA = PLATFORM_SCHEMA.extend(
    {
        vol.Required(CONF_AREA): cv.string,
        vol.Optional(CONF_NAME, default=DEFAULT_NAME): cv.string,
    }
)


def setup_platform(hass, config, add_entities, discovery_info=None):
    """Set up the nowcast sensor from YAML (legacy)."""
    add_entities([NeaNowcastSensor(config[CONF_NAME], config[CONF_AREA])], True)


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

    def _update_nowcast(self):
        item = _fetch(NOWCAST_URL)["items"][0]
        forecasts = {f["area"].lower(): f["forecast"].strip() for f in item["forecasts"]}
        if self._area.lower() not in forecasts:
            raise ValueError(f"no forecast for area '{self._area}'")
        forecast = forecasts[self._area.lower()]
        self._valid_until = dt_util.parse_datetime(item["valid_period"]["end"])
        self._attr_native_value = forecast
        self._attr_icon = _icon_for(forecast)
        self._attr_available = True

    def _update_24h(self):
        general = _fetch(FORECAST_24H_URL)["records"][0]["general"]
        self._attr_extra_state_attributes = {
            "24H Forecast": general["forecast"]["text"],
            "Temperature High": general["temperature"]["high"],
            "Temperature Low": general["temperature"]["low"],
        }
