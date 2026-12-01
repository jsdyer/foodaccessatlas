import {normalize, matches} from './model.mjs';

const find = id => document.getElementById(id);
const records = Array.from(document.querySelectorAll('#cards > li'), element => ({
  element,
  text: normalize(element.dataset.terms),
  street: element.dataset.street === 'yes',
  website: element.dataset.website === 'yes'
}));
const query = find('query'), street = find('street'), website = find('website');
function filter() {
  let count = 0;
  for (const record of records) {
    record.element.hidden = !matches(record, query.value, street.checked, website.checked);
    if (!record.element.hidden) count++;
  }
  find('count').textContent = count + (count === 1 ? ' food bank contact' : ' food bank contacts') + ' shown';
  find('empty').hidden = count !== 0;
}
find('filters').addEventListener('input', filter);
find('clear').addEventListener('click', () => {
  query.value = '';
  street.checked = website.checked = false;
  filter();
  query.focus();
});
find('filters').hidden = false;
filter();
