# SGNEA home-assistant

Home Assistant custom component for the Singapore 2-hour nowcast.

## Data source

The primary source is the official [weather.gov.sg](https://www.weather.gov.sg)
2-hr nowcast and 24-hr forecast pages, which are scraped directly. The
[data.gov.sg](https://data.gov.sg) real-time API is retained solely as a
fallback, used only when the weather.gov.sg pages cannot be retrieved or
parsed.

This ordering is deliberate. In practice, the data.gov.sg nowcast has
repeatedly lagged behind the official weather.gov.sg publication, and its
data has at times been stale or unavailable. It is therefore not suitable as
the primary source for a time-sensitive nowcast, but it remains a useful
safety net so the sensor keeps reporting instead of going unavailable.

The `Source` and `24H Source` attributes show which source supplied the
current forecast and the 24-hour attributes respectively. No API key is
needed for either source.

## Installation

Add `https://github.com/tyjtyj/sgnea` as a HACS custom repository, install
sgnea, and restart Home Assistant.

## Setup (web UI)

Settings → Devices & services → Add integration → **SGNEA NowCast**, then pick
your location from the dropdown (47 areas). Add it again for another location.

The sensor state is the 2-hour forecast text, with `24H Forecast`,
`Temperature High` and `Temperature Low` attributes.

> **Breaking change:** legacy YAML setup (`sensor: - platform: sgnea`) is no
> longer supported. Remove the YAML block, add the integration via the web UI
> above, and restart Home Assistant.

Location list: Ang Mo Kio, Bedok, Bishan, Boon Lay, Bukit Batok, Bukit Merah,
Bukit Panjang, Bukit Timah, Central Water Catchment, Changi, Choa Chu Kang,
City, Clementi, Geylang, Hougang, Jalan Bahar, Jurong East, Jurong Island,
Jurong West, Kallang, Lim Chu Kang, Mandai, Marine Parade, Novena, Pasir Ris,
Paya Lebar, Pioneer, Pulau Tekong, Pulau Ubin, Punggol, Queenstown, Seletar,
Sembawang, Sengkang, Sentosa, Serangoon, Southern Islands, Sungei Kadut,
Tampines, Tanglin, Tengah, Toa Payoh, Tuas, Western Islands,
Western Water Catchment, Woodlands, Yishun.
