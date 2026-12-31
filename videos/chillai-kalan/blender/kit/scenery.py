from kit.base import *
def snowify(m,amt=.6,col=(.84,.9,.97,1),signed=False):
    N=m.node_tree.nodes; L=m.node_tree.links; b=[n for n in N if n.type=='BSDF_PRINCIPLED'][0]; i=b.inputs['Base Color']; src=i.links[0].from_socket if i.links else None; geo=N.new('ShaderNodeNewGeometry'); sp=N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['True Normal'],sp.inputs[0]); z=N.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=3; z.inputs['Detail'].default_value=4; L.new(geo.outputs['Position'],z.inputs['Vector']); ab=N.new('ShaderNodeMath'); ab.operation='ABSOLUTE' if not signed else 'ADD'; ab.inputs[1].default_value=0; L.new(sp.outputs[2],ab.inputs[0]); a=N.new('ShaderNodeMath'); a.operation='ADD'; L.new(ab.outputs[0],a.inputs[0]); L.new(z.outputs[0],a.inputs[1]); mr=N.new('ShaderNodeMapRange'); mr.inputs[1].default_value=1.35-amt; mr.inputs[2].default_value=1.5-amt; L.new(a.outputs[0],mr.inputs[0]); x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(mr.outputs[0],x.inputs[0]); x.inputs[7].default_value=col
    if src: L.new(src,x.inputs[6])
    else: x.inputs[6].default_value=i.default_value
    L.new(x.outputs[2],i)
def fbm(x,y,s,o=5,seed=0): return noise.fractal(V((x*s+seed,y*s-seed,seed*.37)),1,2,o)
def ground(name,size,n,fn,M,cx=0,cy=0):
    xs=np.linspace(-size/2,size/2,n); v=[(cx+x,cy+y,fn(cx+x,cy+y)) for x in xs for y in xs]; f=[(i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1) for i in range(n-1) for j in range(n-1)]; return mesh(name,v,f,M)
def mountains(dist=260,h=95,arc=(-70,70),seed=3,n=(260,60),M=None,depth=230,z0=0,snowline=.72):
    M=M or mat('mount',(.1,.12,.15),.9,tex='rock_face_03',scale=.012,snow=snowline,mix=(.75,.85,1),bump=.3,nscale=.08); v=[];na,nr=n
    for i in range(na):
        a=math.radians(arc[0]+(arc[1]-arc[0])*i/(na-1))
        for j in range(nr):
            t=j/(nr-1); r=dist+depth*t; x=r*math.sin(a); y=r*math.cos(a); q=noise.ridged_multi_fractal(V((x*.0085+seed,y*.0085,seed)),.9,2.1,7,1,2)*.42; e=min(1,t*1.5)**.9; z=z0+h*e*(.25+q*.75)*(1+.25*math.sin(a*5+seed)); v.append((x,y,z))
    f=[(i*nr+j,(i+1)*nr+j,(i+1)*nr+j+1,i*nr+j+1) for i in range(na-1) for j in range(nr-1)]; return mesh('mountains',v,f,M)
