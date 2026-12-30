"""Sharpen a clip to HD: python hd.py clip.mp4 outdir weights_dir   (needs torch, pillow, ffmpeg; Real-ESRGAN realesr-general-x4v3 + wdn weights)"""
import sys,os,time,subprocess,numpy as np,torch
from torch import nn; import torch.nn.functional as F; from PIL import Image
H=sys.argv[3]
class Net(nn.Module):
    def __init__(s):
        super().__init__(); b=[nn.Conv2d(3,64,3,1,1),nn.PReLU(64)]
        for _ in range(32): b+=[nn.Conv2d(64,64,3,1,1),nn.PReLU(64)]
        s.body=nn.ModuleList(b+[nn.Conv2d(64,48,3,1,1)])
    def forward(s,x):
        y=x
        for l in s.body: y=l(y)
        return F.pixel_shuffle(y,4)+F.interpolate(x,scale_factor=4,mode='nearest')
a=torch.load(H+'/x4v3.pth',weights_only=True,map_location='cpu')['params']; b=torch.load(H+'/x4v3-wdn.pth',weights_only=True,map_location='cpu')['params']; dn=.5
n=Net(); n.load_state_dict({k:a[k]*dn+b[k]*(1-dn) for k in a}); n=n.eval().to(memory_format=torch.channels_last)
src,out=sys.argv[1:3]; lo,hi=0,9999; os.makedirs(out,exist_ok=True)
w,h=(int(x) for x in subprocess.run(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height','-of','csv=p=0',src],capture_output=True,text=True).stdout.split(','))
p=subprocess.Popen(['ffmpeg','-loglevel','error','-i',src,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE); t0=time.time(); k=0
for i in range(hi+1):
    d=p.stdout.read(w*h*3)
    if len(d)<w*h*3: break
    f=f'{out}/{i:04d}.jpg'
    if i<lo or os.path.exists(f): continue
    x=torch.from_numpy(np.frombuffer(d,np.uint8).reshape(h,w,3).copy()).permute(2,0,1)[None].float()/255
    with torch.inference_mode(), torch.autocast('cpu',dtype=torch.bfloat16): y=n(x.to(memory_format=torch.channels_last))
    y=(y[0].float().clamp(0,1)*255).round().byte().permute(1,2,0).numpy(); im=Image.fromarray(y); s=max(1080/im.width,1920/im.height); im=im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS); l=(im.width-1080)//2; u=(im.height-1920)//2
    im.crop((l,u,l+1080,u+1920)).save(f+'.tmp','JPEG',quality=95,subsampling=0); os.rename(f+'.tmp',f); k+=1; print(i,round((time.time()-t0)/k,2),'s/frame',flush=True)
p.kill()
