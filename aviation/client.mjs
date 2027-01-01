// Reference reader for the Sierra Hotel Aviation Feed. No dependencies; browser, Node 18+ or a server function.
const BASE = 'https://raw.githubusercontent.com/jencePower/sierra-synoptic-worker/aviation-feed/v1/';
export async function airport(icao, { base = BASE, now = Date.now() } = {}) {
  const r = await fetch(`${base}airports/${icao}.json`);
  if (!r.ok) throw new Error(`Aviation Feed: HTTP ${r.status}`);          // keep your last good copy
  const d = await r.json();
  if (d.schema !== 'sierra-hotel/aviation-airport' || !d.schema_version.startsWith('1.')) throw new Error('Aviation Feed: unknown schema');
  for (const s of Object.values(d.sources)) if (s.status !== 'unavailable') s.status = now > Date.parse(s.stale_after_utc) ? 'stale' : 'ok';   // judge age by YOUR clock
  return d;
}
/** values of one source at its last time stamp at or before t (ms); null outside the forecast. Never interpolates. */
export function at(source, t) {
  if (!source || source.status === 'unavailable') return null;
  const T = source.time_utc.map(Date.parse), step = T[1] - T[0]; let i = -1;
  for (let k = 0; k < T.length; k++) if (T[k] <= t) i = k;
  if (i < 0 || t >= T[i] + step) return null;
  const o = { time_utc: source.time_utc[i] }; for (const k in source.data ?? {}) o[k] = source.data[k][i];
  if (source.nearby) o.nearby = source.nearby[i]; return o;
}