def icemat(name='ice',white=.45,scale=1,dark=(.012,.035,.05),crack=1,rough=.16):
    m=bpy.data.materials.new(name); m.use_fake_user=True; m.use_nodes=True; N=m.node_tree.nodes; L=m.node_tree.links; b=N['Principled BSDF']; tc=N.new('ShaderNodeNewGeometry').outputs['Position']
    def nz(s,d=8,dist=0): z=N.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=s*scale; z.inputs['Detail'].default_value=d; z.inputs['Distortion'].default_value=dist; L.new(tc,z.inputs['Vector']); return z.outputs[0]
    def mr(x,a,c,lo=0,hi=1): r=N.new('ShaderNodeMapRange'); r.inputs[1].default_value=a; r.inputs[2].default_value=c; r.inputs[3].default_value=lo; r.inputs[4].default_value=hi; L.new(x,r.inputs[0]); return r.outputs[0]
    def ma(op,x,y): r=N.new('ShaderNodeMath'); r.operation=op; [L.new(q,r.inputs[i]) if hasattr(q,'links') or not isinstance(q,(int,float)) else setattr(r.inputs[i],'default_value',q) for i,q in enumerate((x,y))]; return r.outputs[0]
    def vor(s,w):
        z=N.new('ShaderNodeTexVoronoi'); z.feature='DISTANCE_TO_EDGE'; z.inputs['Scale'].default_value=s*scale; nn=N.new('ShaderNodeTexNoise'); nn.inputs['Scale'].default_value=s*2.2*scale; nn.inputs['Detail'].default_value=6; L.new(tc,nn.inputs['Vector']); mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='LINEAR_LIGHT'; mx.inputs[0].default_value=.22/scale; L.new(tc,mx.inputs[6]); L.new(nn.outputs[1],mx.inputs[7]); L.new(mx.outputs[2],z.inputs['Vector']); return mr(z.outputs[0],0,w,1,0)
    fr=mr(ma('ADD',nz(.22,9,.6),ma('MULTIPLY',nz(3.2,5),.35)),.86-white*.5,1.0-white*.5); cr=ma('MULTIPLY',ma('MAXIMUM',vor(.35,.012),ma('MULTIPLY',vor(1.3,.012),.6)),crack); w=ma('MINIMUM',ma('ADD',ma('MULTIPLY',fr,.85),ma('MULTIPLY',cr,.7)),1)
    x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(w,x.inputs[0]); x.inputs[6].default_value=(*dark,1); x.inputs[7].default_value=(.72,.83,.9,1); L.new(x.outputs[2],b.inputs['Base Color']); L.new(mr(w,0,1,rough,.75),b.inputs['Roughness']); bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.35; bp.inputs['Distance'].default_value=.04; L.new(ma('ADD',ma('MULTIPLY',fr,.6),ma('SUBTRACT',ma('MULTIPLY',nz(14,4),.12),cr)),bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal']); b.inputs['IOR'].default_value=1.31; return m
def shard(R,s,M,z=0,th=.05):
    n=R.randint(4,6); a=sorted(R.uniform(0,6.283) for _ in range(n)); 
    if max((a[(i+1)%n]-a[i])%6.283 for i in range(n))>2.6: a=[i*6.283/n+R.uniform(-.3,.3) for i in range(n)]
    p=[(s*R.uniform(.6,1)*math.cos(q),s*R.uniform(.6,1)*math.sin(q)) for q in a]; v=[(x,y,-th/2) for x,y in p]+[(x*.93,y*.93,th/2) for x,y in p]; return mesh('shard',v,[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],M,False)
def iceglass(): return mat('iceglass',(.62,.82,.9),.12,trans=.55,bump=.5,nscale=9,ior=1.31)
def shikara(name='shikara',canopy=True,col=(.62,.36,.015),snow=.35):
    """flat-bottomed Dal Lake boat, 7 m, bow towards +x"""
    P=mat('paint',col,.45,tex='weathered_planks',scale=.6,mix=(col[0]*2.6,col[1]*2.6,col[2]*2.6),snow=0,normal=.6); red=mat('trim',(.33,.025,.02),.5,bump=.2,nscale=20); inn=mat('inner',tex='brown_planks_03',scale=.7,mix=(.9,.7,.55)); obs=[]; n=46; L_=3.6
    def sec(t,off=0,top=0):
        x=L_*t; w=.62*(1-abs(t)**2.6)+.13; sh=.52*abs(t)**2.7+(.1*max(0,t)**5); d=.36*(1-abs(t)**3.2)+.05; return x,w-off,sh,d
    ts=np.linspace(-1,1,n); outr=[];inr=[]
    for t in ts:
        x,w,z,d=sec(t); outr.append([(x,-w,z+d),(x,-w*.94,z+d*.5),(x,-w*.8,z),(x,0,z-.015),(x,w*.8,z),(x,w*.94,z+d*.5),(x,w,z+d)]); inr.append([(x,-w+.045,z+d),(x,-w*.86+.03,z+.06),(x,0,z+.05),(x,w*.86-.03,z+.06),(x,w-.045,z+d)])
    obs+=[loft('hull',outr,P,smooth=False),loft('in',[s[::-1] for s in inr],inn,smooth=False)]
    for s in (-1,1):
        for dz,r,M in ((.0,.028,red),(-.13,.012,red)): obs.append(loft('rail',[[(sec(t)[0]+0,s*(sec(t)[1]+.012*(dz<0)-.02*(dz<0))+r*math.cos(a),sec(t)[2]+sec(t)[3]+dz*(1-abs(t)**3)+r*math.sin(a)) for a in np.linspace(0,6.283,9)[:-1]] for t in ts],M,close=True))
    dk=[[(sec(t)[0],-sec(t)[1]+.02,sec(t)[2]+sec(t)[3]-.02),(sec(t)[0],sec(t)[1]-.02,sec(t)[2]+sec(t)[3]-.02)] for t in np.linspace(.5,1,14)]; obs.append(loft('deck',dk,P,smooth=False)); obs.append(loft('deck2',[[(-p[0],p[1],p[2]) for p in s][::-1] for s in dk],P,smooth=False))
    if canopy:
        cu=mat('curtain',(.3,.012,.025),.85,bump=.3,nscale=30); fab=mat('awning',(.68,.6,.36),.9,tex='wool_boucle',scale=2,mix=(1,.86,.5),snow=snow); cus=mat('cushion',(.36,.03,.03),.9,tex='wool_boucle',scale=3,mix=(.7,.06,.07)); x0,x1=-1.75,.75
        for x in (x0,-.5,x1):
            for s in (-1,1): obs.append(rod((x,s*.6,.35),(x,s*.6,1.52),.028,red))
        ro=[]
        for x in np.linspace(x0-.35,x1+.45,16): ro.append([(x,.84*math.sin(a),1.42+.42*math.cos(a)**.8+.05*math.sin(x*5)*0+(.10*max(0,abs((x-(x0+x1)/2)/1.6)**3))) for a in np.linspace(-1.5,1.5,17)])
        o=loft('roof',ro,fab); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.025; obs.append(o)
        for s in (-1,1):
            for xa,w in ((x0+.02,.34),(x1-.3,.3),(-.62,.24)): obs.append(loft('cur',[[(xa+w*(j/18)*(1-.45*math.sin(math.pi*min(1,k/7)**1.5*.5)),s*(.6+.03*math.sin(j*1.9)),1.5-1.0*k/8) for j in range(19)] for k in range(9)],cu))
            obs.append(loft('val',[[(x,s*(.835+.008*math.sin(x*40)),1.44-.0-dz*(1+.35*abs(math.sin(x*7)))) for dz in (0,.13)] for x in np.linspace(x0-.35,x1+.45,60)],cu))
        obs+=[box((-1.3,0,.42),(.7,.95,.22),cus,bev=.06),box((-1.62,0,.75),(.16,.95,.55),cus,rot=(0,-.2,0),bev=.06),box((.35,0,.4),(.5,.95,.2),cus,bev=.06)]
    for o in obs:
        for m in list(o.modifiers): bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier=m.name)
    return join(obs,name)
