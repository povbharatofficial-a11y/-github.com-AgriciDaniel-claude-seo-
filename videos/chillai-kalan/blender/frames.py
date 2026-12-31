"""Blender frames (10, 15 or 30 a second) -> 30 a second at 1080x1920: motion-compensated in-betweens, upscale, light sharpening, fine grain.
usage: python frames.py rendered_dir out_dir mappos.json [from to]"""
import sys,os,glob,shutil,math,numpy as np,cv2
from concurrent.futures import ProcessPoolExecutor
SRC,OUT,MP=sys.argv[1:4]; CUT=[('s01',0),('s02',.8),('s03',1.5),('s04',3.3),('s05',5.2),('s06',7.3),('s07',9.8),('s08',13.9),('s09',18.1),('s10',20.8),('s11',23),('s12',25.2),('s13',27.6),('s26',29.2),('s14',43),('s15',44.5),('s16',46.3),('s17',47.7),('s18',49.2),('s19',52),('s20',53.7),('s21',55.4),('s22',57.9),('s23',62.7),('s24',65.2),('s25',67.6)]; END=71
FPS=lambda s:30 if s in('s01','s02','s03') else 15 if s in('s04','s12','s14','s24') else 10
def warp(a,f,k): h,w=a.shape[:2]; y,x=np.mgrid[0:h,0:w].astype(np.float32); return cv2.remap(a,x+f[...,0]*k,y+f[...,1]*k,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def one(n):
    o=f'{OUT}/{n:05d}.jpg'
    if os.path.exists(o): return 0
    t=n/30; i=max(k for k,(s,a) in enumerate(CUT) if t>=a-1e-6); s,a=CUT[i]; r=FPS(s); fs=sorted(int(p[-9:-4]) for p in glob.glob(f'{SRC}/{s}_*.jpg'))
    if not fs: return 1
    q=min(max(t*r,fs[0]),fs[-1]); lo=math.floor(q+1e-6); u=q-lo; rd=lambda k:cv2.imread(f'{SRC}/{s}_{k:05d}.jpg'); A=rd(lo)
    if A is None: return 1
    if u>.02:
        B=rd(lo+1)
        if B is None: return 1
        g=[cv2.cvtColor(z,cv2.COLOR_BGR2GRAY) for z in(A,B)]; d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); f=d.calc(g[0],g[1],None); b=d.calc(g[1],g[0],None); A=A.astype(np.float32); B=B.astype(np.float32); x=warp(A,f,-u); y=warp(B,b,-(1-u)); e=np.abs(x-y).mean(2,keepdims=True); m=np.clip((e-18)/40,0,1); mix=x*(1-u)+y*u; near=x if u<.5 else y; A=mix*(1-m)+near*m
    k=dict(s01=.80,s02=.72,s04=.80,s12=.86,s13=.9,s08=.86,s09=.92).get(s,.94); A=255*(np.clip(A,0,255)/255)**k; c=cv2.resize(np.clip(A,0,255).astype(np.uint8),(1080,1920),interpolation=cv2.INTER_LANCZOS4).astype(np.float32); c+=.55*(c-cv2.GaussianBlur(c,(0,0),1.6)); c+=np.random.default_rng(n).normal(0,1.6,(1920,1080,1)); cv2.imwrite(o+'.jpg',np.clip(c,0,255).astype(np.uint8),[1,97]); os.rename(o+'.jpg',o); return 0
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True); shutil.copy(MP,OUT+'/map.json') if os.path.exists(MP) else open(OUT+'/map.json','w').write('{"0.000":{}}'); a,b=(int(x) for x in sys.argv[4:6]) if len(sys.argv)>4 else (0,END*30); cv2.setNumThreads(1)
    with ProcessPoolExecutor(int(os.environ.get('J',3))) as e: print('missing',sum(e.map(one,range(a,b),chunksize=8)))
