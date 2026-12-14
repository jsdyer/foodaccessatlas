export function normalize(value) {
  return value.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/['’]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
}

export function matches(record, query, street, website) {
  const words = normalize(query).split(/\s+/).filter(Boolean);
  return (!street || record.street) && (!website || record.website) && words.every(word => record.text.includes(word));
}

// A province filter alone is not evidence that the first city serves the caller.
// Use the search before street/website filters only to resolve the area.
export function callPlan(records, query, region) {
  const area = records.filter(r => !region || r.region === region);
  const term = normalize(query);
  const hits = term ? area.filter(r => matches(r, query, false, false)) : [];
  const exact = hits.filter(r => r.city === term);
  const local = exact.length ? exact : hits;
  const regions = new Set(local.map(r => r.region));
  const selected = region || (regions.size === 1 ? local[0].region : '');
  const candidates = local.filter(r => r.visible && r.phone && r.kind !== 'regional-referral');
  const calls = [];
  const add = record => {
    if (record?.phone && calls.length < 2 && !calls.some(r => r.phone === record.phone)) calls.push(record);
  };
  if (selected && new Set(candidates.map(r => r.city)).size === 1) {
    candidates.filter(r => r.kind !== 'referral').forEach(add);
    candidates.filter(r => r.kind === 'referral').forEach(add);
  }
  if (selected) {
    area.filter(r => r.region === selected && r.kind === 'regional-referral').forEach(add);
  }
  return {calls, region:selected};
}
