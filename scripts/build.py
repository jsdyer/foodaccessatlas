"""Render the checked directory and selected regional guides without network access."""
from datetime import date
from html import escape
import json
from pathlib import Path
import re
import shutil
from string import Template
import tempfile
from xml.etree import ElementTree as ET

from refresh import ROOT, CATALOGUE, LICENCE
from search_metadata import add_search_metadata

HOST = 'https://coolcode.ca'
BC = 'https://foodbanksbc.com/find-a-food-bank/'
CANADA = 'https://foodbankscanada.ca/find-a-food-bank/'


def date_label(value):
    return date.fromisoformat(value[:10]).strftime('%B %d, %Y').replace(' 0', ' ')


def navigation(groups, prefix):
    return ''.join(f'<a href="{prefix}/places/{g["slug"]}/">{escape(g["name"])}</a>' for g in groups)


def view_record(record, overrides):
    row = dict(record)
    item = overrides.get(row['id'])
    if item and row['name'] == item['name'] and row['city'] == item['city']:
        applied = {}
        for field, change in item['fields'].items():
            if row[field] == change['archive']:
                row[field] = change['value']
                applied[field] = change
        if applied:
            row['review'] = dict(item, fields=applied)
    return row


PROVINCES = dict(AB='Alberta', BC='British Columbia', MB='Manitoba', NB='New Brunswick',
                 NL='Newfoundland and Labrador', NT='Northwest Territories', NS='Nova Scotia',
                 NU='Nunavut', ON='Ontario', PE='Prince Edward Island', QC='Quebec',
                 SK='Saskatchewan', YT='Yukon')


def checked_contacts(records):
    from urllib.parse import urlsplit
    ids = set()
    for r in records:
        url = urlsplit(r['website'])
        if (not re.fullmatch('local-[a-z0-9-]+', r['id']) or r['id'] in ids
                or r['province'] not in PROVINCES or r['province'] == 'BC'
                or not all(r[k].strip() for k in ('city','name','note'))
                or url.scheme != 'https' or not url.hostname
                or not re.fullmatch(r'211|[0-9]{3}-[0-9]{3}-[0-9]{4}', r['phone'])):
            raise ValueError('Invalid or duplicate reviewed contact ' + r['id'])
        date.fromisoformat(r['checked'])
        ids.add(r['id'])
    if not ids:
        raise ValueError('Missing reviewed contacts')
    return records


def card(row, roles=None):
    rid, city, name, phone, street, website = [row[k] for k in ('id','city','name','phone','street','website')]
    review = row.get('review')
    link = review['url'] if review else website
    digits = re.sub(r'\D', '', phone)
    province = row.get('province', 'BC')
    role = (roles or {}).get(rid, 'referral' if digits == '211' else 'provider')
    caption = {'meals':'Meal program contact', 'provider':'Food support contact',
               'referral':'Local referral', 'regional-referral':'Province-wide referral'}[role]
    if province != 'BC' and digits == '211':
        call = '<a class="call" href="tel:211">Call 211 locally for a referral</a>'
    elif len(digits) == 10:
        call = f'<a class="call" href="tel:+1{digits}">Call {escape(phone)}</a>'
    elif phone:
        call = '<span>Phone: ' + escape(phone) + '</span>'
    else:
        call = '<span>No phone listed</span>'
    if link:
        call += f'<a href="{escape(link)}" rel="external noreferrer">' + ('Source and details' if province != 'BC' else 'Provider contact page' if review else 'Listed website') + '</a>'
    location = escape(street) if street else 'Call to confirm the pickup address.'
    label = 'Provincial record ' + date_label(row['updated']) if row.get('updated') else 'Provincial record date unavailable'
    note = ''
    if review:
        labels = {'street':'street address','phone':'phone','website':'website'}
        changed = ' and '.join(labels[field] for field in review['fields']).capitalize()
        extra = ' ' + escape(review['note']) if review.get('note') else ''
        note = f'<p class="note">{changed} from the <a href="{escape(review["url"])}">provider</a>, checked {date_label(review["reviewed"])}.{extra}</p>'
    if province != 'BC':
        label = 'Source reviewed ' + date_label(row['checked'])
        location = escape(row['note']) + (' Listed address · ' + escape(street) if street else '')
    aliases = {'PE':'PEI', 'NT':'NWT', 'NL':'Newfoundland Labrador', 'QC':'Québec'}
    terms = escape(' '.join((name,city,street,province,PROVINCES[province],aliases.get(province,''))), quote=True)
    return (f'<li class="card" id="site-{rid}" data-province="{province}" data-kind="{role}" data-city="{escape(city)}" data-terms="{terms}" data-street="{"yes" if street else "no"}" '
            f'data-website="{"yes" if link else "no"}"><span class="city">{escape(city)} · {province} · {caption}</span><h3>{escape(name)}</h3>'
            f'<p>{location}</p><div class="actions">{call}</div>{note}<p class="date">{label}</p></li>')


