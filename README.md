# SGNEA home-assistant

Home Assistant custom component for the Singapore 2-hour nowcast. It scrapes
the weather.gov.sg 2-hr nowcast page first and falls back to the official
data.gov.sg real-time API (no API key needed) if the scrape fails. The
`Source` attribute shows which one supplied the current forecast; the 24-hour
forecast attributes come from data.gov.sg.

## Installation

Add `https://github.com/tyjtyj/sgnea` as a HACS custom repository, install
sgnea, and restart Home Assistant.

## Setup (web UI)

Settings → Devices & services → Add integration → **SGNEA NowCast**, then pick
your location from the dropdown (47 areas). Add it again for another location.

The sensor state is the 2-hour forecast text, with `24H Forecast`,
`Temperature High` and `Temperature Low` attributes.

> Migrating from YAML? Add the integration in the UI first, then remove the
> YAML `sensor: - platform: sgnea` block and restart, otherwise you will get
> a duplicate sensor.

## Legacy YAML setup

Still supported:

```yaml
sensor:
  - platform: sgnea
    name: 'SGNEA NowCast'
    area: 'Jurong West'
```

Location list: Ang Mo Kio, Bedok, Bishan, Boon Lay, Bukit Batok, Bukit Merah,
Bukit Panjang, Bukit Timah, Central Water Catchment, Changi, Choa Chu Kang,
City, Clementi, Geylang, Hougang, Jalan Bahar, Jurong East, Jurong Island,
Jurong West, Kallang, Lim Chu Kang, Mandai, Marine Parade, Novena, Pasir Ris,
Paya Lebar, Pioneer, Pulau Tekong, Pulau Ubin, Punggol, Queenstown, Seletar,
Sembawang, Sengkang, Sentosa, Serangoon, Southern Islands, Sungei Kadut,
Tampines, Tanglin, Tengah, Toa Payoh, Tuas, Western Islands,
Western Water Catchment, Woodlands, Yishun.