def snowslab(cx,cy,z,lx,ly,th,M,seed=0,pitch=0,nx=60,ny=24):
    """thick soft snow cover for a roof, rounded and slumping at its edges"""
    v=[];
    for i in range(nx):
        for j in range(ny):
            u=i/(nx-1)*2-1; w=j/(ny-1)*2-1; e=(1-abs(u)**10)*(1-abs(w)**6); wob=.05*noise.noise(V((u*lx*.9+seed,w*ly,seed))); x=cx+u*(lx/2+wob*2+.05); y=cy+w*(ly/2+wob+.05); base=z+pitch*(1-abs(w)); v.append((x,y,base-.06+(th+.06)*max(0,e)**.45*(1+.25*fbm(x,y,.8,4,seed))))
    f=[(i*ny+j,(i+1)*ny+j,(i+1)*ny+j+1,i*ny+j+1) for i in range(nx-1) for j in range(ny-1)]; return mesh('snowslab',v,f,M)
def houseboat(name,L_=19,W=4.4,col=(.95,.55,.3),roof=(.5,.09,.05),SN=None,seed=0,lights=False):
    wood=mat('hbwood',tex='wood_plank_wall',scale=.35,mix=col,snow=0); dark=mat('hbdark',tex='medieval_wood',scale=.5,mix=(.5,.36,.28)); rf=mat('hbroof',roof,.7,bump=.2,nscale=8); gl=mat('hbglass',(.02,.03,.035),.1) if not lights else mat('hbglass',(.6,.3,.08),.3,emit=(1,.48,.14),estr=4.5); wh=mat('hbframe',(.6,.55,.42),.6); SN=SN or snowmat(); obs=[]
    hull=[]; 
    for t in np.linspace(-1,1,20): w=W/2*(1-.25*abs(t)**6); z=.55*abs(t)**5; x=t*(L_/2+.8); hull.append([(x,-w,.75+z*.4),(x,-w*.93,-.1+z),(x,w*.93,-.1+z),(x,w,.75+z*.4)])
    obs.append(loft('hull',hull,dark,smooth=False)); obs.append(box((0,0,.72),(L_+.6,W*.97,.08),dark)); ver=2.4; x0=-L_/2+ver; x1=L_/2-.6; cx=(x0+x1)/2; H=2.5; obs.append(box((cx,0,.75+H/2),(x1-x0,W*.88,H),wood))
    nw=int((x1-x0)/1.55)
    for s in (-1,1):
        for i in range(nw):
            x=x0+(i+.5)*(x1-x0)/nw; y=s*W*.44; obs+=[box((x,y+s*.02,2.05),(.82,.05,1.15),wh),box((x,y+s*.045,2.05),(.68,.03,1.0),gl,bev=0),box((x,y+s*.06,2.05),(.04,.03,1.0),wh,bev=0),box((x,y+s*.06,2.25),(.68,.03,.04),wh,bev=0),box((x,y+s*.09,1.38),(1.0,.14,.06),dark)]
        obs.append(box((cx,s*W*.45,1.0),(x1-x0,.05,.3),dark)); obs.append(box((0-.0,s*W*.49,3.24),(L_+.2,.07,.24),dark))
        for i in range(int(L_/.36)): obs.append(box((-L_/2+.2+i*.36,s*W*.497,3.06),(.2,.04,.2),wh,rot=(0,.785,0),bev=0))
    for y in np.linspace(-W*.43,W*.43,5): obs.append(rod((-L_/2+.15,y,.75),(-L_/2+.15,y,3.2),.055,wh)); 
    obs+=[box((-L_/2+.15,0,1.55),(.07,W*.86,.07),wh)]+[rod((-L_/2+.15,y,.78),(-L_/2+.15,y,1.55),.025,wh,n=6) for y in np.linspace(-W*.41,W*.41,17)]
    obs+=[box((x0,0,1.85),(.08,.95,2.1),dark),box((0,0,3.3),(L_+.5,W+.35,.12),rf)]
    o=join(obs,name); sn=snowslab(0,0,3.36,L_+.5,W+.35,.42,SN,seed); return join([o,sn],name)
