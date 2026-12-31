"""python retime.py CUT OUT SPEED : same picture, faster. Every new frame is taken from the exact moment; between two frames the movement is filled in with optical flow."""
import sys, os, cv2, numpy as np
from concurrent.futures import ProcessPoolExecutor
cv2.setNumThreads(1); C,O,S=sys.argv[1],sys.argv[2],float(sys.argv[3]); os.makedirs(O,exist_ok=True)
SH=np.cumsum([0,5.3,6.6,9.4,10.6,6.2,7.0,7.4]); CUTS=[0,.72,1.36,1.98,2.62,3.24,3.84,4.42,5.3,8.8,11.9,12.75,14.3,15.46,16.46,17.76,21.3,24.3,27.9,31.9,35.0,38.1,45.1,52.5]
Y,X=np.mgrid[0:1920,0:1080].astype('f4'); N=1575; shot=lambda i: sum(i/30>=c-1e-6 for c in CUTS)
def one(j):
    x=j*S; a=min(int(x+1e-6),N-1); w=x-a; b=min(a+1,N-1); p=f'{C}/%06d.png'; o=f'{O}/{j:06d}.png'
    if w<.06 or shot(a)!=shot(b) or b==a or w>.94: 
        k=b if w>.94 else a
        if shot(a)!=shot(b): k=a if w<.5 else b
        if os.path.exists(o): os.remove(o)
        os.link(p%k,o); return
    A,B=cv2.imread(p%a),cv2.imread(p%b); D=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); g=[cv2.resize(cv2.cvtColor(q,cv2.COLOR_BGR2GRAY),(540,960),interpolation=cv2.INTER_AREA) for q in (A,B)]; up=lambda f: cv2.resize(f,(1080,1920))*2
    f=up(D.calc(g[0],g[1],None)); h=up(D.calc(g[1],g[0],None)); w=np.float32(w)
    P=cv2.remap(A,X-f[...,0]*w,Y-f[...,1]*w,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype('f4'); Q=cv2.remap(B,X-h[...,0]*(1-w),Y-h[...,1]*(1-w),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype('f4')
    cv2.imwrite(o,(P*(1-w)+Q*w+.5).clip(0,255).astype('u1'),[cv2.IMWRITE_PNG_COMPRESSION,1])
if __name__=='__main__':
    n=int(round(N/S)); J=range(n) if len(sys.argv)<5 else eval(sys.argv[4])
    with ProcessPoolExecutor(3) as e: list(e.map(one,J,chunksize=2))
    print(n,len(os.listdir(O)))
