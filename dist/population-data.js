import snapshot from './population-snapshot.js';

function validateSlice(slice, fields, year, name, total, tolerance) {
  if (!slice || typeof slice.status !== 'string' || !slice.status.trim()) throw new Error(`${year} ${name}: missing data status`);
  const source = slice.source;
  let url;
  try { url = new URL(source?.url); } catch { throw new Error(`${year} ${name}: invalid source URL`); }
  if (url.protocol !== 'https:' || url.hostname !== 'www.censtatd.gov.hk' || typeof source.title !== 'string' || !source.title.trim()) throw new Error(`${year} ${name}: source must be an official C&SD link`);
  for (const field of fields) if (!Number.isFinite(slice[field]) || slice[field] < 0) throw new Error(`${year} ${name}.${field}: invalid count`);
  if (Math.abs(fields.reduce((sum, field) => sum + slice[field], 0) - total) > tolerance) throw new Error(`${year} ${name}: subtotals outside rounding tolerance`);
}

function validateRecords(data) {
  if (!Array.isArray(data) || data.length < 2) throw new Error('Population data must have at least two years');
  let previousYear = 0;
  for (const row of data) {
    if (!Number.isInteger(row.year) || row.year <= previousYear) throw new Error('Population years must be unique and ascending');
    previousYear = row.year;
    if (!row.total || !Number.isFinite(row.total.thousands) || row.total.thousands <= 0) throw new Error(`${row.year}: invalid total`);
    validateSlice(row.total, ['thousands'], row.year, 'total', row.total.thousands, 0);
    validateSlice(row.sex, ['male', 'female'], row.year, 'sex', row.total.thousands, 0.15);
    // The four groups sum eighteen rounded five-year cells, plus a rounded total.
    validateSlice(row.age, ['under15', 'age15to34', 'age35to64', 'age65plus'], row.year, 'age', row.total.thousands, 1);
  }
  return data;
}

export const records = validateRecords(snapshot.records);
export async function getResidentRecords() {
  const {default: residentSnapshot} = await import('./residents-snapshot.js');
  const residentRecords = Object.entries(residentSnapshot.residents).map(([year, residents]) => {
    if (!/^\d{4}$/.test(year) || !/^\d{4}-\d{2}-\d{2}$/.test(residents.releaseDate) || !Number.isFinite(residents.baseTotal) || residents.baseTotal <= 0) throw new Error('Invalid resident period, release date or total');
    validateSlice(residents, ['usual', 'mobile'], year, 'residents', residents.baseTotal, 0.15);
    return {year: Number(year), residents};
  }).sort((a, b) => a.year - b.year);
  if (!residentRecords.length) throw new Error('Resident data is empty');
  return residentRecords;
}
export const checkedAt = snapshot.checkedAt;