def baretree(name,h=9,seed=1,M=None,poplar=True,snow=.45):
    R=random.Random(seed); M=M or mat('bark',tex='bark_brown_02' if os.path.exists(AS+'t/bark_brown_02_d.jpg') else 'medieval_wood',scale=.8,mix=(.42,.36,.33),snow=snow); c=bpy.data.curves.new(name,'CURVE'); c.dimensions='3D'; c.bevel_depth=1; c.bevel_resolution=1; c.materials.append(M)
    def br(p,d,L,r,lev):
        k=7 if lev<2 else 4; s=c.splines.new('POLY'); s.points.add(k-1); pts=[]
        for i in range(k):
            t=i/(k-1); s.points[i].co=(*p,1); s.points[i].radius=r*(1-t*.78); pts.append((p.copy(),d.copy(),r*(1-t*.78))); d=(d+V((R.gauss(0,.11),R.gauss(0,.11),.1 if lev else R.gauss(0,.02)))).normalized(); p=p+d*L/(k-1)
        if lev<3:
            for _ in range((30 if poplar else 15) if lev==0 else (7 if lev==1 else 5)):
                t=R.uniform(.16 if lev==0 else .15,1); a=pts[min(k-1,int(t*(k-1)))]; b=pts[min(k-1,int(t*(k-1))+1)]; q=a[0].lerp(b[0],R.random()); sd=V((R.gauss(0,1),R.gauss(0,1),0)).normalized(); up=1.7 if poplar else .55; nd=(sd+a[1]*up).normalized(); br(q,nd,L*(R.uniform(.16,.3) if lev==0 and poplar else R.uniform(.34,.6))*(1.15-t*.55),a[2]*R.uniform(.35,.55),lev+1)
    br(V((0,0,-.1)),V((0,0,1)),h,h*.016,0); return link(bpy.data.objects.new(name,c))
def inst(o,loc,rot=0,s=1):
    q=o.copy(); q.location=loc; q.rotation_euler=(0,0,rot) if isinstance(rot,(int,float)) else rot; q.scale=(s,)*3 if isinstance(s,(int,float)) else s; q.animation_data_clear(); return link(q)
