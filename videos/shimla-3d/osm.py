"""Roads and buildings of Shimla from OpenStreetMap extracts (SRC/src/m*.osm): metres east (x) and south (z) of 31.1044 N 77.1746 E."""
import glob, xml.etree.ElementTree as E
from pyproj import Transformer
T = Transformer.from_crs(4326, 32643, always_xy=True); CX, CY = T.transform(77.1746, 31.1044)
def read(src):
    N, seen, W = {}, set(), []
    for f in sorted(glob.glob(f'{src}/src/m*.osm')):
        r = E.parse(f).getroot()
        for n in r.iter('node'): x, y = T.transform(float(n.get('lon')), float(n.get('lat'))); N[n.get('id')] = (x - CX, CY - y)
        for w in r.iter('way'):
            if w.get('id') not in seen: seen.add(w.get('id')); W.append(({k.get('k'): k.get('v') for k in w.iter('tag')}, [N[q.get('ref')] for q in w.iter('nd') if q.get('ref') in N]))
    return W
