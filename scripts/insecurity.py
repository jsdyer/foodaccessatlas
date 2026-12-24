"""Keep the full annual food security cube, including revisions and flags."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile
import csv
import io
import json
import time

URL = 'https://www150.statcan.gc.ca/n1/tbl/csv/13100834-eng.zip'
OUT = Path(__file__).resolve().parents[1]/'web/data/insecurity.json'


def decode(raw):
    with ZipFile(io.BytesIO(raw)) as z:
        body = z.read('13100834.csv')
        meta = z.read('13100834_MetaData.csv')
    source = csv.DictReader(io.StringIO(body.decode('utf-8-sig')))
    values = {}
    geos, groups, levels, years = [], [], [], []
    for r in source:
        year, geo = r['REF_DATE'], r['GEO']
        group, level = r['Economic family type'], r['Household food security status']
        for key, items in ((geo,geos),(group,groups),(level,levels),(year,years)):
            if key not in items:
                items.append(key)
        if len(year)!=4 or not year.isdigit() or r['SCALAR_FACTOR']!='units':
            raise ValueError('Review reference year or scalar')
        key = (year,geo,group,level)
        unit = ['Percentage of persons','Number of persons'].index(r['Statistics'])
        flag = r['STATUS']
        pair = values.setdefault(key,[None,None])
        if flag not in ('A','B','C','D','E','F') or bool(r['VALUE'])==(flag=='F') or pair[unit] is not None:
            raise ValueError('Review duplicate or suppressed estimate')
        val = (int if unit else float)(r['VALUE']) if r['VALUE'] else None
        if val is not None and not (0<=val<=(100_000_000 if unit else 100)):
            raise ValueError('Invalid estimate')
        pair[unit] = [val,flag,r['VECTOR']]
    if len(values)<14280 or len(values)!=len(years)*len(geos)*len(groups)*len(levels):
        raise ValueError('Incomplete annual cube')
    # Tuple order is year, geography, economic family, security level. Each
    # observation includes both estimates with separate flags and vector IDs.
    cells = []
    for k,pair in sorted(values.items()):
        if None in pair:
            raise ValueError('Missing estimate pair')
        y,g,f,l=k
        cells.append([y,geos.index(g),groups.index(f),levels.index(l),*pair[0],*pair[1]])
    digest=sha256(body+b'\0'+meta).hexdigest()
    return dict(years=sorted(years),geos=geos,groups=groups,levels=levels,cells=cells,sha256=digest)


def merge(book, edition, stamp):
    prior=book['editions']
    if prior:
        for key in ('years','geos','groups','levels'):
            if set(prior[-1][key])-set(edition[key]):
                raise ValueError('Previously recorded categories disappeared')
    if not prior or prior[-1]['sha256']!=edition['sha256']:
        prior.append(dict(edition,captured=stamp))
    book.update(checked_at=stamp,source=URL,latest=max(edition['years']),count=len(edition['cells'])*2)
    return book


def refresh():
    for n in range(3):
        try:
            with urlopen(Request(URL,headers={'User-Agent':'CoolCode Food Access Atlas (+https://coolcode.ca/foodaccessatlas/)'}),timeout=75) as response:
                edition=decode(response.read())
            break
        except OSError:
            if n==2:
                raise
            time.sleep(5)
    book=json.loads(OUT.read_text()) if OUT.exists() else {'editions':[]}
    merge(book,edition,datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
    tmp=OUT.with_suffix('.tmp')
    tmp.write_text(json.dumps(book,ensure_ascii=False,separators=(',',':'))+'\n')
    tmp.replace(OUT)
    print(book['count'],'estimates through',book['latest'])


if __name__=='__main__':
    refresh()
