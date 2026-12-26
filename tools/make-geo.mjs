// Natural Earth 1:10m outlines used as overlays -> styles/map-reveal/assets/geo.json
import fs from 'node:fs';
import { createRequire } from 'node:module';
import { feature } from 'topojson-client';
const world = createRequire(import.meta.url)('world-atlas/countries-10m.json');
const all = feature(world, world.objects.countries).features;
const polys = (name) => { const g = all.find((f) => f.properties.name === name).geometry; return (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).map((p) => p[0]); };
const thin = (r) => r.map((p) => p.map((v) => +v.toFixed(3))).filter((p, i, a) => !i || p[0] !== a[i - 1][0] || p[1] !== a[i - 1][1]);
const big = (r) => r.length > 20;
const geo = {};
for (const n of ['Nepal', 'Bhutan', 'Bangladesh']) geo[n] = polys(n).filter(big).map(thin);
// The eight northeastern states, from the 1:10m state file (39 MB, so it is downloaded to out/ and not committed)
const STATES = ['Assam', 'Arunachal Pradesh', 'Manipur', 'Meghalaya', 'Mizoram', 'Nagaland', 'Sikkim', 'Tripura'];
const cache = new URL('../out/admin1.geojson', import.meta.url);
if (!fs.existsSync(cache)) {
  fs.mkdirSync(new URL('../out/', import.meta.url), { recursive: true });
  const r = await fetch('https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_1_states_provinces.geojson');
  fs.writeFileSync(cache, Buffer.from(await r.arrayBuffer()));
}
const admin1 = JSON.parse(fs.readFileSync(cache, 'utf8')).features;
geo.Northeast = STATES.flatMap((n) => {
  const f = admin1.find((x) => x.properties.admin === 'India' && x.properties.name === n);
  if (!f) throw new Error('state not found: ' + n);
  return (f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates).map((p) => p[0]).filter(big).map(thin);
});
fs.writeFileSync(new URL('../styles/map-reveal/assets/geo.json', import.meta.url), JSON.stringify(geo));
console.log(Object.entries(geo).map(([k, v]) => `${k}: ${v.map((r) => r.length)}`).join('\n'));
