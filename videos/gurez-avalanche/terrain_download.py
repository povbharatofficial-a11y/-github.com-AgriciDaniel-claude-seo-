import math,io,urllib.request,numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
Z=12
def xy(lat,lon): n=2**Z; return (lon+180)/360*n,(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n
x0,y0=map(int,xy(34.78,74.68)); x1,y1=map(int,xy(34.42,75.32)); print(x0,x1,y0,y1)
def get(a):
    x,y=a; u=f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png'
    im=np.asarray(Image.open(io.BytesIO(urllib.request.urlopen(u,timeout=30).read())).convert('RGB')).astype('f4'); return a,im[...,0]*256+im[...,1]+im[...,2]/256-32768
H=np.zeros(((y1-y0+1)*256,(x1-x0+1)*256),'f4')
with ThreadPoolExecutor(12) as e:
    for (x,y),t in e.map(get,[(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)]): H[(y-y0)*256:(y-y0+1)*256,(x-x0)*256:(x-x0+1)*256]=t
np.save('dem/H.npy',H); print(H.shape,H.min(),H.max(),'m/px',156543.03*math.cos(math.radians(34.6))/2**Z)
for n,la,lo in (('Dawar',34.633,74.833),('Badugam?',34.57,75.02)): a,b=xy(la,lo); print(n,(a-x0)*256,(b-y0)*256,H[int((b-y0)*256),int((a-x0)*256)])
gy,gx=np.gradient(H,32); s=np.clip(.55+(-gx*.7-gy*.7)*.5,0,1); Image.fromarray((s*200+np.clip((H-2300)/2600,0,1)*55).astype('u1')).save('dem/shade.png')
