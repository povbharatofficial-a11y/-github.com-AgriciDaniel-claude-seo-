from scenes import *
import json
from scipy import ndimage as nd
KEY=[(29.2,1.5,17,9,0,0,0),(30.3,1.2,6.6,6.6,-.45,.3,0),(34.2,-1.6,4.4,5.6,-.45,.3,-.1),(37,-3.0,4.2,4.6,-.45,.3,-.1),(40,-1.6,2.9,4.9,-.4,.35,.0),(43,1.0,2.6,4.7,-.35,.35,.0)]
UP=.2
def cr(k,t):
    i=max(0,min(len(KEY)-2,sum(q[0]<=t for q in KEY)-1)); a,b=KEY[i],KEY[i+1]; u=(t-a[0])/(b[0]-a[0]); d=b[0]-a[0]
    if i==0: u=1-(1-u)**3; return a[k]+(b[k]-a[k])*u
    p=KEY[i-1] if i>1 else a; n=KEY[i+2] if i+2<len(KEY) else b; m0=(b[k]-p[k])/(b[0]-p[0]) if i>1 else (b[k]-a[k])/d; m1=(n[k]-a[k])/(n[0]-a[0]); return (2*u**3-3*u*u+1)*a[k]+(u**3-2*u*u+u)*d*m0+(-2*u**3+3*u*u)*b[k]+(u**3-u*u)*d*m1
