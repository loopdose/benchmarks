
const MONTHS = {
  jan: 1, january: 1, ene: 1, enero: 1, feb: 2, february: 2, febrero: 2, mar: 3, march: 3, marzo: 3,
  apr: 4, april: 4, abr: 4, abril: 4, may: 5, mayo: 5, jun: 6, june: 6, junio: 6, jul: 7, july: 7, julio: 7,
  aug: 8, august: 8, ago: 8, agosto: 8, sep: 9, sept: 9, september: 9, septiembre: 9, oct: 10, october: 10, octubre: 10,
  nov: 11, november: 11, noviembre: 11, dec: 12, december: 12, dic: 12, diciembre: 12
};

export function normText(v) {
  if (v === null || v === undefined) return null;
  const s = String(v).normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
  return s || null;
}

export function normId(v) {
  if (v === null || v === undefined) return null;
  const s = String(v).normalize('NFKD').toUpperCase().replace(/[^A-Z0-9]/g, '');
  return s || null;
}

export function normNumber(v) {
  if (typeof v === 'number') return Number.isFinite(v) ? v : null;
  if (typeof v !== 'string') return null;
  let s = v.replace(/[^0-9.,\-]/g, '');
  if (!/[0-9]/.test(s)) return null;
  const neg = s.startsWith('-');
  s = s.replace(/-/g, '');
  const lastComma = s.lastIndexOf(','), lastDot = s.lastIndexOf('.');
  if (lastComma >= 0 && lastDot >= 0) {
    const dec = lastComma > lastDot ? ',' : '.';
    const thou = dec === ',' ? '.' : ',';
    s = s.split(thou).join('').replace(dec, '.');
  } else if (lastComma >= 0 || lastDot >= 0) {
    const sep = lastComma >= 0 ? ',' : '.';
    const parts = s.split(sep);
    const tail = parts[parts.length - 1];
    // "1.234" or "1,234,567": thousands. "12,5" or "12.50": decimal.
    const thousands = tail.length === 3 && parts.length >= 2 && !/^0*$/.test(parts[0]);
    s = thousands ? parts.join('') : parts.slice(0, -1).join('') + '.' + tail;
  }
  const n = Number(s);
  return Number.isFinite(n) ? (neg ? -n : n) : null;
}

const pad = n => String(n).padStart(2, '0');
function isoDate(y, m, d) {
  if (y < 100) y += 2000;
  const dt = new Date(Date.UTC(y, m - 1, d));
  if (dt.getUTCFullYear() !== y || dt.getUTCMonth() !== m - 1 || dt.getUTCDate() !== d) return null;
  return y + '-' + pad(m) + '-' + pad(d);
}

// Numeric dates are read day-first (31/12/2026), the European convention,
// unless the first number is a four-digit year.
export function normDate(v) {
  if (v === null || v === undefined) return null;
  const s = String(v).trim().toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '');
  let m = /^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})/.exec(s);
  if (m) return isoDate(+m[1], +m[2], +m[3]);
  m = /^(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})$/.exec(s);
  if (m) return isoDate(+m[3], +m[2], +m[1]);
  m = /^(\d{1,2})(?:st|nd|rd|th)?[\s-]+(?:de\s+)?([a-z]+)\.?,?[\s-]+(?:de\s+)?(\d{4})$/.exec(s);
  if (m && MONTHS[m[2]]) return isoDate(+m[3], MONTHS[m[2]], +m[1]);
  m = /^([a-z]+)\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})$/.exec(s);
  if (m && MONTHS[m[1]]) return isoDate(+m[3], MONTHS[m[1]], +m[2]);
  return null;
}

// An empty output: the tool did not give a value.
const empty = v => v === null || v === undefined || (typeof v === 'string' && v.trim() === '');

export function fieldMatches(field, output, reference) {
  // allow_unknown: a null reference means the value cannot be known from the input,
  // so only an empty output is right. Without it a null reference never matches.
  if (reference === null) return !!field.allow_unknown && empty(output);
  if (field.type === 'number') {
    const a = normNumber(output), b = normNumber(reference);
    if (a === null || b === null) return false;
    return Math.abs(a - b) <= (field.tolerance ?? 0.01) + 1e-9;
  }
  const norm = field.type === 'date' ? normDate : field.type === 'id' ? normId : normText;
  const a = norm(output), b = norm(reference);
  return a !== null && b !== null && a === b;
}
