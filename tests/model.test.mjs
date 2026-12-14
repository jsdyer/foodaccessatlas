import test from 'node:test';
import assert from 'node:assert/strict';
import {matches,normalize} from '../web/model.mjs';

test('matches words in any order, accents and punctuation', () => {
  const entry = {text:normalize('Café Poste St. John'),street:true,website:false};
  assert.equal(matches(entry,'john cafe',true,false),true);
  assert.equal(matches(entry,'cafe',false,true),false);
  assert.equal(matches(entry,'Vernon',false,false),false);
});

import {callPlan} from '../web/model.mjs';
const record = (city,phone,kind='provider',region='NS') => ({
  city,text:city,phone,kind,region,visible:true
});
test('prefers direct food help and keeps a reviewed regional referral despite filters', () => {
  const provider = record('new town','local');
  const referral = {...record('elsewhere','211','regional-referral'),visible:false};
  const items = [referral,provider,record('new town','local'),record('new town','alt','provider','AB')];
  assert.deepEqual(callPlan(items,'New Town','NS').calls,[provider,referral]);
  assert.deepEqual(callPlan(items,'unlisted','NS').calls,[referral]);
  assert.deepEqual(callPlan(items,'unlisted','AB').calls,[]);
  assert.deepEqual(callPlan(items,'new town','').calls,[]);
  assert.deepEqual(callPlan(items,'','NS').calls,[referral]);
  assert.deepEqual(callPlan([record('east','one'),record('east end','two')],'east','').calls.map(r=>r.phone),['one']);
});
