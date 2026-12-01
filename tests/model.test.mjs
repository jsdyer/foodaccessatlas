import test from 'node:test';
import assert from 'node:assert/strict';
import {matches,normalize} from '../web/model.mjs';

test('matches words in any order, accents and punctuation', () => {
  const entry = {text:normalize('Café Poste St. John'),street:true,website:false};
  assert.equal(matches(entry,'john cafe',true,false),true);
  assert.equal(matches(entry,'cafe',false,true),false);
  assert.equal(matches(entry,'Vernon',false,false),false);
});