def validated_groups(config):
    names = set()
    for group in config:
        slug = group['slug']
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',slug) or slug in names or not group['cities'] or not group['source_url'].startswith('https://'):
            raise ValueError('Invalid regional guide ' + slug)
        names.add(slug)
    return config


def add_tool_navigation(site):
    """Include the shared finder on standalone pages that lack the hub header."""
    script = '<script defer src="/assets/tool-finder.js" referrerpolicy="no-referrer"></script>'
    shared = ("/assets/tool-metrics.js", "/assets/tool-layout.js", "/assets/page-views.js",
              "/assets/tool-finder.js", "data-no-coolcode-layout")
    for path in site.rglob("*.html"):
        html = path.read_text(encoding="utf-8")
        if any(marker in html for marker in shared):
            continue
        if re.search(r"""http-equiv\s*=\s*["']?refresh""", html, re.I):
            continue
        updated = re.sub(r"</head\s*>", script + "\n</head>", html, count=1, flags=re.I)
        if updated != html:
            path.write_text(updated, encoding="utf-8")


def build(root=ROOT):
    web, out = root/'web', root/'dist'
    tool = json.loads((root/'tool.json').read_text())
    data = json.loads((web/'data/directory.json').read_text())
    corrections = json.loads((web/'reviewed.json').read_text())
    rows = [view_record(row, corrections) for row in data['records']]
    contacts = checked_contacts(json.loads((web/'data/contacts.json').read_text()))
    roles = json.loads((web/'contact-roles.json').read_text())
    if not set(roles).issubset(r['id'] for r in contacts) or not set(roles.values()).issubset(
            {'meals', 'referral', 'regional-referral'}):
        raise ValueError('Review the IDs and roles in contact-roles.json')
    combined = sorted(rows + contacts, key=lambda r:(r['city'].casefold(),r['name']))
    config = validated_groups(json.loads((web/'places.json').read_text()))
    groups = [dict(g, rows=[r for r in rows if r['city'] in g['cities']]) for g in config]
    groups = [g for g in groups if g['rows']]
    checked = date_label(data['checked_at'])
    dates = sorted({r['updated'] for r in rows if r['updated']})
    date_range = 'unavailable' if not dates else ' to '.join(date_label(d) for d in dict.fromkeys((dates[0],dates[-1])))
    base_url = tool['url']
    all_url = HOST + base_url
    template = Template((web/'index.html').read_text())
    pages = []
    with tempfile.TemporaryDirectory() as work:
        stage = Path(work)
        for name in ('style.css','mark.svg','model.mjs','app.mjs'):
            shutil.copyfile(web/name, stage/name)
        (stage/'data').mkdir()
        shutil.copyfile(web/'data/contacts.json', stage/'data/contacts.json')
        public_records = []
        for row in rows:
            contact = dict(row)
            review = contact.pop('review', None)
            if review:
                contact['website'] = review['url']
                contact['provider_review'] = dict(source=review['url'], checked=review['reviewed'],
                                                  fields=list(review['fields']))
                if review.get('note'):
                    contact['provider_review']['note'] = review['note']
            public_records.append(contact)
        public_snapshot = dict(checked_at=data['checked_at'], source=CATALOGUE, license=LICENCE, records=public_records)
        (stage/'data/directory.json').write_text(json.dumps(public_snapshot,ensure_ascii=False,indent=2)+'\n')
        status = dict(checked_at=data['checked_at'], count=len(rows), localities=len({r['city'] for r in rows}),
                      oldest_record_date=dates[0] if dates else None, latest_record_date=dates[-1] if dates else None)
        (stage/'data/status.json').write_text(json.dumps(status,indent=2)+'\n')
        def save(path, content, title, description, datasets=()):
            pt = dict(tool, url=base_url+path, title=title, description=description)
            folder = stage/path
            folder.mkdir(parents=True, exist_ok=True)
            (folder/'index.html').write_text(add_search_metadata(content,pt,datasets=datasets))
            pages.append(HOST+pt['url'])
        def directory(path, title, heading, lead, selection, desc, prefix, datasets=()):
            links = f'<a href="{prefix}/places/across-canada/">Selected contacts outside B.C.</a>' + navigation(groups,prefix)
            provinces = sorted({r.get('province','BC') for r in selection},key=PROVINCES.get)
            options = ''.join(f'<option value="{code}">{PROVINCES[code]}</option>' for code in provinces)
            selector = ('<label for="province">Province or territory</label><select id="province">'
                        '<option value="">All listed regions</option>' + options + '</select>') if len(provinces)>1 else ''
            if path:
                links += f'<a href="{prefix}/">All contacts</a>'
            rendered = template.substitute(title=escape(title), description=escape(desc), heading=escape(heading), lead=lead,
                        base=prefix, list_heading='Search these contacts' if path else 'Search the directory',
                        selector=selector, count=f'{len(selection)} food support contacts', cards=''.join(card(r,roles) for r in selection),
                        guides=links, checked=checked, dates=date_range)
            save(path,rendered,title,desc,datasets)
        dataset = {'@type':'Dataset','@id':all_url+'#directory','name':'British Columbia food bank contact directory',
                   'description':'Government of British Columbia food bank contacts, grouped by the locality listed in each record.',
                   'creator':{'@type':'Organization','name':'Government of British Columbia'},'license':LICENCE,'isBasedOn':CATALOGUE,
                   'spatialCoverage':'British Columbia, Canada'}
        directory('','Canadian food bank contacts and local referrals','Find food help near you',
                  f'Search {len(rows)} B.C. listings and {len(contacts)} selected contacts elsewhere in Canada. Call first to confirm service areas and pickup details. Some numbers connect you to a referral service.',
                  combined,tool['description'],'.',(dataset,))
        outside = 'Selected food support contacts outside British Columbia'
        directory('places/across-canada/',outside,outside,
                  'Choose a province or territory for selected local numbers, referral services and meal programs. Each listing has its own source and review date. Call before visiting.',
                  sorted(contacts,key=lambda r:r['city']), 'Find local food support phone numbers and referral lines outside B.C. Check the listed source and call before visiting.', '../..')
        for g in groups:
            title = f'{g["name"]} food bank contacts'
            desc = f'Phone numbers and listed addresses for {len(g["rows"])} food bank contacts in selected {g["name"]} communities.'
            lead = escape(g['note']) + ' <a href="' + escape(g['source_url']) + '">' + escape(g['source_name']) + '</a>.'
            directory(f'places/{g["slug"]}/',title,title,lead,g['rows'],desc,'../..')
        summary = ''.join(f'<li class="card"><h2><a href="./{g["slug"]}/">{escape(g["name"])}</a></h2>'
             f'<p>{len(g["rows"])} contacts in {len(set(r["city"] for r in g["rows"]))} listed communities · '
             f'{escape(", ".join(sorted(set(r["city"] for r in g["rows"]))))}</p></li>' for g in groups)
        title = 'Food support contacts by region'
        desc = 'Find selected Canadian food support contacts or browse regional B.C. guides. Call first to confirm service areas and intake.'
        index = f"""<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · Food Access Atlas</title><meta name="description" content="{desc}"><link rel="icon" type="image/svg+xml" href="../mark.svg"><link rel="stylesheet" href="../style.css"></head><body><header><div class="inner"><a href="https://coolcode.ca/">CoolCode.ca</a> / <a href="../">Food Access Atlas</a></div></header><main class="inner"><div class="intro"><h1>{title}</h1><p class="lead">{desc}</p><p data-coolcode-commitments><small>No CoolCode account · No ads · <a href="/about/#our-commitments">How CoolCode works</a></small></p></div><p class="lead"><a href="./across-canada/">Browse {len(contacts)} selected contacts outside B.C.</a> or <a href="../">search all listings</a>.</p><h2>B.C. regional guides</h2><p>These guides cover selected localities from the {len(rows)} B.C. contacts checked {checked}.</p><ul class="list">{summary}</ul><p class="lead">For help elsewhere, use the <a href="{CANADA}">national food bank locator</a>.</p></main></body></html>"""
        save('places/',index,title,desc)
        history=web/'food-insecurity'
        shutil.copytree(history, stage/'food-insecurity')
        shutil.copyfile(web/'data/insecurity.json',stage/'data/insecurity.json')
        save('food-insecurity/',(history/'index.html').read_text(),'Food insecurity by province and economic family type',
             'Compare annual Canadian Income Survey estimates for people living in food-insecure households.',
             ({'@type':'Dataset','@id':all_url+'food-insecurity/#survey','name':'Food insecurity by economic family type',
               'creator':{'@type':'Organization','name':'Statistics Canada'},
               'isBasedOn':'https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1310083401'},))
        ns='http://www.sitemaps.org/schemas/sitemap/0.9'
        sitemap = ET.Element('urlset',xmlns=ns)
        for url in pages:
            ET.SubElement(ET.SubElement(sitemap,'url'),'loc').text=url
        ET.ElementTree(sitemap).write(stage/'sitemap.xml',encoding='utf-8',xml_declaration=True)
        add_tool_navigation(stage)
        (stage/'.nojekyll').touch()
        if out.is_symlink():
            raise ValueError('dist cannot be a symlink')
        if out.exists():
            shutil.rmtree(out)
        shutil.copytree(stage,out)
    print(f'Built {len(pages)} pages for {len(rows)} provincial food bank records')


if __name__ == '__main__':
    build()
