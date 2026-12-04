export function normalize(value) {
  return value.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/['’]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
}

export function matches(record, query, street, website) {
  const words = normalize(query).split(/\s+/).filter(Boolean);
  return (!street || record.street) && (!website || record.website) && words.every(word => record.text.includes(word));
}
