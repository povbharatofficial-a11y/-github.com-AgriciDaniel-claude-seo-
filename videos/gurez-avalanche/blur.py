import numpy as np, os, cv2
from concurrent.futures import ProcessPoolExecutor
import sys; cv2.setNumThreads(1); G=sys.argv[1]  # folder with fast/ (120 fps) and norm/ (30 fps)
; os.makedirs(G+'/cut',exist_ok=True); LUT=((np.arange(256)/255)**2.2).astype('f4'); CUTS=[0,.72,1.36,1.98,2.62,3.24,3.84,4.42,5.3]; Y,X=np.mgrid[0:1920,0:1080].astype('f4')
shot=lambda i,k: 0 if i>=300 else sum((i*4+k)/120>=c-1e-6 for c in CUTS)
def one(i):
    # half-open shutter: three real pictures, with the movement between them filled in smoothly
    F=[cv2.imread(f'{G}/fast/{i*4+k:06d}.png') for k in range(3) if shot(i,k)==shot(i,0)]; acc=np.zeros((1920,1080,3),'f4'); n=0; D=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    for a,b in zip(F,F[1:]):
        ga,gb=[cv2.resize(cv2.cvtColor(q,cv2.COLOR_BGR2GRAY),(540,960),interpolation=cv2.INTER_AREA) for q in (a,b)]; up=lambda f: cv2.resize(f,(1080,1920))*2; f=up(D.calc(ga,gb,None)); g=up(D.calc(gb,ga,None)); la,lb=LUT[a],LUT[b]
        for s in (np.arange(6)/6).astype('f4'):
            wa=cv2.remap(la,X-f[...,0]*s,Y-f[...,1]*s,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); wb=cv2.remap(lb,X-g[...,0]*np.float32(1-s),Y-g[...,1]*np.float32(1-s),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); acc+=wa*np.float32(1-s)+wb*s; n+=1
    if n==0: acc,n=LUT[F[0]],1
    cv2.imwrite(f'{G}/cut/{i:06d}.png',((acc/n)**(1/2.2)*255+.5).clip(0,255).astype('u1'),[cv2.IMWRITE_PNG_COMPRESSION,1])
if __name__=='__main__':
    with ProcessPoolExecutor(4) as e: list(e.map(one,[*range(159),*range(357,429)],chunksize=2))
    print(len(os.listdir(G+'/cut')))
