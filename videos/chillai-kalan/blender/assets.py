"""Downloads the public-domain (CC0) Poly Haven models, textures and skies into ./as"""
import json,os,sys,urllib.request
from concurrent.futures import ThreadPoolExecutor as T
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'reel-builder'}),timeout=60).read()
def save(u,p):
    if os.path.exists(p): return
    os.makedirs(os.path.dirname(p),exist_ok=True); b=get(u); open(p+'.t','wb').write(b); os.rename(p+'.t',p)
jobs=[]
def model(a):
    i,r=a; f=json.loads(get('https://api.polyhaven.com/files/'+i)); g=f['gltf']; r=r if r in g else sorted(g)[0]; g=g[r]['gltf']; out=[(g['url'],f'as/{i}/{i}.gltf')]+[(v['url'],f'as/{i}/{k}') for k,v in g['include'].items()]; return out
def tex(a):
    i,r,m=a; f=json.loads(get('https://api.polyhaven.com/files/'+i)); o=[]
    for k,n in (('Diffuse','d'),('nor_gl','n'),('Rough','r')):
        if n in m and k in f: o.append((f[k][r]['jpg']['url'],f'as/t/{i}_{n}.jpg'))
    return o
def hdr(a): i,r=a; f=json.loads(get('https://api.polyhaven.com/files/'+i)); return [(f['hdri'][r]['hdr']['url'],f'as/h/{i}.hdr')]
M=[(x,'1k') for x in 'wooden_bucket_01 brass_pot_01 food_apple_01'.split()]
X=[(x,'1k','dnr') for x in 'weathered_planks wood_plank_wall brown_planks_03 poly_wool_herringbone wool_boucle rock_face_03 medieval_wood'.split()]
H=[(x,'2k') for x in 'snowy_field snow_field_puresky snowy_hillside_02 kloofendal_overcast_puresky'.split()]
with T(12) as e:
    L=[]
    for f,a in ((model,M),(tex,X),(hdr,H)):
        fs=[(x,e.submit(f,x)) for x in a]
        for x,y in fs:
            try: L+=y.result()
            except Exception as z: print('skip',x,z)
    print(len(L)); r=[(p,e.submit(save,u,p)) for u,p in L]
    for p,y in r:
        try: y.result()
        except Exception as z: print('fail',p,z)
