# ليبيا في مكان واحد

خطوات وأوراق ورسوم 47 خدمة حكومية، وحاسبة جمارك، وأسعار السلع، وسعر الصرف الرسمي، والطقس، والمرافق الصحية، وروابط الخدمات الحكومية في ليبيا.

Public Libyan data in one place: papers, steps and fees of 47 government services, a customs duty calculator, local market prices, official exchange rates since 2020, weather, public health facilities and government service links. Personal project, not a government site.

- Pages: https://devmohamedali.github.io/libya/
- JSON files and the SQLite database: https://devmohamedali.github.io/libya/data/

## How it works

`collect.py` reads the public sources into `data/libya.sqlite`. `build.py` writes the pages and JSON files to `public/`. GitHub Actions runs both three times a day and publishes the result. Python standard library only.

```
python collect.py --full   # first time: also the health lists and the old exchange rates
python build.py
python tests/test_all.py pictures   # needs playwright
```

`sh publish.sh` does the same by hand, without GitHub Actions.

A source that fails changes nothing: the last good data stays, and the page shows its date.

## Sources

| Data | Source |
|---|---|
| Prices | [Libya Trade Network, local price bulletin](https://lpi.ltnet.gov.ly/) |
| Exchange rates | [Central Bank of Libya](https://cbl.gov.ly/currency-exchange-rates/) and its files on the open data portal |
| Government procedures | [Ejraat, the national procedures portal](https://ejraat.gov.ly/) |
| Customs tariff 2022 | [Libyan Customs](https://customs.gov.ly/legislation/tariff/) |
| Health facilities | Health Information and Documentation Center, [Libya open data portal](https://opendata.gia.gov.ly/) |
| Weather | [Open-Meteo](https://open-meteo.com/), CC BY 4.0 |

The data belongs to the bodies that published it. Name the source when you use it. Only public pages and files are read; nothing behind a sign-in.
