"""Exercise real searches, mobile layout and phone links from the built application."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import sys
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

ROOT=Path(__file__).resolve().parents[1]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass


def main():
    sys.path.insert(0,str(ROOT/'scripts'))
    from build import view_record
    snapshot=json.loads((ROOT/'web/data/directory.json').read_text())
    corrections=json.loads((ROOT/'web/reviewed.json').read_text())
    records=[view_record(r,corrections) for r in snapshot['records']]
    example=next((r for r in records if r['city']=='Surrey'),records[0])
    screenshots=ROOT/'browser-checks'
    screenshots.mkdir(exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT/'dist'))
    Thread(target=server.serve_forever,daemon=True).start()
    base=f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
            for width in (390,1280):
                page=browser.new_page(viewport={'width':width,'height':850})
                page.goto(base)
                query=page.get_by_role('searchbox')
                expect(query).to_be_visible()
                assert query.bounding_box()['y']<800
                calls=[]
                page.on('request',lambda req:calls.append(req.url))
                page.context.set_offline(True)
                province=page.locator('#province')
                province.select_option('NS')
                query.fill('Halifax')
                expect(page.locator('#cards a[href="tel:211"]:visible')).to_be_visible()
                expect(page.locator('#cards a[href="tel:+19024252125"]:visible')).to_be_visible()
                plan = page.locator('#plan')
                expect(plan.locator('.call').first).to_have_attribute('href', 'tel:+19024252125')
                expect(plan.locator('.call').last).to_have_attribute('href', 'tel:211')
                page.locator('#street').check()
                query.fill('Unlisted town')
                expect(plan.locator('.call')).to_have_attribute('href', 'tel:211')
                expect(plan).to_contain_text('Province-wide referral')
                expect(plan).to_contain_text('Source reviewed')
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                expect(page.locator('#cards a[href="tel:211"]:visible')).to_have_count(0)
                page.locator('#clear').click()
                expect(province).to_have_value('')
                expect(plan).to_be_hidden()
                query.fill('Iqaluit')
                expect(plan).to_contain_text('Meal program contact')
                query.fill('Montreal')
                expect(page.locator('#cards a[href="tel:+15148426822"]:visible')).to_be_visible()
                query.fill('St Johns')
                expect(page.locator('#cards a[href="tel:+17097229225"]:visible')).to_be_visible()
                query.fill(example['city'])
                selected=page.locator('#site-'+example['id'])
                expect(selected).to_be_visible()
                expect(selected).to_contain_text(example['name'])
                for record in records:
                    if 'review' not in record:
                        continue
                    query.fill(record['name'])
                    selected=page.locator('#site-'+record['id'])
                    for field, change in record['review']['fields'].items():
                        if field=='website':
                            assert selected.locator('a').evaluate_all('(links) => links.map(a=>a.href)').count(change['value'])>0
                        else:
                            expect(selected).to_contain_text(change['value'])
                            expect(selected).not_to_contain_text(change['archive'])
                query.fill('zzzzz')
                expect(page.locator('#empty')).to_be_visible()
                assert page.locator('#empty a').count()==2
                page.locator('#clear').click()
                expect(query).to_have_value('')
                assert not any('langley' in u.lower() or 'surrey' in u.lower() for u in calls)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                query.fill(example['city'])
                page.screenshot(path=screenshots/f'directory-{width}.png')
                page.context.set_offline(False)
                page.goto(base+'/food-insecurity/#year=2024')
                page.locator('#app').wait_for()
                page.screenshot(path=screenshots/f'survey-{width}.png')
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                page.select_option('#area','Nova Scotia')
                page.select_option('#group','Persons in one-parent families')
                expect(page.locator('article strong').first).to_have_text('52.0%')
                page.select_option('#kind','number')
                expect(page.locator('article strong').first).to_have_text('33,200')
                page.select_option('#axis','area')
                page.locator('#ranking .row').filter(has_text='Nunavut').click()
                assert page.input_value('#area')=='Nunavut'
                with page.expect_download() as dl:page.click('#save')
                assert 'Nunavut' in dl.value.path().read_text()
                page.close()
            offline=browser.new_page(java_script_enabled=False)
            offline.goto(base+'/places/across-canada/')
            expect(offline.locator('a[href="tel:+18679203663"]')).to_be_visible()
            expect(offline.locator('#cards')).to_contain_text('Source reviewed')
            browser.close()
    finally:
        server.shutdown()


if __name__=='__main__':
    main()