def mist(density=.004,col=(.75,.86,.95),size=(900,900,60),c=(0,200,20)):
    o=box(c,size,None or bpy.data.materials.new('mist'),bev=0); m=o.data.materials[0]; m.use_nodes=True; N=m.node_tree.nodes; N.clear(); u=N.new('ShaderNodeOutputMaterial'); v=N.new('ShaderNodeVolumePrincipled'); v.inputs['Density'].default_value=density; v.inputs['Color'].default_value=(*col,1); m.node_tree.links.new(v.outputs[0],u.inputs['Volume']); return o
def snowfall(n,box_,sz=.012,seed=0,vel=(.3,.1,-1.1),f1=200,fps=15,M=None):
    """individual flakes as one point-instanced mesh, wrapped so snow never runs out"""
    R=np.random.default_rng(seed); lo,hi=[np.array(q,float) for q in box_]; p=lo+R.random((n,3))*(hi-lo); s=sz*R.uniform(.45,1.05,n); g_=1.618; oc=np.array([(-1,g_,0),(1,g_,0),(-1,-g_,0),(1,-g_,0),(0,-1,g_),(0,1,g_),(0,-1,-g_),(0,1,-g_),(g_,0,-1),(g_,0,1),(-g_,0,-1),(-g_,0,1)])/2.4; of=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]; M=M or mat('flake',(.95,.97,1),.6,emit=(.8,.9,1),estr=.25)
    o=mesh('snowfall',(p[:,None]+oc[None]*s[:,None,None]).reshape(-1,3),[(a+12*i,b+12*i,c+12*i) for i in range(n) for a,b,c in of],M); wob=R.uniform(0,6.28,(n,2)); V_=np.array(vel)*R.uniform(.7,1.3,(n,1))
    def upd(t):
        q=p+V_*t+np.c_[np.sin(t*2+wob[:,0]),np.cos(t*1.7+wob[:,1]),np.zeros(n)]*.06; q=lo+np.mod(q-lo,hi-lo); o.data.vertices.foreach_set('co',(q[:,None]+oc[None]*s[:,None,None]).reshape(-1).astype(np.float32)); o.data.update()
    return upd
def fir(name,H=11,seed=1,load=1.,SN=None,W=.24):
    """snow-laden deodar: whorls of drooping needle fronds, each carrying its own clump of snow"""
    R=random.Random(seed); ng=mat('needle',(.018,.045,.032),.75,noise=.6,nscale=3); SN=SN or snowmat(); tk=mat('trunk',tex='medieval_wood',scale=.7,mix=(.35,.26,.2)); v=[];f=[];sv=[];sf=[]; z=H*.07; k=0
    while z<H*.985:
        q=z/H; L_=H*W*(1-q)**.8*(1.0+.0*k)+.1; n=max(4,int(13*(1-q)+4)); of=R.random()*6.28
        for i in range(n):
            a=of+i*6.283/n+R.gauss(0,.12); l=L_*R.uniform(.75,1.15); d=np.array([math.cos(a),math.sin(a)]); s_=np.array([-d[1],d[0]]); rise=.16*l; droop=R.uniform(.42,.62)*l*load; P=lambda t: np.array([*(d*l*t),z+rise*t-droop*t**2])
            for j in range(int(26+30*(1-q))):
                t=R.uniform(.08,1); c=P(t); side=R.choice((-1,1)); w=l*.36*(1-t*.72)*R.uniform(.6,1.1); e=c+np.array([*(s_*side*w+d*w*.75),-.22*w-.05*l*R.random()]); m=(e-c); ax=np.cross(m,[0,0,1]); ax/=np.linalg.norm(ax)+1e-6
                for u in np.linspace(.1,1,6):
                    b=c+m*u; nl=(.05+.05*(1-u))*(.6+.06*H)*1.5
                    for sg in (-1,1): o=len(v); tip=b+ax*sg*nl+m/np.linalg.norm(m)*nl*.8-np.array([0,0,nl*.35]); v+= [b-m*.03,b+m*.05,tip]; f.append((o,o+1,o+2))
            # snow clump lying along the frond
            for cl in range(4):
                nu,nw=7,6; o=len(sv); t0=.1+.24*cl+R.uniform(-.03,.03); tl=R.uniform(.24,.34); off=R.uniform(-.1,.1)*l*(1-t0); w0=l*R.uniform(.12,.2)*(1.15-.6*t0)
                for iu in range(nu):
                    u=iu/(nu-1); t=min(1.08,t0+tl*u); c=P(t); w=w0*math.sin(math.pi*(.06+.88*u))**.55
                    for iw in range(nw): y=iw/(nw-1)*2-1; g=w*y; e_=math.sin(math.pi*(.06+.88*u))**.5; sv.append(c+np.array([*(s_*(g+off)+d*R.gauss(0,.012)*l),-.02+(.075*l*load+.03)*e_*(1-y*y)**.5*(.75+.5*R.random())-.32*abs(g+off)]))
                sf+=[(o+a_*nw+b_,o+a_*nw+b_+1,o+(a_+1)*nw+b_+1,o+(a_+1)*nw+b_) for a_ in range(nu-1) for b_ in range(nw-1)]
        z+=H*.03*(1.25-.5*q); k+=1
    a=mesh('n',v,f,ng,False); b=mesh('s',sv,sf,SN); c=rod((0,0,-.2),(0,0,H*.98),H*.014,tk,r2=.01); return join([a,b,c],name)
