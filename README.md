# Food Access Atlas

[Find a food bank in British Columbia](https://coolcode.ca/foodaccessatlas/). Search the provincial directory by community, organization or street. Show listings with a street address or website, phone the organization or check its linked site. The page includes the contacts in its HTML and works without JavaScript. Filters work locally after the page has loaded.

<!-- coolcode:guide -->
Find a B.C. food bank by community or organization. In the Lower Mainland guide, search Surrey to see the provincial listings and their phone numbers. Check the source record’s date and call to confirm intake and the pickup address. For another province or a missing listing, use the Food Banks Canada locator.
<!-- /coolcode:guide -->

## Source and coverage

Contains information licensed under the [Open Government Licence – British Columbia](https://www2.gov.bc.ca/gov/content/data/open-data/open-government-licence-bc). Source: Government of British Columbia, GeoBC, [Food Banks](https://catalogue.data.gov.bc.ca/dataset/food-banks), layer `WHSE_IMAGERY_AND_BASE_MAPS.GSR_FOOD_BANKS_SV`. Food Access Atlas is independent of the source publisher. This is a contact directory. A locality in the source identifies the listed organization, not a service boundary. The source provides no application requirements, appointment availability, confirmed opening hours or stock. Only the separate source street field is displayed; a mailing address or coordinates may not correspond to a distribution site. Older source websites can change. The [provincial](https://foodbanksbc.com/find-a-food-bank/) and [national](https://foodbankscanada.ca/find-a-food-bank/) associations maintain their own locators.

Each listing displays GeoBC’s record date. The separate “directory checked” date records our last successful download. Rechecking the file never advances a source record date. For Surrey Food Bank’s street address and SOURCES Langley’s phone number, the linked provider supplies a different value. The cards show that contact first and date the provider check. The original provincial values are retained in the raw snapshot. Review these exceptions in `web/reviewed.json`; an override applies only while its original ID, name, locality and specific conflicting field agree. Older HTTP provider links retain their published protocol; a bare domain is given an HTTPS scheme. No external maps, trackers or geolocation requests are required. CoolCode's shared first-party counter counts a tool open. The search terms and filter choices are not included in requests, URL parameters or browser storage. Following a provider link opens that provider's website.

## Refresh, test and publish

Python 3.11+ and Node 20+ suffice for a local build. The committed snapshot makes the build independent of the source and requires no API key. To refresh, run `python3 scripts/refresh.py` and examine `git diff -- web/data/directory.json`. The collector checks that GeoBC returned all matched features and validates source record IDs and dates before replacing the snapshot. The weekly Tuesday GitHub Action runs the same checks, commits the successful capture under the bot identity, and dispatches the Pages workflow. A failed download leaves the published data and its date intact. To refresh manually, use **Actions → Refresh B.C. food bank directory → Run workflow**.

Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v` and `python3 scripts/build.py`. For browser testing, install `tests/browser-requirements.txt` and Chromium via Playwright, then run `python3 tests/browser_smoke.py`. Preview using `python3 -m http.server 8000 --directory dist`. Push tested changes to `main`; GitHub Pages must use **GitHub Actions**. The Pages workflow publishes `dist/` after its checks pass. The weekly refresh and its inactivity guard both accept manual dispatch.

## Expand or customize

Edit `web/places.json` to add a selected-community guide. Give it a unique lowercase slug, a name, a list of official locality spellings, context specific to the area, and an authoritative link. Run the offline build and check `dist/places/<slug>/index.html` and `dist/sitemap.xml`. Regions are editorial starting points; the province-wide directory always includes all valid records regardless of this configuration. Keep a regional guide only if a meaningful set of source contacts exists. The generated `data/status.json` reports the successful check, counts and source date range from the selected snapshot. The hub can monitor it without retrieving the full dataset.
