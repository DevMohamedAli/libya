# Libya in one place (ليبيا في مكان واحد)

Public Libyan data on one Arabic site: steps, papers and fees of government services, a customs duty calculator, local market prices, official Central Bank exchange rates since 2020, weather, public health facilities and links to government services. Personal project, not a government site.

**Status:** live at https://devmohamedali.github.io/libya/ . Open data (JSON and SQLite) at https://devmohamedali.github.io/libya/data/

![Home](docs/screenshots/desktop-01.png)

## What it does

- **Search box** on the home page across goods, currencies, municipalities and services.
- **Government services:** 47 procedures, each with its papers, steps and fees, and a checklist that remembers what you already prepared (stored in the browser).
- **Customs calculator:** search the 2022 tariff (5,932 items) by name or HS code, enter the value and shipping, pick the currency, and get the duty in dinars. Handles exempt items, banned items and the Arab-origin rate.
- **Prices:** local market price bulletin, with the items that changed most.
- **Exchange rates:** official Central Bank buy and sell rates, a converter, and a chart for one month, one year or since 2020 (mouse and keyboard).
- **Weather:** three-day forecast per city.
- **Health:** public hospitals, health centres and blood banks by municipality.
- **Data:** every dataset as JSON plus the whole SQLite file.
- Each page shows the date of its data and warns when the data is old. A source that fails changes nothing; the last good data stays.

| Customs calculator (mobile) | Exchange rates |
|---|---|
| ![Customs](docs/screenshots/mobile-04.png) | ![Rates](docs/screenshots/desktop-06.png) |

## How it works

`collect.py` reads the public sources into `data/libya.sqlite`. `build.py` writes static pages and JSON files to `public/`. Python standard library only, no framework, no build tools.

## Run it locally

Needs Python 3.11 or newer.

```
git clone https://github.com/DevMohamedAli/libya
cd libya
python build.py                 # builds public/ from the data in data/libya.sqlite
```

The pages use the `/libya/` base path, as on GitHub Pages. `tests/test_all.py` starts a small local server that serves `public/` at `/libya/`; the same few lines of `http.server` (map `/libya/` to `public/`) are the easiest way to browse the pages by hand.

To fetch fresh data first (needs internet):

```
python collect.py --full        # first time: also the health lists and the old exchange rates
python collect.py               # later runs
```

Tests (need `pip install playwright` and `playwright install chromium`):

```
python -X utf8 tests/test_all.py <folder for pictures>
```

`sh publish.sh` collects, builds and publishes by hand.

## Sources

| Data | Source |
|---|---|
| Prices | Libya Trade Network, local price bulletin |
| Exchange rates | Central Bank of Libya and its files on the open data portal |
| Government procedures | Ejraat, the national procedures portal |
| Customs tariff 2022 | Libyan Customs |
| Health facilities | Health Information and Documentation Center, Libya open data portal |
| Weather | Open-Meteo, CC BY 4.0 |

The data belongs to the bodies that published it. Name the source when you use it. Only public pages and files are read; nothing behind a sign-in.