def boulder(name,seed,s=1,SN=None,snow=.24):
    """rock with a fat pillow of snow on its top"""
    rk=bpy.data.materials.get('rock') or mat('rock',tex='rock_face_03',scale=.6,mix=(.42,.44,.48)); SN=SN or snowmat(); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5,radius=s); o=bpy.context.object; o.data.materials.append(rk); sh=V((random.Random(seed).uniform(.9,1.5),random.Random(seed+9).uniform(.8,1.2),.72)); top=[]
    for v in o.data.vertices: n=v.co.normalized(); r=s*(1+.32*noise.fractal(n*1.1+V((seed*3.1,0,0)),1,2,4)); v.co=V((n.x*r*sh.x,n.y*r*sh.y,n.z*r*sh.z))
    o.data.shade_smooth(); q=o.copy(); q.data=o.data.copy(); q.data.materials.clear(); q.data.materials.append(SN); link(q)
    for v in q.data.vertices:
        n=v.co.normalized(); u=max(0,min(1,(n.z-.05)/.5)); u=u*u*(3-2*u); v.co=v.co*(1-.05*(1-u))*(1+.02*u)+V((0,0,snow*s*u*(1+.3*noise.noise(v.co*1.5/s))))
    return join([o,q],name)
def hut(name,W=6,D=5,H=2.7,SN=None,lit=True,col=(.8,.55,.36),seed=0):
    """Kashmiri mountain house: timber walls on a stone base, steep roof under deep snow"""
    SN=SN or snowmat(); wd=mat('hwood',tex='wood_plank_wall',scale=.4,mix=col); dk=mat('hdark',tex='medieval_wood',scale=.5,mix=(.42,.3,.22)); st=mat('hstone',tex='rock_face_03',scale=.7,mix=(.6,.58,.55)); gl=mat('hglass',(.7,.36,.1),.3,emit=(1,.47,.13),estr=7 if lit else 0) if lit else mat('hglass',(.03,.04,.05),.1); ob=[box((0,0,.3),(W+.15,D+.15,.7),st),box((0,0,.6+H/2),(W,D,H),wd)]
    for x in (-W/2,W/2):
        for y in (-D/2,D/2): ob.append(box((x,y,.6+H/2),(.2,.2,H),dk))
    for x in ([-W*.3,W*.3]): ob+=[box((x,-D/2-.02,2.05),(1.1,.1,1.3),dk),box((x,-D/2-.06,2.05),(.92,.05,1.12),gl,bev=0),box((x,-D/2-.09,2.05),(.05,.04,1.12),dk,bev=0),box((x,-D/2-.09,2.1),(.92,.04,.05),dk,bev=0)]
    ob+=[box((0,-D/2-.04,1.6),(1.0,.1,2.0),dk)]; 
    for y in (-D*.2,D*.22): ob+=[box((-W/2-.02,y,2.05),(.1,1.0,1.2),dk),box((-W/2-.06,y,2.05),(.05,.84,1.04),gl,bev=0),box((W/2+.02,y,2.05),(.1,1.0,1.2),dk),box((W/2+.06,y,2.05),(.05,.84,1.04),gl,bev=0)]
    e=.6+H; ph=D*.52; ob.append(mesh('gab',[(-W/2,-D/2,e),(-W/2,D/2,e),(-W/2,0,e+ph),(W/2,-D/2,e),(W/2,D/2,e),(W/2,0,e+ph)],[(0,2,1),(3,4,5)],wd,False))
    for s in (-1,1): a=math.atan2(ph,D/2); l=math.hypot(ph,D/2)+.7; m=V((0,s*(D/4+.22),e+ph/2-.2)); ob.append(box(m,(W+1.1,l,.1),dk,rot=(-s*a,0,0)))
    nx,ny=60,36; v=[]
    for i in range(nx):
        for j in range(ny): u=i/(nx-1)*2-1; w=j/(ny-1)*2-1; ed=max(0,(1-abs(u)**12)*(1-abs(w)**9)); x=u*(W/2+.62+.05*noise.noise(V((w*4,seed,0)))); y=w*(D/2+.62+.07*noise.noise(V((u*6,seed+3,0)))); v.append((x,y,e+ph-abs(y)*ph/(D/2)*(1-.12*math.exp(-abs(y)*3))+.02+.48*ed**.4*(1+.2*fbm(x,y,.7,4,seed))-.06*(1-ed)))
    ob.append(mesh('rs',v,[(i*ny+j,(i+1)*ny+j,(i+1)*ny+j+1,i*ny+j+1) for i in range(nx-1) for j in range(ny-1)],SN)); ob+=[box((W*.28,D*.1,e+ph+.25),(.55,.55,1.2),st),box((W*.28,D*.1,e+ph+.92),(.66,.66,.2),SN,bev=.08)]
    return join(ob,name)
