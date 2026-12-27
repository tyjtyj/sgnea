"""Constants for the SGNEA NowCast integration."""

DOMAIN = "sgnea"
CONF_AREA = "area"
DEFAULT_NAME = "SGNEA NowCast"

WEATHER_GOV_URL = "https://www.weather.gov.sg/weather-forecast-2hrnowcast-2/"
WEATHER_GOV_24H_URL = "https://www.weather.gov.sg/weather-forecast-24hrforecast/"

BASE_URL = "https://api-open.data.gov.sg/v2/real-time/api/"
NOWCAST_URL = BASE_URL + "two-hr-forecast"
FORECAST_24H_URL = BASE_URL + "twenty-four-hr-forecast"

# Area names as returned by the data.gov.sg two-hr-forecast API.
AREAS = [
    "Ang Mo Kio",
    "Bedok",
    "Bishan",
    "Boon Lay",
    "Bukit Batok",
    "Bukit Merah",
    "Bukit Panjang",
    "Bukit Timah",
    "Central Water Catchment",
    "Changi",
    "Choa Chu Kang",
    "City",
    "Clementi",
    "Geylang",
    "Hougang",
    "Jalan Bahar",
    "Jurong East",
    "Jurong Island",
    "Jurong West",
    "Kallang",
    "Lim Chu Kang",
    "Mandai",
    "Marine Parade",
    "Novena",
    "Pasir Ris",
    "Paya Lebar",
    "Pioneer",
    "Pulau Tekong",
    "Pulau Ubin",
    "Punggol",
    "Queenstown",
    "Seletar",
    "Sembawang",
    "Sengkang",
    "Sentosa",
    "Serangoon",
    "Southern Islands",
    "Sungei Kadut",
    "Tampines",
    "Tanglin",
    "Tengah",
    "Toa Payoh",
    "Tuas",
    "Western Islands",
    "Western Water Catchment",
    "Woodlands",
    "Yishun",
]
