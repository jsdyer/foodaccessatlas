import {normalize, matches, callPlan} from './model.mjs';

const find = id => document.getElementById(id);
const records = Array.from(document.querySelectorAll('#cards > li'), element => ({
  element,
  region:element.dataset.province,
  city:normalize(element.dataset.city),
  kind:element.dataset.kind,
  phone:element.querySelector('.call')?.href,
  text: normalize(element.dataset.terms),
  street: element.dataset.street === 'yes',
  website: element.dataset.website === 'yes'
}));
const province = find('province');
const query = find('query'), street = find('street'), website = find('website');
function showPlan() {
  const plan = find('plan'), steps = find('steps');
  steps.replaceChildren();
  const region = province ? province.value : records[0]?.region;
  const {calls, region:scope} = callPlan(records, query.value, region);
  plan.hidden = !(query.value.trim() || province?.value) || (!calls.length && records.some(r => r.visible));
  find('locators').hidden = !plan.hidden;
  if (plan.hidden) return;
  find('plan-title').textContent = calls.length ? 'Who to call first' : 'Find another local contact';
  for (const [index, record] of calls.entries()) {
    const row = record.element;
    const step = document.createElement('div');
    const name = document.createElement('strong');
    name.textContent = (index ? 'If unavailable · ' : '') + row.querySelector('h3').textContent;
    step.append(row.querySelector('.city').cloneNode(true), name, row.querySelector('.call').cloneNode(true));
    if (record.region !== 'BC') step.append(row.querySelector('p').cloneNode(true));
    if (row.querySelector('.note')) step.append(row.querySelector('.note').cloneNode(true));
    const source = row.querySelector('.actions a[rel]');
    const dated = row.querySelector('.date').cloneNode(true);
    if (record.visible) {
      const detail = document.createElement('a');
      detail.href = '#' + row.id;
      detail.textContent = 'Full listing';
      dated.append(' · ', detail);
    } else if (source) dated.append(' · ', source.cloneNode(true));
    step.append(dated);
    steps.append(step);
  }
  if (calls.length < 2) {
    const fallback = document.createElement('p');
    fallback.append(calls.length ? 'If unavailable, try ' : 'Search ');
    const local = scope === 'BC' ? find('locators').querySelector('a') : null;
    if (local) fallback.append(local.cloneNode(true),' or ');
    fallback.append('the ', find('locators').querySelector('a:last-child').cloneNode(true), '.');
    steps.append(fallback);
  }
}
function filter() {
  let count = 0;
  for (const record of records) {
    record.element.hidden = Boolean(province?.value && province.value !== record.element.dataset.province) || !matches(record, query.value, street.checked, website.checked);
    record.visible = !record.element.hidden;
    if (record.visible) count++;
  }
  find('count').textContent = count + (count === 1 ? ' food support contact' : ' food support contacts') + ' matching the filters';
  find('empty').hidden = count !== 0;
  showPlan();
}
find('filters').addEventListener('input', filter);
find('clear').addEventListener('click', () => {
  if (province) province.value = '';
  query.value = '';
  street.checked = website.checked = false;
  filter();
  query.focus();
});
find('filters').hidden = false;
filter();
