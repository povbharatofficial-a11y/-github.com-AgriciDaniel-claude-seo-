import rasterio,numpy as np,sys
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
from pyproj import Transformer
from PIL import Image
T=Transformer.from_crs(4326,32643,always_xy=True)
CX,CY=T.transform(77.186,32.2455); print(CX,CY)
def rd(srcs,x0,z0,w,h,step,bands,rs,dt):
    out=np.zeros((bands,h,w),dt)
    for u in srcs:
        with rasterio.open(u) as s:
            for b in range(bands):
                a=np.zeros((h,w),dt); reproject(rasterio.band(s,b+1),a,dst_transform=from_origin(CX+x0-step/2,CY-z0+step/2,step,step),dst_crs='EPSG:32643',resampling=rs); out[b]=np.where(out[b]==0,a,out[b])
    return out
C=['src/N%d_00_E0%d.tif'%(a,b) for a in(32,31) for b in(77,76)]
for la,lo,n in((32.24847,77.18078,'hidimba'),(32.44005,77.1646,'north'),(32.34927,77.21826,'marhi'),(32.36323,77.13311,'south')):
    x,y=T.transform(lo,la); print(n,x-CX,CY-y)
# far 40 m: x -20..20 km, z -44 .. 12 km
f=rd(C,-20000,-44000,1001,1401,40,1,Resampling.bilinear,'float32')[0]; np.save('far.npy',f); print('far',f.min(),f.max())
P='https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/43/S/'
AREAS=dict(town=(-4000,-5000,1601,1601,5),north=(-4000,-24000,1001,1001,5),south=(-7000,-15000,801,801,5),marhi=(1000,-13500,801,801,5))
for n,(x0,z0,w,h,s) in AREAS.items():
    a=rd(C,x0,z0,w,h,s,1,Resampling.cubic_spline,'float32')[0]; np.save(n+'_h.npy',a); print(n,a.min(),a.max())
L=dict(oct=[P+'GS/2026/10/S2C_43SGS_20261020_0_L2A/TCI.tif',P+'GR/2026/10/S2C_43SGR_20261020_0_L2A/TCI.tif',P+'FS/2026/10/S2C_43SFS_20261020_0_L2A/TCI.tif',P+'FR/2026/10/S2A_43SFR_20261022_0_L2A/TCI.tif'],
 win=[P+'GS/2026/2/S2B_43SGS_20260207_0_L2A/TCI.tif',P+'GR/2026/2/S2B_43SGR_20260207_0_L2A/TCI.tif',P+'FR/2026/2/S2B_43SFR_20260207_0_L2A/TCI.tif'])
for k,u in L.items():
    for n,(x0,z0,w,h,s) in [('far',(-20000,-44000,2001,2801,20))]+list(AREAS.items()):
        a=rd(u,x0,z0,w,h,s,3,Resampling.average if n=='far' else Resampling.cubic,'uint8'); Image.fromarray(np.moveaxis(a,0,2)).save(f'{n}_{k}.png'); print(n,k,(a.sum(0)==0).mean(),flush=True)
