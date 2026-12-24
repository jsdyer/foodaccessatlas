import test from 'node:test'
import assert from 'node:assert/strict'
import {series,quality,value,difference,csv} from '../web/food-insecurity/model.mjs'
test('extra family groups and independent percentage and count quality',()=>{
  const d={groups:['A','New'],geos:['Region'],levels:['Food insecure'],cells:[['2090',0,1,0,15.2,'E','v1',null,'F','v2']]}
  const r=series(d,'Region','New','Food insecure').trend[0]
  assert.equal(quality(r,'percent'),'E')
  assert.equal(value(r,'number'),'—')
  assert.equal(difference(r,{pct:7.4},'percent'),7.8)
  assert.equal(difference(r,{count:100},'number'),null)
  assert.ok(csv([r]).includes('v1'))
})
