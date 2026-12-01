"""Capture the complete official GeoBC food bank listing, keeping the last valid copy."""
from datetime import date, datetime, timezone
import json
from pathlib import Path
import re
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / 'web/data/directory.json'
LAYER = 'pub:WHSE_IMAGERY_AND_BASE_MAPS.GSR_FOOD_BANKS_SV'
SERVICE = 'https://openmaps.gov.bc.ca/geo/pub/ows'
CATALOGUE = 'https://catalogue.data.gov.bc.ca/dataset/food-banks'
LICENCE = 'https://www2.gov.bc.ca/gov/content/data/open-data/open-government-licence-bc'


def extract(payload):
    features = payload['features']
    if payload['type'] != 'FeatureCollection' or not features or int(payload['numberMatched']) != len(features):
        raise ValueError('Incomplete provincial feature collection')
    records = []
    seen = set()
    for feature in features:
        p = feature['properties']
        def field(key):
            return str(p.get(key) or '').strip()
        rid, name, city = field('SOURCE_DATA_ID'), field('FACILITY_NAME'), field('LOCALITY')
        if not re.fullmatch(r'[0-9]+',rid) or rid in seen or not name or not city:
            raise ValueError('Missing or duplicate location identity')
        seen.add(rid)
        website = field('WEBSITE_URL')
        if website:
            if '://' not in website:
                website = 'https://' + website
            url = urlsplit(website)
            if url.scheme not in ('https','http') or not url.hostname or url.username or url.password or any(c.isspace() for c in website):
                raise ValueError('Unexpected source website for ' + rid)
        stamp = field('DATE_UPDATED').removesuffix('Z')
        if stamp:
            date.fromisoformat(stamp)
        records.append(dict(id=rid, name=name, city=city, street=field('STREET_ADDRESS'),
                            phone=field('CONTACT_PHONE'), website=website, updated=stamp))
    return sorted(records, key=lambda rec:(rec['city'].casefold(),rec['name'].casefold()))


def main():
    url = SERVICE + '?' + urlencode(dict(service='WFS',version='2.0.0',request='GetFeature',
        typeNames=LAYER,outputFormat='application/json',propertyName=(
            'SOURCE_DATA_ID,FACILITY_NAME,LOCALITY,STREET_ADDRESS,CONTACT_PHONE,WEBSITE_URL,DATE_UPDATED')))
    with urlopen(Request(url,headers={'User-Agent':'CoolCode.ca Food Access Atlas directory refresh'}),timeout=90) as response:
        rows = extract(json.load(response))
    snapshot = dict(checked_at=datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z'),records=rows)
    temporary = SNAPSHOT.with_suffix('.tmp')
    temporary.write_text(json.dumps(snapshot,ensure_ascii=False,indent=2)+'\n')
    temporary.replace(SNAPSHOT)
    print(f'Saved {len(rows)} food bank contacts in {len(set(r["city"] for r in rows))} localities')


if __name__ == '__main__':
    main()