def icicles(name,a,b,n,lmin,lmax,seed=0,M=None,r=.02):
    R=random.Random(seed); M=M or iceglass(); ob=[]
    for i in range(n):
        p=V(a).lerp(V(b),(i+R.random())/n); l=R.uniform(lmin,lmax)*R.random()**.6+lmin*.3; s=[]
        for t in np.linspace(0,1,9): k=r*(1-t)**.8*(1+.18*math.sin(t*22+i))*(.6+l/lmax*.7)+.0008; s.append([(p.x+k*math.cos(q),p.y+k*math.sin(q),p.z-l*t) for q in np.linspace(0,6.283,11)[:-1]])
        ob.append(loft('ic',s,M,close=True))
    return join(ob,name)
def smoke(name,loc,h=1,r=.12,dens=3,col=(.9,.93,.96)):
    """procedural steam/smoke column, move(t) makes it rise"""
    o=box((loc[0],loc[1],loc[2]+h/2),(r*3.4,r*3.4,h),bpy.data.materials.new(name),bev=0); m=o.data.materials[0]; m.use_nodes=True; N=m.node_tree.nodes; L=m.node_tree.links; N.clear(); u=N.new('ShaderNodeOutputMaterial'); p=N.new('ShaderNodeVolumePrincipled'); p.inputs['Color'].default_value=(*col,1); L.new(p.outputs[0],u.inputs['Volume']); tc=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); L.new(tc.outputs['Generated'],mp.inputs[0]); mp.inputs['Scale'].default_value=(1,1,h/(r*3.4)*.6); z=N.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=2.6; z.inputs['Detail'].default_value=5; z.inputs['Distortion'].default_value=1.2; L.new(mp.outputs[0],z.inputs['Vector']); mr=N.new('ShaderNodeMapRange'); mr.inputs[1].default_value=.5; mr.inputs[2].default_value=.72; L.new(z.outputs[0],mr.inputs[0]); sp=N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'],sp.inputs[0])
    def ma(op,x,y,c=False):
        r_=N.new('ShaderNodeMath'); r_.operation=op; r_.use_clamp=c
        for i,q in enumerate((x,y)):
            if isinstance(q,(int,float)): r_.inputs[i].default_value=q
            else: L.new(q,r_.inputs[i])
        return r_.outputs[0]
    dx=ma('SUBTRACT',sp.outputs[0],.5); dy=ma('SUBTRACT',sp.outputs[1],.5); rr=ma('SQRT',ma('ADD',ma('MULTIPLY',dx,dx),ma('MULTIPLY',dy,dy)),0); wd=ma('ADD',.16,ma('MULTIPLY',sp.outputs[2],.3)); fall=ma('SUBTRACT',1,ma('DIVIDE',rr,wd),True); d=ma('MULTIPLY',ma('MULTIPLY',mr.outputs[0],fall),ma('MULTIPLY',ma('SUBTRACT',1,sp.outputs[2]),dens)); L.new(d,p.inputs['Density'])
    def mv(t): mp.inputs['Location'].default_value=(0,0,-t*.55)
    return mv
