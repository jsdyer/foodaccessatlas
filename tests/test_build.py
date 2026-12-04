import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build import build, ROOT, view_record, checked_contacts, card
from refresh import extract


class DirectoryTests(unittest.TestCase):
    def test_extra_contact_validation_and_provenance(self):
        item = dict(id='local-example',province='ON',city='Example',name='Referral',
                    phone='211',street='',note='Ask for a local provider.',
                    website='https://example.org/',checked='2026-11-01')
        self.assertIn('tel:211', card(checked_contacts([item])[0]))
        self.assertIn('Source reviewed November 1, 2026', card(item))
        with self.assertRaises(ValueError):
            checked_contacts([item,item])
        for change in [dict(website='javascript:alert(1)'),dict(province='BC'),
                       dict(phone='123'),dict(checked='2026-02-31')]:
            with self.assertRaises(ValueError):
                checked_contacts([dict(item,**change)])

    def test_review_is_scoped_to_the_exact_listed_identity_and_old_value(self):
        overrides={'5':dict(name='Bank',city='City',fields={'phone':dict(archive='old',value='new')})}
        raw=dict(id='5',name='Bank',city='City',phone='old')
        self.assertEqual(view_record(raw,overrides)['phone'],'new')
        self.assertEqual(view_record(dict(raw,phone='fresh'),overrides)['phone'],'fresh')
        self.assertEqual(view_record(dict(raw,name='Other'),overrides)['phone'],'old')
        self.assertEqual(raw['phone'],'old')

    def test_partial_feed_and_duplicate_ids_rejected(self):
        record={'properties':dict(SOURCE_DATA_ID='1',FACILITY_NAME='Bank',LOCALITY='City',DATE_UPDATED='2025-01-01Z')}
        feed={'type':'FeatureCollection','numberMatched':2,'features':[record]}
        with self.assertRaises(ValueError): extract(feed)
        feed['features'].append(record)
        with self.assertRaises(ValueError): extract(feed)
        feed['features'].pop()
        feed['numberMatched']=1
        self.assertEqual(extract(feed)[0]['street'],'')
        record['properties']['WEBSITE_URL']='javascript://bogus'
        with self.assertRaises(ValueError): extract(feed)

    def test_new_region_can_use_an_existing_snapshot_with_an_unlisted_city(self):
        with TemporaryDirectory() as tmp:
            base=Path(tmp)
            shutil.copytree(ROOT/'web',base/'web')
            shutil.copyfile(ROOT/'tool.json',base/'tool.json')
            directory=base/'web/data/directory.json'
            record=dict(id='404',name='Test Community Pantry',city='Sample City',street='',phone='250-555-0100',website='',updated='2025-01-01')
            directory.write_text(json.dumps(dict(checked_at='2025-02-01T00:00:00Z',records=[record])))
            regions=base/'web/places.json'
            regions.write_text(json.dumps([dict(slug='new-region',name='Selected communities',cities=['Sample City','New Town'],
                                    source_url='https://foodbanksbc.com/',source_name='Association',note='Call first.')]))
            build(base)
            public=base/'dist'
            self.assertTrue((public/'data/status.json').exists())
            self.assertEqual(json.loads((public/'data/status.json').read_text())['count'],1)
            self.assertEqual(len(json.loads((public/'data/directory.json').read_text())['records']),1)
            self.assertIn('Montréal',(public/'index.html').read_text())
            result=(public/'places/new-region/index.html').read_text()
            self.assertNotIn('Montréal',result)
            self.assertIn('Test Community Pantry',result)
            self.assertIn('Call to confirm the pickup address',result)
            tree=ET.parse(public/'sitemap.xml')
            self.assertIn('https://coolcode.ca/foodaccessatlas/places/new-region/', [n.text for n in tree.iter() if n.tag.endswith('}loc')])