def MAP(a,b):
    from PIL import Image
    A=np.asarray(Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','kashmir-height.png')).convert('RGB')).astype(float); h=nd.gaussian_filter((A[...,0]*256+A[...,1])/65535*8,.7); vm=A[...,2]/255; ny,nx=h.shape; X=(np.arange(nx)/(nx-1)-.5)*10; Y=-(np.arange(ny)/(ny-1)-.5)*9.83; xx,yy=np.meshgrid(X,Y); zz=h*UP
    ix=np.arange(nx*ny).reshape(ny,nx); f=np.stack([ix[1:,:-1],ix[1:,1:],ix[:-1,1:],ix[:-1,:-1]],-1).reshape(-1,4); me=bpy.data.meshes.new('t'); me.from_pydata(np.stack([xx,yy,zz],-1).reshape(-1,3).tolist(),[],f.tolist()); me.shade_smooth(); o=link(bpy.data.objects.new('t',me)); ss=lambda a_,b_,q:(lambda u:u*u*(3-2*u))(np.clip((q-a_)/(b_-a_),0,1)); z=-yy; side=-.71*(xx+.9)+.705*(z+.35); al=np.abs(.705*(xx+.9)+.71*(z+.35)); pp=ss(2.4,3.1,h)*ss(.45,.75,side)*ss(2.4,1.9,side)*ss(3.4,2.9,al); gh=ss(2.6,3.3,h)*ss(-.5,-.85,side)*ss(-3.4,-2.6,side)*ss(4,3.4,al)
    c=me.color_attributes.new('m','FLOAT_COLOR','POINT'); c.data.foreach_set('color',np.stack([pp,gh,vm,h/8],-1).reshape(-1).astype(np.float32))
    m=bpy.data.materials.new('land'); m.use_nodes=True; N=m.node_tree.nodes; K_=m.node_tree.links; bs=N['Principled BSDF']; bs.inputs['Roughness'].default_value=.7; at=N.new('ShaderNodeAttribute'); at.attribute_name='m'; sp=N.new('ShaderNodeSeparateColor'); K_.new(at.outputs['Color'],sp.inputs[0]); geo=N.new('ShaderNodeNewGeometry'); sx=N.new('ShaderNodeSeparateXYZ'); K_.new(geo.outputs['Normal'],sx.inputs[0]); nz=N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=9; nz.inputs['Detail'].default_value=8; K_.new(geo.outputs['Position'],nz.inputs['Vector'])
    def ma(op,x,y=0):
        r=N.new('ShaderNodeMath'); r.operation=op
        for i,q in enumerate((x,y)):
            if isinstance(q,(int,float)): r.inputs[i].default_value=q
            else: K_.new(q,r.inputs[i])
        return r.outputs[0]
    def mr(x,p,q): r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; r.inputs[1].default_value=p; r.inputs[2].default_value=q; K_.new(x,r.inputs[0]); return r.outputs[0]
    def mix(f_,p,q):
        x=N.new('ShaderNodeMix'); x.data_type='RGBA'; K_.new(f_,x.inputs[0])
        for i,s in ((6,p),(7,q)):
            if isinstance(s,tuple): x.inputs[i].default_value=(*s,1)
            else: K_.new(s,x.inputs[i])
        return x.outputs[2]
    hz=at.outputs['Alpha']; sn=mr(ma('ADD',ma('MULTIPLY',sx.outputs[2],1.1),ma('ADD',ma('MULTIPLY',hz,1.5),ma('MULTIPLY',nz.outputs[0],.55))),1.28,1.62); rock=mix(nz.outputs[0],(.045,.05,.06),(.16,.15,.15)); base=mix(sn,rock,(.8,.87,.95)); vc=mix(mr(nz.outputs[0],.42,.62),(.33,.42,.36),(.72,.8,.86)); base=mix(ma('MULTIPLY',sp.outputs[2],.9),base,vc); V_=lambda: N.new('ShaderNodeValue'); vp,vg,vh=V_(),V_(),V_(); base=mix(ma('MULTIPLY',sp.outputs[0],vp.outputs[0]),base,(1,.62,.05)); base=mix(ma('MULTIPLY',sp.outputs[1],vg.outputs[0]),base,(.1,.62,1)); K_.new(base,bs.inputs['Base Color']); bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.5; bp.inputs['Distance'].default_value=.03; K_.new(nz.outputs[0],bp.inputs['Height']); K_.new(bp.outputs[0],bs.inputs['Normal'])
    em=N.new('ShaderNodeMix'); em.data_type='RGBA'; K_.new(ma('MULTIPLY',sp.outputs[2],vh.outputs[0]),em.inputs[0]); em.inputs[6].default_value=(0,0,0,1); em.inputs[7].default_value=(1,.16,.03,1); K_.new(em.outputs[2],bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value=1.1; me.materials.append(m)
    # base slab, so the land reads as a model floating in space
    bk=[]; e=[(X[i],Y[0],zz[0,i]) for i in range(nx)]+[(X[-1],Y[j],zz[j,-1]) for j in range(ny)]+[(X[i],Y[-1],zz[-1,i]) for i in range(nx)][::-1]+[(X[0],Y[j],zz[j,0]) for j in range(ny)][::-1]; n=len(e); mesh('skirt',e+[(p[0],p[1],-.5) for p in e],[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],mat('sk',(.05,.045,.045),.9,bump=.5,nscale=8),False)
    # cold air: a layered translucent sheet that fills the bowl
    cm=bpy.data.materials.new('cold'); cm.use_nodes=True; N2=cm.node_tree.nodes; L2=cm.node_tree.links; b2=N2['Principled BSDF']; b2.inputs['Base Color'].default_value=(.35,.7,1,1); b2.inputs['Emission Color'].default_value=(.12,.42,1,1); b2.inputs['Emission Strength'].default_value=.55; b2.inputs['Roughness'].default_value=.9; g2=N2.new('ShaderNodeNewGeometry'); mp=N2.new('ShaderNodeMapping'); L2.new(g2.outputs['Position'],mp.inputs[0]); z2=N2.new('ShaderNodeTexNoise'); z2.inputs['Scale'].default_value=2.4; z2.inputs['Detail'].default_value=5; z2.inputs['Distortion'].default_value=.8; L2.new(mp.outputs[0],z2.inputs['Vector']); r2=N2.new('ShaderNodeMapRange'); r2.inputs[1].default_value=.36; r2.inputs[2].default_value=.7; r2.inputs[4].default_value=0; L2.new(z2.outputs[0],r2.inputs[0]); L2.new(r2.outputs[0],b2.inputs['Alpha']); sheets=[]
    vb=nd.gaussian_filter(vm,5); st=5; sub=ix[::st,::st]; gx=xx[::st,::st]; gy=yy[::st,::st]; gv=vb[::st,::st]; gz=np.where(gv>.03,1.7+.55*(1-gv),1.0)*UP; my,mx=gx.shape; ii=np.arange(mx*my).reshape(my,mx); qf=np.stack([ii[1:,:-1],ii[1:,1:],ii[:-1,1:],ii[:-1,:-1]],-1).reshape(-1,4); keep=(gv>.03).reshape(-1)[qf].all(1)
    for k in range(6): q=mesh('cold',np.stack([gx,gy,gz*0+1.62*UP+.0+k*.035+.02*np.sin(gx*3+k)*np.cos(gy*4)],-1).reshape(-1,3),qf[keep],cm); sheets.append(q)
    R=np.random.default_rng(4); ys,xs=np.nonzero(vm>.8); pk=R.integers(0,len(ys),420); hp=np.stack([X[xs[pk]],Y[ys[pk]],zz[ys[pk],xs[pk]]],-1); ph=R.random(420); oc=np.array([(1,0,0),(0,1,0),(-1,0,0),(0,-1,0),(0,0,2.6),(0,0,-3.6)]); of=[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(1,0,5),(2,1,5),(3,2,5),(0,3,5)]; ht=mesh('heat',(hp[:,None]+oc[None]*.01).reshape(-1,3),[tuple(i*6+q for q in t_) for i in range(420) for t_ in of],mat('ht',(1,.3,.05),.5,emit=(1,.22,.03),estr=9))
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']; su=sun(55,24,3,(1,.93,.84),2); c=camera((0,-9,9),(0,0,0),49.5); R2=random.Random(3); sv=[]; 
    for i in range(420): d=V((R2.uniform(-1,1),R2.uniform(.1,1),R2.uniform(-.25,.7))).normalized()*60; s_=R2.uniform(.02,.07); sv.append((d,s_))
    ico=[(1,0,0),(0,1,0),(-1,0,0),(0,-1,0),(0,0,1),(0,0,-1)]; fo=[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(1,0,5),(2,1,5),(3,2,5),(0,3,5)]; stm=mat('star',(1,1,1),.5,emit=(.8,.9,1),estr=0); mesh('stars',[tuple(d+V(q)*s_) for d,s_ in sv for q in ico],[tuple(6*i+k for k in t_) for i in range(420) for t_ in fo],stm); sb=[n_ for n_ in stm.node_tree.nodes if n_.type=='BSDF_PRINCIPLED'][0]
    hat=lambda u,v:float(h[int(v*(ny-1)),int(u*(nx-1))]); P_={k:V(((u-.5)*10,-(v-.5)*9.83,hat(u,v)*UP)) for k,(u,v) in dict(sri=(.4433,.4655),pp=(.36,.60),gh=(.53,.40)).items()}; pos={}
    def u(t):
        n=E(t,36.9,37.8); aim(c,(cr(1,t),-cr(3,t),cr(2,t)),(cr(4,t),-cr(5,t),cr(6,t)+.3)); bg.inputs[0].default_value=(L(.36,.012,n),L(.5,.03,n),L(.66,.11,n),1); bg.inputs[1].default_value=L(.75,1.5,n); su.data.energy=L(3,.75,n); su.data.color=(L(1,.45,n),L(.93,.62,n),L(.84,1,n)); sb.inputs['Emission Strength'].default_value=3*n; vp.outputs[0].default_value=.85*E(t,34.3,34.9)*(1-E(t,36.8,37.2)); vg.outputs[0].default_value=.85*E(t,35.4,36)*(1-E(t,36.8,37.2)); he=E(t,37.3,38)*(1-E(t,39.7,40.6)); vh.outputs[0].default_value=he*.8; k=(ph+t*.42)%1; q=hp+np.stack([.05*np.sin(k*7+ph*30),k*0,k*1.5],-1); s_=.017*he*np.sin(np.pi*k)[:,None,None]; ht.data.vertices.foreach_set('co',(q[:,None]+oc[None]*s_).reshape(-1).astype(np.float32)); ht.data.update(); f_=E(t,40,41.9)
        r2.inputs[4].default_value=.62*f_; mp.inputs['Location'].default_value=(t*.12,t*.05,t*.03)
        for i,s in enumerate(sheets): s.hide_render=f_<.01; s.location.z=(1-f_)*.5
        bpy.context.view_layer.update(); from bpy_extras.object_utils import world_to_camera_view as wc; pos[f'{t:.3f}']={k_:[round(q_.x*1080,1),round((1-q_.y)*1920,1)] for k_,p_ in P_.items() for q_ in [wc(bpy.context.scene,c,p_)]}; json.dump(pos,open(K+'mappos.json','w'))
    return u
if __name__=='__main__':
    reset(); random.seed(1); w=int(sys.argv[2]); u=MAP(29.2,43); setup(w,w*16//9,4,exposure=.2); out=K+('st/' if sys.argv[1]=='still' else 'fr/')
    if sys.argv[1]=='still':
        for t in map(float,sys.argv[3].split(',')): u(t); T=time.time(); shoot(f'{out}map_{t:.1f}.jpg'); print('OK',t,round(time.time()-T,1),flush=True)
    else:
        for i in range(math.ceil(29.2*10),43*10+1): u(i/10); p=f'{out}s26_{i:05d}.jpg'; os.path.exists(p) or shoot(p); print('F',i,flush=True)
