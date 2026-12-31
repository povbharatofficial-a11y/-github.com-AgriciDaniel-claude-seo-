import rasterio,numpy as np
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
from rasterio.merge import merge
from pyproj import Transformer
from PIL import Image
import sys
T=Transformer.from_crs(4326,32643,always_xy=True)
CX,CY=T.transform(76.7084,32.0430)          # landing ground = 0,0
def rd(srcs,x0,z0,w,h,step,bands,rs,dt):
    # local x east, z south; pixel centres on grid points
    out=np.zeros((bands,h,w),dt)
    for u in srcs:
        with rasterio.open(u) as s:
            for b in range(bands):
                a=np.zeros((h,w),dt); reproject(rasterio.band(s,b+1),a,dst_transform=from_origin(CX+x0-step/2,CY-z0+step/2,step,step),dst_crs='EPSG:32643',resampling=rs); out[b]=np.where(out[b]==0,a,out[b])
    return out
C=['cop31.tif','cop32.tif','cop32e.tif']; P='https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/43/S/'
if __name__=='__main__':
    print(CX,CY,T.transform(76.7441,32.0598)[0]-CX,CY-T.transform(76.7441,32.0598)[1])
    # far: 48 km wide, from 14 km south to 38 km north, 40 m
    f=rd(C,-24000,-38000,1201,1301,40,1,Resampling.bilinear,'float32')[0]; np.save('far.npy',f); print('far',f.min(),f.max(),np.unravel_index(f.argmax(),f.shape))
    n=rd(C,-3000,-4000,1601,1401,5,1,Resampling.cubic_spline,'float32')[0]; np.save('near.npy',n); print('near',n.min(),n.max(),n[800,600])
    for tag,d in(('oct','2026/10/S2B_43SFR_20261018_0_L2A'),('nov','2026/11/S2B_43SFR_20261117_0_L2A'),('mar','2026/3/S2C_43SFR_20260304_0_L2A')):
        u=[P+'FR/'+d+'/TCI.tif']; 
        try:
            a=rd(u,-24000,-38000,2401,2601,20,3,Resampling.average,'uint8'); Image.fromarray(np.moveaxis(a,0,2)).save(f'far_{tag}.png')
            a=rd(u,-3000,-4000,1601,1401,5,3,Resampling.cubic,'uint8'); Image.fromarray(np.moveaxis(a,0,2)).save(f'near_{tag}.png'); print(tag)
        except Exception as e: print(tag,e)
