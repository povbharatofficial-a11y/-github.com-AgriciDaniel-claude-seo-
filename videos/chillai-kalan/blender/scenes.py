import sys,os,time; sys.path.insert(0,'.')
from kit.scenery import *
from kit.human import *
L=lambda a,b,t:a+(b-a)*t
def E(t,a,b): t=max(0,min(1,(t-a)/(b-a))); return t*t*(3-2*t)
def path(c,t,a,b,p0,p1,l0,l1,ease=False,roll=(0,0),shake=0):
    k=E(t,a,b) if ease else (t-a)/(b-a); s=V((noise.noise(V((t*1.7,1,0))),noise.noise(V((t*1.9,5,0))),noise.noise(V((t*2.1,9,0)))))*(.03+shake); aim(c,V(p0).lerp(V(p1),k)+s,V(l0).lerp(V(l1),k)+s*.5,math.radians(L(*roll,k)))
PAL=[((1.1,.6,.32),(.42,.08,.05)),((.72,.4,.24),(.1,.2,.14)),((1.2,.8,.4),(.5,.2,.06)),((.55,.62,.6),(.12,.16,.3)),((1.0,.45,.25),(.3,.06,.05))]
def lake(mode='day',hbs=0,trees=0,white=.45,crack=1,mt=True,lit=False,size=1500,mdist=260,mh=95,ice=True):
    SN=snowmat(); W=dict(SN=SN)
    if ice: W['ice']=mesh('ice',[(-size,-size,0),(size,-size,0),(size,size,0),(-size,size,0)],[(0,1,2,3)],icemat(white=white,crack=crack))
    if mt: mountains(dist=mdist,h=mh,arc=(-85,85))
    W['hb']=[houseboat('hb%d'%i,17+i*1.5,col=PAL[i][0],roof=PAL[i][1],SN=SN,seed=i,lights=lit) for i in range(hbs)]; W['tr']=[baretree('t%d'%i,9+i*2,i+1) for i in range(trees)]; light(mode); return W
def light(mode):
    if mode=='day': world('snow_field_puresky',.85,tint=(.78,.92,1.08)); sun(60,20,2)
    if mode=='cold': world('snow_field_puresky',.62,tint=(.5,.8,1.05)); sun(70,16,.9,(.75,.9,1))
    if mode=='warm': world('snow_field_puresky',.6,tint=(.8,.88,1.1)); sun(-62,11,3.6,(1,.62,.34),2)
    if mode=='dusk': world(None,.32,tint=(.16,.3,.62)); sun(60,24,.35,(.55,.7,1))
    if mode=='night': world(None,.16,tint=(.12,.24,.6)); sun(50,38,.55,(.55,.7,1))
    if mode=='summer': world('kloofendal_overcast_puresky',.8); sun(55,38,4,(1,.93,.8))
def hidden(o): o.location=(0,0,-900)
def man(W,loc,face,**k):
    b,rig,ph=kashmiri(**k); rig.location=loc; rig.rotation_euler=(0,0,math.radians(face)); [grip(rig,s) for s in 'lr']; H={}
    for s,sx in (('l',1),('r',-1)): e,p=ik(rig,s); e.parent=p.parent=rig; p.location=(sx*.75,.35,.95); H[s]=e
    return b,rig,H
def oar(M,l=2.5,spade=True):
    o=[rod((0,0,-l),(0,0,.12),.019,M)]
    if spade: o.append(box((0,0,-l-.14),(.2,.03,.36),M,bev=.012))
    return join(o,'oar')
def hold(rig,H,O,top,bot,lead='l',gap=.62):
    """oar through both hands; points are in the man's own space (he faces -y)"""
    top,bot=V(top),V(bot); d=(bot-top).normalized(); O.parent=rig; O.location=top; O.rotation_euler=(-d).to_track_quat('Z','Y').to_euler(); o='r' if lead=='l' else 'l'
    for s,q in ((lead,0),(o,gap)): h=top+d*q; a=V((.07 if s=='r' else -.07,.07,.02)); H[s].location=h+V((.05 if s=='l' else -.05,.075,.0))
def lean(rig,f,side=0,head=0): rot(rig,'spine_01',x=f*.4,z=side); rot(rig,'spine_02',x=f*.3); rot(rig,'spine_03',x=f*.3); rot(rig,'neck_01',x=head*.5); rot(rig,'head',x=head*.5)
def burst(n,M,c,seed,spread=1.,up=3.2,s=.1,t0=0):
    R=random.Random(seed); K=[]
    for i in range(n):
        o=shard(R,s*R.uniform(.3,1.4),M,th=s*.25); a=R.uniform(0,6.28); v=R.uniform(.3,1)*spread; K.append((o,V((v*math.cos(a),v*math.sin(a),R.uniform(.4,1)*up)),V([R.uniform(-9,9) for _ in range(3)])))
    def u(t):
        q=t-t0
        for o,v,w in K:
            if q<0: o.location=(0,0,-50); continue
            p=V(c)+v*q+V((0,0,-4.9*q*q)); g=c[2]-.03; o.location=p if p.z>g or q<.1 else V((p.x,p.y,g)); o.rotation_euler=w*min(q,.9)
    return u
# ------------------------------------------------------------------ shots: each returns update(t)
def A1(a,b,var=0):
    W=lake('cold' if var==0 else 'dusk',3,2,white=.2,lit=var==1); R=random.Random(3); T=W['hb']
    for r in range(4):
        for i in range(6): inst(R.choice(T),(-62+i*23+r*7+R.uniform(-1,1),16+r*10.5,0),R.choice((0,math.pi))+R.uniform(-.05,.05))
    for i in range(40): inst(R.choice(W['tr']),(R.uniform(-80,80),62+R.random()*30,0),R.random()*6,R.uniform(.7,1.2))
    for i in range(22): inst(R.choice(W['tr']),(R.uniform(-60,60),R.choice((21.3,31.8,42.3)),0),R.random()*6,R.uniform(.5,.8))
    s=shikara(); 
    for i in range(7): inst(s,(R.uniform(-32,32),R.uniform(-9,11),0),R.random()*6)
    [hidden(o) for o in T+W['tr']+[s]]; c=camera((0,0,9),(0,9,0),24); sn=snowfall(1500,((-14,-34,0),(14,24,22)),.03)
    def u(t):
        sn(t)
        if var==0: k=(t-a)/(b-a); path(c,t,a,b,(4,-34,17),(-1,6,4.6),(0,28,0),(-2,40,2.5),roll=(-12,5))
        else: path(c,t,a,b,(-14,-20,12),(10,-14,10),(-2,22,0),(2,24,1.5),True)
    return u
def A2(a,b):
    W=lake('cold',4,2,white=.35); T=W['hb']
    for i in range(6): 
        for s in (-1,1): inst(T[(i*2+(s>0))%4],(s*4.6,4+i*20,0),math.pi/2+(s>0)*math.pi)
    for i in range(14): inst(W['tr'][i%2],((-1)**i*8.2,2+i*8,0),i,.8)
    [hidden(o) for o in T+W['tr']]; c=camera((0,-8,1),(0,9,1),20); sn=snowfall(1800,((-4,-14,0),(4,40,6)),.012)
    def u(t): sn(t); path(c,t,a,b,(.7,-14,2.6),(-.4,15,.42),(0,20,2.4),(0,40,2.6),roll=(9,-7),shake=.05)
    return u
def T1(a,b):
    SN=snowmat(); w=mat('w',tex='medieval_wood',scale=.9,mix=(.5,.4,.34)); box((0,.16,1),(5,.12,4),w); br=mat('brass',(.42,.27,.1),.35,metal=1,bump=.25,nscale=30,snow=.42); ir=mat('iron',(.1,.09,.085),.5,metal=.7,bump=.4,nscale=30,snow=.5); IC=iceglass()
    rod((0,.1,-1.5),(0,.1,1.02),.024,ir); rod((0,.1,1.0),(0,-.03,1.0),.024,ir); rod((0,-.02,1.0),(0,-.17,1.0),.021,br); rod((0,-.035,1.0),(0,-.06,1.0),.036,br); rod((0,-.1,1.0),(0,-.1,1.05),.017,br); rod((-.055,-.1,1.058),(.055,-.1,1.058),.0085,br); [rod((s*.055,-.1,1.058),(s*.07,-.1,1.063),.013,br,.009) for s in (-1,1)]
    s=[]; 
    for q in np.linspace(0,1.45,9): s.append([(.019*math.cos(e),-.165-.042*math.sin(q)-.019*math.sin(e)*math.sin(q)*1+0,1.0-.042*(1-math.cos(q))+.019*math.sin(e)*math.cos(q)) for e in np.linspace(0,6.283,17)[:-1]])
    loft('sp',s,br,close=True); rod((0,-.207,.962),(0,-.207,.935),.022,br)
    main=icicles('m',(0,-.207,.94),(.0005,-.207,.94),1,.34,.34,3,IC,.017); icicles('i1',(-.0,-.02,.978),(0,-.16,.978),7,.03,.11,5,IC,.005); icicles('i2',(-.5,.085,1.34),(.5,.085,1.34),26,.05,.24,8,IC,.008); box((0,.06,1.37),(3,.18,.05),w); 
    v=[(x,y,1.395+.05*max(0,1-abs((y-.05)/.11)**4)**.5*(1+.4*noise.noise(V((x*9,y*9,1))))) for x in np.linspace(-1,1,90) for y in np.linspace(-.06,.16,14)]; mesh('ls',v,[(i*14+j,(i+1)*14+j,(i+1)*14+j+1,i*14+j+1) for i in range(89) for j in range(13)],SN)
    v=[(x,y,1.018+.028*max(0,1-(x/.03)**4-((y+.06)/.09)**4)**.5) for x in np.linspace(-.032,.032,14) for y in np.linspace(-.15,.03,24)]; gb=ground('g',5,60,lambda x,y:.35+.06*fbm(x,y,1.4),SN); bk=gltf('wooden_bucket_01',h=.24); bk.location=(0,-.21,.37); snowify(bk.data.materials[0],.5)
    dr=sdfmesh('drop',lambda x,y,z:np.sqrt(x*x+y*y+(z*.75)**2)-.0085,(-.02,)*3,(.02,)*3,.0018,IC); light('cold'); area((-.8,-1.0,1.7),(0,-.1,.95),14,.5,(.75,.9,1)); area((.7,-.1,.8),(0,-.18,.9),7,.25,(1,.75,.5)); bu=burst(46,IC,(0,-.2,.74),4,.75,1.3,.03,a+1.02); c=camera((0,-1,1),(0,0,1),52,2.2); sn=snowfall(500,((-.7,-1.3,.4),(.7,.1,1.7)),.0028,vel=(.08,0,-.35))
    def u(t):
        k=t-a; main.scale=(1,1,1) ; g=E(k,0,.95); main.scale=(L(.45,1,g),)*2+(L(.12,1,g),); main.location=(0-0*(1-main.scale[0]),-.207*(1-main.scale[1]),.94*(1-main.scale[2])); dr.location=(0,-.207,.92-4.9*max(0,k)**2 if k<.3 else -9); bu(t); sn(t)
        if k<1.0: path(c,t,a,a+1.0,(-.62,-1.02,1.18),(-.12,-.62,.93),(0,-.12,1.0),(0,-.17,.9),True,(-8,0))
        else: path(c,t,a+1,b,(-.12,-.62,.93),(.3,-.86,.84),(0,-.17,.9),(0,-.16,.92),False,(0,5),.02*max(0,1.35-k))
        c.data.dof.focus_distance=(c.location-V((0,-.2,.92))).length
    return u
def B1(a,b,var=0):
    W=lake('cold' if var==0 else 'day',2,2,white=.5,crack=1); W['hb'][0].location=(-14,24,0); W['hb'][1].location=(12,26,0)
    for i in range(12): inst(W['tr'][i%2],(-30+i*5.5,34+i%3*2,0),i,1)
    [hidden(o) for o in W['tr']]; s=shikara(); s.location=(-1.6,0,.0); IC=iceglass(); b_,rig,H=man(W,(.95,0,.47),68); O=oar(mat('ow',tex='brown_planks_03',scale=1.2)); R=random.Random(7); IM=mat('plate',(.5,.68,.78),.25,bump=.4,nscale=5); ch=[]
    for i in range(95): o=shard(R,R.uniform(.12,.5),IM,th=.06); r=R.uniform(.08,1)**.6*3.5; q=R.uniform(-1.5,1.5); o.location=(2.2+r*math.cos(q)*1.1,r*math.sin(q)*1.2-.3,.02); o.rotation_euler=(R.gauss(0,.13),R.gauss(0,.13),R.random()*6); ch.append((o,o.location.copy(),o.rotation_euler.copy()))
    dw=mesh('water',[(2.0+3.4*math.cos(q)*(1+.18*math.sin(q*5+1)),-.3+3.6*math.sin(q)*(1+.15*math.cos(q*7)),.004) for q in np.linspace(0,6.283,60)[:-1]],[tuple(range(59))],mat('wt',(.004,.016,.024),.06)); P0=1.25; hit=[a+.42+i*P0 for i in range(4)] if var==0 else [a+.7+i*1.5 for i in range(4)]; loc=(2.35,-.55,.05); bs=[burst(34,IC,loc,20+i,1.5,3.4,.085,h) for i,h in enumerate(hit[:3])]; c=camera((5,-4,1.3),(1.2,0,1.3),34,4 if var else 3.2); sn=snowfall(1600,((-5,-6,0),(7,9,6)),.011)
    def u(t):
        n=min(hit,key=lambda h:abs(t-h) if t<=h else abs(t-h)*1.2); q=t-n; k=(1-E(q,-.42,0)) if q<=0 else E(q,.12,.75); lean(rig,L(22,2,k),0,L(12,0,k)); hold(rig,H,O,V((.10,-.50,1.12)).lerp(V((.13,-.50,1.60)),k),V((.2,-1.12,-.42)).lerp(V((.2,-1.55,.02)),k),gap=.36); [z(t) for z in bs]; sn(t); j=max([math.exp(-6*(t-h)) for h in hit if t>=h]+[0]); s.rotation_euler=(.012*math.sin(t*2.1),-.01*j+.006*math.sin(t*1.6),0); rig.location.z=.47+.01*j
        for i,(o,l,r) in enumerate(ch): f=math.exp(-1.2*max(0,(l-V(loc)).length)); o.location=l+V((0,0,.05*f*j+.008*math.sin(t*2+i))); o.rotation_euler=(r.x+.2*f*j*math.sin(t*9+i),r.y+.02*math.sin(t*1.7+i),r.z)
        if var==0: path(c,t,a,b,(4.6,-3.4,.55),(3.5,-3.7,1.75),(1.5,-.2,1.0),(1.1,-.1,1.42),True,(7,-2),.05*j); c.data.dof.focus_distance=(c.location-V((1.2,0,1.4))).length
        else: path(c,t,a,b,(6.2,-3.2,1.2),(3.9,-2.4,1.75),(.6,0,1.35),(1.0,-.05,1.62),True,(0,0),.02*j); c.data.dof.focus_distance=(c.location-V((1.1,0,1.7))).length
    return u
def C1(a,b,var=0):
    W=lake('day' if var==0 else 'warm',2,3,white=.35 if var==0 else .4); s=shikara(canopy=False,col=(.32,.2,.09) if var==0 else (.4,.2,.08)); s.location=(0,0,0); s.rotation_euler=(0,0,math.pi/2); b_,rig,H=man(W,(0,-1.1,.08),180,cloth=(.62,.5,.42) if var==0 else (.95,.5,.3),hatc=(.02,.03,.04) if var==0 else (.05,.012,.01)); O=oar(mat('ow',tex='brown_planks_03',scale=1.2)); R=random.Random(5); g=lambda x,y:max(-.3,(abs(x)-3.4)*.5)*(1+.4*fbm(x,y,.5)) if abs(x)<7 else 1.8+.5*fbm(x,y,.3)
    bank=[]
    if var==0:
        for sx in (-1,1): ground('bk',60,150,lambda x,y:min(1.6,(abs(x)-4.6-.7*noise.noise(V((y*.23,sx*4,0))))*.55)+.12*fbm(x,y,.6),W['SN'],sx*33,22)
        F=[fir('f%d'%i,7+i*2,i+3,SN=W['SN']) for i in range(2)]
        for i in range(34): sx=R.choice((-1,1)); x=sx*R.uniform(7,22); y=R.uniform(-4,48); inst(R.choice(F+W['tr']),(x,y,.8),R.random()*6,R.uniform(.7,1.2))
        hidden(F[0]); hidden(F[1]); h=hut('h',SN=W['SN']); h.location=(-8.5,17,1.2); h.rotation_euler=(0,0,.9)
    else:
        for i in range(26): inst(W['tr'][i%3],(-45+i*3.6,40+R.random()*12,0),i,1)
        W['hb'][0].location=(-15,30,0); W['hb'][1].location=(16,33,0)
    if var==0: [hidden(o) for o in W['hb']]
    [hidden(o) for o in W['tr']]; IM=mat('plate',(.5,.68,.78),.25,bump=.4,nscale=5); [setattr(shard(R,R.uniform(.12,.45),IM,th=.05),'location',(R.uniform(-1.6,1.6)*1.4+R.choice((-1,1))*.9,R.uniform(-2,16),.015)) for _ in range(50)]
    c=camera((0,-5,2),(0,4,1),28 if var==0 else 30,5); sn=snowfall(2000,((-6,-7,0),(6,22,7)),.011)
    allm=[s,rig]
    def u(t):
        v=(t-a)*.55; q=t*2.2; k=.5+.5*math.sin(q); lean(rig,L(4,16,k),4*math.sin(q),0); hold(rig,H,O,V((.24,-.40,1.6)).lerp(V((.26,-.52,1.34)),k),V((.62,-1.2,-.6)).lerp(V((.7,-.35,-.7)),k),lead='r',gap=.4); s.location.y=v; rig.location.y=-1.1+v; s.rotation_euler=(.012*math.sin(t*2),.01*math.sin(t*1.5),math.pi/2); sn(t)
        if var==0: path(c,t,a,b,(1.5,-6.2,3.1),(.7,-4.2,2.2),(0,5,1.0),(0,6,1.2),True)
        else: path(c,t,a,b,(-.9,-4.4,2.25),(-.35,-5.6,2.5),(0,3,1.55),(0,6,1.9),True)
        c.data.dof.focus_distance=(c.location-V((0,-1+v,1.6))).length
    return u
def A3(a,b):
    W=lake('day',2,3,white=.25); s=shikara(); s.location=(0,0,0); s.rotation_euler=(0,0,.5); b_,rig,H=man(W,(1.95,1.07,.42),205); O=oar(mat('ow',tex='brown_planks_03',scale=1.2)); W['hb'][0].location=(-13,30,0); W['hb'][1].location=(10,33,0)
    for i in range(26): inst(W['tr'][i%3],(-50+i*4,44+(i*7)%9,0),i,1)
    [hidden(o) for o in W['tr']]; c=camera((6,-6,2),(0,3,1),30,6); sn=snowfall(1900,((-7,-9,0),(9,12,7)),.012)
    def u(t): k=.5+.5*math.sin(t*2); lean(rig,L(3,8,k)); hold(rig,H,O,(.25,-.4,1.45),V((.75,-.8,-.6)).lerp(V((.75,-.55,-.6)),k),lead='r',gap=.4); sn(t); path(c,t,a,b,(5.8,-5.4,1.5),(3.7,-6.6,2.5),(.5,2,1.7),(.6,3,1.9),True); s.rotation_euler=(.01*math.sin(t*2),0,.5)
    return u
def forest(mode,seed=4,stream=False,n=60,size=80,hutat=None,lit=True,path_=False,slope=.05,trees=3,big=1.):
    SN=snowmat(); W=dict(SN=SN); sx=lambda y:1.1*math.sin(y*.22)+.4*math.sin(y*.5)
    def g(x,y):
        h=.45*fbm(x,y,.12,4,seed)+slope*y
        if stream: d=abs(x-sx(y)); h+= -.75*math.exp(-(d/1.7)**4)
        if path_: d=abs(x-sx(y)*.8); h+= -.28*math.exp(-(d/1.0)**4)
        return h
    ground('g',size,240,g,SN,0,size*.32); T=[fir('f%d'%i,(8+i*2.6)*big,i+seed,SN=SN) for i in range(trees)]; R=random.Random(seed); pts=[]
    while len(pts)<n:
        x,y=R.uniform(-size*.42,size*.42),R.uniform(-3,size*.66)
        if abs(x-sx(y))<(3.4 if stream or path_ else 2.6)+.03*y or (hutat and (x-hutat[0])**2+(y-hutat[1])**2<46) or any((x-p)**2+(y-q)**2<4.5 for p,q in pts): continue
        pts.append((x,y)); inst(R.choice(T),(x,y,g(x,y)-.1),R.random()*6,R.uniform(.65,1.3))
    [hidden(o) for o in T]
    if stream:
        w=mesh('water',[(sx(y)+s*2.4,y,slope*y-.36+.0*s) for y in np.linspace(-14,60,160) for s in (-1,1)],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(159)],mat('wt',(.006,.022,.03),.08,bump=.5,nscale=3.5)); W['water']=w; B=[boulder('b%d'%i,i+seed,.55+.25*i,SN) for i in range(4)]
        for i in range(44): y=-6+i*.95+R.random(); x=sx(y)+R.choice((-1,1))*R.uniform(.5,1.9); inst(B[i%4],(x,y,slope*y-.32),R.random()*6,R.uniform(.45,1.05))
        [hidden(o) for o in B]
    if hutat: h=hut('h',SN=SN,lit=lit); h.location=(hutat[0],hutat[1],g(*hutat[:2])); h.rotation_euler=(0,0,hutat[2]); W['hut']=h
    light(mode); W['g']=g; W['sx']=sx; return W
def F1(a,b,var=0):
    W=forest('day' if var==0 else 'warm',4+var,True,60,hutat=(6.5,17,.5) if var==0 else None); mountains(dist=120,h=62); c=camera((0,-6,1.6),(0,6,1),28,7); sn=snowfall(2200,((-6,-9,-1),(6,14,7)),.011); n=[q for q in W['water'].data.materials[0].node_tree.nodes if q.type=='TEX_NOISE'][0]; nt=W['water'].data.materials[0].node_tree; mp=nt.nodes.new('ShaderNodeMapping'); tc=[q for q in nt.nodes if q.type=='TEX_COORD'][0]; nt.links.new(tc.outputs['Object'],mp.inputs[0]); nt.links.new(mp.outputs[0],n.inputs['Vector'])
    def u(t): sn(t); mp.inputs['Location'].default_value=(0,t*1.6,t*.3); path(c,t,a,b,*(((-1.0,-7.5,1.0),(-.5,-5.0,1.9),(.6,8,1.4),(1.8,12,2.4)) if var==0 else ((1.6,-6,.75),(.3,-2.0,.95),(0,8,1.0),(0,12,1.6))),ease=False)
    return u
def D1(a,b,var=0):
    W=forest('night' if var==0 else 'day',9,False,70,hutat=(1.5,12,.35)); SN=W['SN']; h2=hut('h2',W=5,SN=SN,seed=4); h2.location=(-9,21,W['g'](-9,21)); h2.rotation_euler=(0,0,-.5); mountains(dist=120,h=62); c=camera((0,-6,2),(0,9,2),30); sn=snowfall(2200,((-7,-10,-1),(7,16,9)),.012)
    if var==0: l=area((1.5-1.2,7.4,3.2),(0,2,0),160,2.4,(1,.55,.2))
    def u(t): sn(t); path(c,t,a,b,*(((-4.4,-5,1.3),(-1.2,-1.6,1.9),(1,11,3.4),(1.4,12,3.4)) if var==0 else ((3.6,-6,3.8),(-2.6,-4,2.4),(1,12,3.2),(.8,12,3.3))),ease=True)
    return u
def F2(a,b): 
    W=forest('day',12,False,90,90,slope=.16,big=1.15); mountains(dist=95,h=88,snowline=.62,z0=8); c=camera((0,-6,2),(0,9,2),26); sn=snowfall(1700,((-7,-12,-1),(7,14,12)),.013)
    def u(t): sn(t*1.6); path(c,t,a,b,(-3,-9,2.2),(1.5,-6,8.5),(0,20,7.5),(0,30,11),True)
    return u
def F3(a,b):
    W=forest('cold',15,False,130,110,slope=.1); mountains(dist=95,h=70,z0=4); c=camera((0,-6,12),(0,9,2),26)
    def u(t): path(c,t,a,b,(-5,-22,15),(1,-7,16.5),(0,14,3),(2,26,7),roll=(-5,2))
    return u
def F5(a,b):
    W=forest('cold',21,False,85,70,path_=True); W['g']; c=camera((0,-6,2),(0,9,2),26,6); sn=snowfall(2400,((-5,-9,-1),(5,18,7)),.011)
    def u(t): sn(t); y0,y1=L(-7,5,(t-a)/(b-a)),0; x=W['sx'](y0)*.8; aim(c,(x+.05*math.sin(t*5),y0,W['g'](x,y0)+1.55+.035*abs(math.sin(t*5))),(W['sx'](y0+8)*.8,y0+8,W['g'](0,y0+8)+2.3)); 
    return u
def A5(a,b):
    W=lake('day',2,2,white=.62,crack=1); s=[shikara('s%d'%i,col=q,snow=.75) for i,q in enumerate([(.62,.36,.015),(.05,.2,.32)])]
    for i in range(5): q=inst(s[i%2],(-4.2+i*2.0,2+i*.5,-.02),1.2+.12*math.sin(i*4)); q.rotation_euler=(.03*math.sin(i*5),0,1.2+.12*math.sin(i*4))
    [hidden(o) for o in s]; W['hb'][0].location=(-8,22,0); W['hb'][1].location=(13,24,0); [inst(W['tr'][i%2],(-30+i*6,30,0),i,1) for i in range(11)]; [hidden(o) for o in W['tr']]; c=camera((0,-6,2),(0,9,2),30,7); sn=snowfall(1500,((-7,-9,0),(7,9,7)),.011)
    def u(t): sn(t); path(c,t,a,b,(-3.2,-5.2,.5),(1.4,-4.0,1.7),(-1,4,1.0),(.4,4,.75),True)
    return u
def B2(a,b):
    W=lake('cold',1,2,white=.15,crack=.45); W['hb'][0].location=(3,24,0); [inst(W['tr'][i%2],(-20+i*6,30,0),i,1) for i in range(8)]; [hidden(o) for o in W['tr']]; b_,rig,H=man(W,(0,.35,0),-12,length=.5); H['l'].location=(.36,-.05,.86); H['r'].location=(-.36,-.05,.86); IC=mat('plate',(.45,.66,.78),.16,bump=.35,nscale=5,trans=.25); R=random.Random(2)
    # crack network grows outwards from his boots
    cr=[]; wm=mat('crk',(.8,.92,1),.5,emit=(.5,.75,.9),estr=.35)
    def grow(p,d,l,w,t0,dep):
        n=int(l/.07); pts=[p]
        for i in range(n): d+=R.gauss(0,.33); p=p+V((math.cos(d),math.sin(d),0))*.07; pts.append(p); 
        cr.append((pts,w,t0)); 
        if dep<3:
            for i in range(2,n,3):
                if R.random()<.62: grow(pts[i],d+R.choice((-1,1))*R.uniform(.5,1.2),l*R.uniform(.3,.6),w*.6,t0+i*.018,dep+1)
    for i in range(9): grow(V((.0,.1,.004)),-math.pi/2+(i-4)*.62+R.gauss(0,.1),R.uniform(1.3,2.6),.012,0,0)
    segs=[]
    for pts,w,t0 in cr:
        for i in range(len(pts)-1): p,q=pts[i],pts[i+1]; d=(q-p).normalized(); s=V((-d.y,d.x,0))*w*(1-i/len(pts)*.75)*R.uniform(.6,1.3); segs.append((t0+i*.018,[p-s,p+s,q+s*.9,q-s*.9]))
    O=mesh('cracks',[x for _,q in segs for x in q],[(4*i,4*i+1,4*i+2,4*i+3) for i in range(len(segs))],wm,False); C0=np.array([[tuple(x) for x in q] for _,q in segs]); T0=np.array([x for x,_ in segs]); t1=a+.75; bu=burst(26,iceglass(),(.0,-.35,.02),9,.7,1.7,.05,t1+.25); c=camera((0,-3,1),(0,0,.6),30,3.5); sn=snowfall(900,((-2,-3,0),(2,3,3)),.007)
    def u(t):
        q=C0.copy(); q[T0>(t-t1)]=(0,0,-1); O.data.vertices.foreach_set('co',q.reshape(-1).astype(np.float32)); O.data.update(); bu(t); sn(t); w=max(0,t-t1); lean(rig,4+3*math.sin(t*3)*min(1,w*3),3*math.sin(t*6)*min(1,w*3),18); path(c,t,a,b,(-1.0,-2.7,.28),(.75,-2.0,1.15),(0,0,.5),(0,-.25,.22),True,(5,-4),.03*math.exp(-4*w) if w else 0); c.data.dof.focus_distance=(c.location-V((0,.2,.2))).length
    return u
def S1(a,b,var=0):
    if var==0: W=forest('day',31,False,30,60,path_=True,trees=2,slope=.0); [ (setattr(h,'location',(x,y,W['g'](x,y)-.1)),setattr(h,'rotation_euler',(0,0,r))) for h,x,y,r in [(hut('h%d'%i,5+i%2,4.6,2.6+.4*(i%2),W['SN'],True,((.8,.55,.36),(.95,.75,.5),(.6,.45,.35))[i%3],i),x,y,r) for i,(x,y,r) in enumerate([(-5.6,4,1.5),(5.8,8,-1.45),(-6.4,14,1.35),(6.2,18,-1.6)])]]
    else: W=lake('warm',2,3,white=.5); W['g']=lambda x,y:0; W['sx']=lambda y:0; W['hb'][0].location=(-12,22,0); W['hb'][1].location=(11,25,0); [inst(W['tr'][i%3],(-30+i*4,33,0),i,1) for i in range(16)]; [hidden(o) for o in W['tr']]
    b_,rig,H=man(W,(0,3,0),0 if var==0 else -20,cloth=(.5,.2,.16) if var==0 else (.62,.5,.42),seed=2 if var==0 else 1); c=camera((0,-3,1.4),(0,3,1.2),34,3.2); sn=snowfall(1800,((-4,-4,-1),(4,9,5)),.009); um=None
    vg=b_.vertex_groups.new(name='under'); nk=rig.data.bones['neck_01'].head_local.z  # pull the hidden shoulders in, so no skin shows beside the scarf
    [vg.add([v.index],min(1,max(0,(abs(v.co.x)-.05)/.03)),'REPLACE') for v in b_.data.vertices if .6<v.co.z<nk+.03 and .05<abs(v.co.x)<.26]
    dm=b_.modifiers.new('in','DISPLACE'); dm.strength=-.035; dm.mid_level=0; dm.vertex_group='under'; b_.modifiers.move(len(b_.modifiers)-1,0)
    if var==0:
        cl=mat('umb',(.012,.02,.05),.7); mt=mat('umt',(.3,.3,.3),.3,metal=1); s=[[(.62*math.sin(q)*(1-.05*abs(math.sin(4*p)))*math.cos(p),.62*math.sin(q)*(1-.05*abs(math.sin(4*p)))*math.sin(p),.5*math.cos(q)-.0) for p in np.linspace(0,6.283,65)[:-1]] for q in np.linspace(.02,1.3,12)]; o=loft('u',s,cl,close=True,capends=False); v=[(p[0]*.86,p[1]*.86,p[2]+.012+.05*(1-i/8)) for i,r in enumerate(s[:9]) for p in r]; sn_=mesh('us',v,[(i*64+j,i*64+(j+1)%64,(i+1)*64+(j+1)%64,(i+1)*64+j) for i in range(8) for j in range(64)],W['SN']); um=join([o,sn_,rod((0,0,.5),(0,0,-.55),.008,mt)],'umb'); um.parent=rig
    def u(t):
        sn(t); q=(t-a)*5.4
        if var==0:
            y=3-(t-a)*1.0; x=W['sx'](y)*.8; rig.location=(x,y,W['g'](x,y)+.02*abs(math.sin(q))); rot(rig,'thigh_l',x=-9*math.sin(q)); rot(rig,'thigh_r',x=9*math.sin(q)); rot(rig,'calf_l',x=20*max(0,math.cos(q))); rot(rig,'calf_r',x=20*max(0,-math.cos(q))); lean(rig,6,0,6); H['r'].location=(-.12,-.36,1.2); H['l'].location=(.36,-.12+.1*math.sin(q),.92); um.location=(-.1,-.40,1.72); um.rotation_euler=(.14,.06,0); path(c,t,a,b,(.95,-1.7,.75),(.5,-1.4,1.35),(x,y,1.25),(x,y,1.4),False); c.data.dof.focus_distance=(c.location-V((x,y,1.4))).length
        else: lean(rig,2+1.2*math.sin(t*1.6),0,4); H['l'].location=(.1,-.33,1.03); H['r'].location=(-.1,-.35,1.0); k=E(t,a,b); an=math.radians(L(-62,18,k)); r=L(2.9,1.75,k); z=L(.9,1.55,k); aim(c,(r*math.sin(an),3-r*math.cos(an),z),(0,3,L(.95,1.42,k))); c.data.dof.focus_distance=r-.12; rig.rotation_euler[2]=math.radians(L(-12,8,k))
    return u
def wick(): 
    m=mat('wick',(.36,.2,.08),.7,bump=.2,nscale=40); m2=mat('wick2',(.5,.06,.04),.7,bump=.2,nscale=40); ob=[]; pr=lambda z:.085+.05*math.sin(max(0,min(1,z/.17))*math.pi*.9)
    for j in range(26):
        z=.004+j*.0068; s=[]
        for q in np.linspace(0,6.283,145): r=pr(z)+.0042*math.sin(q*18+(j%2)*math.pi); s.append((r*math.cos(q),r*math.sin(q),z))
        cv=bpy.data.curves.new('w','CURVE'); cv.dimensions='3D'; cv.bevel_depth=.0037; cv.bevel_resolution=2; sp=cv.splines.new('POLY'); sp.points.add(len(s)-1); [setattr(sp.points[i],'co',(*p,1)) for i,p in enumerate(s)]; cv.materials.append(m2 if j in (7,8,17,18) else m); link(bpy.data.objects.new('w',cv))
    for q in np.linspace(0,6.283,37)[:-1]: 
        cv=bpy.data.curves.new('v','CURVE'); cv.dimensions='3D'; cv.bevel_depth=.0032; sp=cv.splines.new('POLY'); sp.points.add(11); [setattr(sp.points[i],'co',(pr(z)*math.cos(q),pr(z)*math.sin(q),z,1)) for i,z in enumerate(np.linspace(0,.19,12))]; cv.materials.append(m); link(bpy.data.objects.new('v',cv))
    for tw in (0,1.57,3.14):
        for sd in ((-1,1) if tw==0 else ()):
            cv=bpy.data.curves.new('h','CURVE'); cv.dimensions='3D'; cv.bevel_depth=.0065; cv.bevel_resolution=3; sp=cv.splines.new('POLY'); sp.points.add(72); [setattr(sp.points[i],'co',(.118*math.cos(q)+.0022*math.sin(i*.9),.03*sd+.01*sd*math.cos(q*2)+.0022*math.cos(i*.9),.17+.17*math.sin(q),1)) for i,q in enumerate(np.linspace(0,math.pi,73))]; cv.materials.append(m); link(bpy.data.objects.new('h',cv))
def embers(rad,z,n,seed=1,s=.017):
    R=random.Random(seed); m=bpy.data.materials.new('ember'); m.use_nodes=True; N=m.node_tree.nodes; K_=m.node_tree.links; b=N['Principled BSDF']; b.inputs['Base Color'].default_value=(.02,.017,.015,1); b.inputs['Roughness'].default_value=.95; g=N.new('ShaderNodeNewGeometry'); mp=N.new('ShaderNodeMapping'); K_.new(g.outputs['Position'],mp.inputs[0]); z_=N.new('ShaderNodeTexNoise'); z_.inputs['Scale'].default_value=34; z_.inputs['Detail'].default_value=5; K_.new(mp.outputs[0],z_.inputs['Vector']); r=N.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=.46; e[0].color=(0,0,0,1); e[1].position=.72; e[1].color=(1,.42,.08,1); q=e.new(.56); q.color=(.85,.07,.005,1); K_.new(z_.outputs[0],r.inputs[0]); K_.new(r.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=2.4
    for i in range(n): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=s*R.uniform(.7,1.4)); o=bpy.context.object; [setattr(v,'co',v.co*(1+.35*noise.noise(v.co*70+V((i,0,0))))) for v in o.data.vertices]; k=rad*R.random()**.5; q=R.random()*6.28; o.location=(k*math.cos(q),k*math.sin(q),z+.012*(1-k/rad)+R.uniform(-.004,.008)); o.scale=(1,R.uniform(.6,1),R.uniform(.5,.9)); o.rotation_euler=(R.random(),R.random(),R.random()*6); o.data.materials.append(m)
    def u(t): mp.inputs['Location'].default_value=(t*.012,0,t*.02); b.inputs['Emission Strength'].default_value=2.4+.7*math.sin(t*5)*math.sin(t*3.1)
    return u
def K1(a,b):
    wick(); cy=mat('clay',(.23,.085,.04),.8,bump=.3,nscale=30); loft('pot',[[((r)*math.cos(q),(r)*math.sin(q),z) for q in np.linspace(0,6.283,65)[:-1]] for r,z in ((.03,.02),(.09,.05),(.12,.1),(.118,.16),(.108,.192),(.114,.205),(.108,.212),(.098,.205),(.096,.18),(.04,.15),(.005,.15))],cy,close=True); em=embers(.088,.178,95); SN=snowmat(); rg=mat('rug',(.2,.03,.03),.95,tex='poly_wool_herringbone',scale=6,mix=(1.0,.22,.16)); ground('t',2.4,90,lambda x,y:-.004+.004*fbm(x,y,7),rg); l=bpy.data.lights.new('p','POINT'); l.energy=2.2; l.color=(1,.35,.08); l.shadow_soft_size=.06; lo=link(bpy.data.objects.new('p',l)); lo.location=(0,0,.27); world('snowy_hillside_02',.38,tint=(.6,.8,1.15)); area((-.9,.5,.9),(0,0,.15),9,.5,(.6,.8,1)); area((.8,-.7,.7),(0,0,.12),3.5,.4,(1,.75,.5)); SP=[]; R=random.Random(3); sm_=mat('spark',(1,.4,.1),.5,emit=(1,.35,.06),estr=30)
    for i in range(34): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=R.uniform(.0006,.0015)); o=bpy.context.object; o.data.materials.append(sm_); SP.append((o,R.uniform(-.07,.07),R.uniform(-.07,.07),R.random(),R.uniform(.25,.5)))
    b_,rig,H=man({},(0,.95,-.75),0); H['l'].location=(.3,-.42,.93); H['r'].location=(-.3,-.42,.93); lean(rig,6,0,14); c=camera((.4,-.6,.5),(0,0,.15),46,2.0)
    def u(t):
        em(t); path(c,t,a,b,(.34,-.44,.62),(-.12,-.72,.40),(0,.0,.17),(0,.05,.23),True); c.data.dof.focus_distance=(c.location-V((0,-.03,.2))).length
        for o,x,y,p,v in SP: q=(p+t*v*1.5)%1; o.location=(x+.03*math.sin(q*9+p*20),y+.03*math.cos(q*7+p*9),.19+q*.5); o.scale=(1-q,)*3
    return u
def K2(a,b):
    cu=mat('cu',(.62,.24,.1),.28,metal=1,bump=.25,nscale=26); ti=mat('tin',(.55,.52,.48),.32,metal=1); wd=mat('tb',tex='brown_planks_03',scale=1.6,mix=(.7,.5,.4)); ground('t',3,8,lambda x,y:0,wd); prof=((.05,.0),(.075,.004),(.07,.016),(.1,.035),(.128,.07),(.137,.1),(.142,.104),(.137,.107),(.13,.1),(.12,.072),(.09,.04),(.01,.035)); loft('bowl',[[(r*(1+.004*math.sin(q*40)*(i<5))*math.cos(q),r*(1+.004*math.sin(q*40)*(i<5))*math.sin(q),z) for q in np.linspace(0,6.283,121)[:-1]] for i,(r,z) in enumerate(prof)],cu,close=True)
    hm=mat('hari',(.42,.2,.075),.38,bump=.7,nscale=60,noise=.45); v=[];n=90
    for i in range(n): 
        for j in range(n): x,y=(i/(n-1)*2-1)*.129,(j/(n-1)*2-1)*.129; r=math.hypot(x,y); k=.127/max(r,.127); v.append((x*k,y*k,.088+.012*(1-(min(r,.127)/.127)**2)+.0045*noise.fractal(V((x*32,y*32,1)),1,2,5)+.003*math.sin(math.atan2(y,x)*1+r*95)))
    mesh('h',v,[(i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1) for i in range(n-1) for j in range(n-1)],hm); gh=mat('ghee',(.75,.3,.03),.06,trans=.35); on=mat('onion',(.2,.055,.015),.4); R=random.Random(4); gz=lambda r:.088+.012*(1-(r/.127)**2)
    for i in range(9): r=R.uniform(.02,.1); q=R.random()*6.28; bpy.ops.mesh.primitive_uv_sphere_add(radius=R.uniform(.008,.02),location=(r*math.cos(q),r*math.sin(q),gz(r)+.002)); o=bpy.context.object; o.scale=(1,1,.16); o.data.materials.append(gh); o.data.shade_smooth()
    for i in range(60): r=.055*R.random()**.6; q=R.random()*6.28; p=V((r*math.cos(q),r*math.sin(q),gz(r)+.004+.008*R.random())); d=V((R.gauss(0,1),R.gauss(0,1),R.gauss(0,.25))).normalized()*.011; rod(p-d,p+d,.0011,on,n=5)
    br=mat('bread',(.55,.3,.11),.8,bump=.6,nscale=22,noise=.6)
    for i in range(3): bpy.ops.mesh.primitive_uv_sphere_add(radius=.095,location=(.24+.012*i,.12,.02+.026*i),segments=48,ring_count=24); o=bpy.context.object; o.scale=(1,1,.17); o.data.shade_smooth(); o.data.materials.append(br); [setattr(w,'co',w.co*(1-.16*math.exp(-((w.co.xy.length-.045)/.012)**2)*(w.co.z>0))) for w in o.data.vertices]
    pt=gltf('brass_pot_01',h=.3); pt.location=(-.27,.3,0); world('snowy_hillside_02',.3,tint=(.7,.85,1.1)); area((.6,.5,.7),(0,0,.1),11,.35,(1,.7,.42)); area((-.7,-.3,.8),(0,0,.1),5,.5,(.75,.88,1)); sm=smoke('st',(0,0,.1),.5,.09,16); c=camera((.4,-.6,.5),(0,0,.15),46,2.4)
    def u(t): sm(t*1.3); path(c,t,a,b,(-.3,-.42,.5),(.12,-.44,.33),(.0,.02,.09),(.01,.03,.1),True); c.data.dof.focus_distance=(c.location-V((0,-.03,.1))).length
    return u
def J1(a,b):
    light('summer'); gm=mat('grass',(.07,.17,.03),.9,noise=.7,nscale=1.2,bump=.6); g=lambda x,y:max(-1,(abs(x-6*math.sin(y*.03))-7)*.35)*1. if abs(x-6*math.sin(y*.03))<11 else 1.4+1.1*fbm(x,y,.08); ground('g',240,300,g,gm,0,90); wt=mat('wt',(.012,.06,.055),.07,bump=.45,nscale=.9); w=mesh('w',[(-400,-60,0),(400,-60,0),(400,500,0),(-400,500,0)],[(0,1,2,3)],wt); nt=wt.node_tree; n=[q for q in nt.nodes if q.type=='TEX_NOISE'][0]; mp=nt.nodes.new('ShaderNodeMapping'); tc=[q for q in nt.nodes if q.type=='TEX_COORD'][0]; nt.links.new(tc.outputs['Object'],mp.inputs[0]); nt.links.new(mp.outputs[0],n.inputs['Vector']); mountains(dist=230,h=95,snowline=.42,M=mat('m2',(.1,.2,.09),.9,tex='rock_face_03',scale=.012,mix=(.55,.85,.5),snow=.12,bump=.3,nscale=.1)); R=random.Random(6); T=[]
    lf=[mat('lf%d'%i,q,.7,noise=.5,nscale=2) for i,q in enumerate([(.06,.2,.02),(.12,.26,.03),(.04,.14,.03)])]
    for i in range(3):
        H=9+i*3; v=[];f=[]
        for _ in range(9000): z=H*(.12+.88*R.random()); q=(z/H-.12)/.88; r=H*(.085 if i<2 else .26)*math.sin(math.pi*min(1,q*.93+.06))**.6*R.random()**.35; an=R.random()*6.28; p=V((r*math.cos(an),r*math.sin(an),z)); d=V((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1))).normalized()*.17; e=V((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1))).normalized()*.12; o=len(v); v+=[p-d,p+e,p+d,p-e]; f.append((o,o+1,o+2,o+3))
        T.append(join([mesh('l',v,f,lf[i],False),rod((0,0,-.3),(0,0,H*.8),.16,mat('tk',tex='medieval_wood',scale=.8,mix=(.5,.42,.36)),.03)],'tr%d'%i))
    for i in range(130): y=R.uniform(-5,150); s=R.choice((-1,1)); x=6*math.sin(y*.03)+s*(R.uniform(10.5,13) if i%2 else R.uniform(13,50)); inst(R.choice(T[:2] if i%2 else T),(x,y,g(x,y)-.1),R.random()*6,R.uniform(.8,1.3))
    [hidden(o) for o in T]; s=shikara(snow=0); s.location=(1,8,-.1); c=camera((0,-6,2),(0,9,2),28)
    def u(t): mp.inputs['Location'].default_value=(t*.2,-t*1.4,0); s.location=(1.2,6+(t-a)*1.2,-.02); s.rotation_euler=(.02*math.sin(t*2),0,1.75); path(c,t,a,b,(-3.4,-7,1.0),(-.5,-3.5,3.4),(1,14,1.5),(2,24,3.5),True)
    return u
def G1(a,b):
    SN=snowmat(); light('day'); R=random.Random(8); T=[baretree('o%d'%i,4.2+.5*i,20+i,poplar=False,snow=.62) for i in range(3)]; ap=gltf('food_apple_01',h=.085); snowify(ap.data.materials[0],.42,signed=True); ground('g',80,120,lambda x,y:.12*fbm(x,y,.3),SN,0,25); mountains(dist=120,h=55)
    for i in range(9):
        for s in (-1,1): inst(T[(i+(s>0))%3],(s*2.3,2.5+i*4.2,0),R.random()*6,R.uniform(.9,1.15))
    bt=T[0]; bt.location=(.0,.0,0); [hidden(o) for o in T[1:]]; tip=[V(p.co[:3]) for s in bt.data.splines for p in s.points if .003<p.radius<.02 and 1.1<p.co[2]<3.2]; 
    for i in range(46): p=R.choice(tip); q=inst(ap,p-V((0,0,.095)),R.random()*6,R.uniform(.85,1.15)); 
    f=min(tip,key=lambda p:(p-V((0,-1.1,1.75))).length); hidden(ap)
    for d in ((0,0,0),(.09,.03,-.03),(-.07,.05,.02)): inst(bpy.data.objects[ap.name],f+V(d)-V((0,0,.09)),R.random()*6,1.05)
    c=camera((0,-3,1.6),(0,0,1.8),42,2.2); sn=snowfall(1400,((-3,-4,0),(3,5,4)),.008)
    def u(t): sn(t); path(c,t,a,b,f+V((.55,-.75,-.18)),f+V((-.35,-1.75,.05)),f+V((0,0,-.05)),f+V((0,.5,-.1)),True); c.data.dof.focus_distance=(c.location-(f+V((0,-.03,-.08)))).length
    return u
def N1(a,b):
    W=forest('warm',40,False,45,60); SN=W['SN']; g=W['g'](0,0); 
    for r,z in ((.34,.26),(.235,.72),(.165,1.05)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5,radius=r,location=(0,0,g+z)); o=bpy.context.object; o.data.materials.append(SN); o.data.shade_smooth(); [setattr(v,'co',v.co*(1+.045*noise.noise(v.co*7+V((z,0,0))))) for v in o.data.vertices]
    ck=mat('coal',(.012,.012,.014),.7,bump=.5,nscale=60); cr=mat('carrot',(.75,.2,.03),.6,bump=.4,nscale=30); wd=mat('stick',tex='medieval_wood',scale=2,mix=(.4,.3,.24)); wl=mat('scarf',(.5,.03,.03),.95,tex='wool_boucle',scale=6,mix=(.9,.08,.07)); kn=mat('kn',(.03,.12,.26),.95,bump=.6,nscale=130)
    for x,y,z,r in ((-.06,-.148,1.1,.021),(.06,-.148,1.1,.021),(0,-.235,.78,.02),(0,-.24,.69,.02)): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=r,location=(x,y,g+z)); bpy.context.object.data.materials.append(ck)
    for i in range(7): q=(i-3)*.3; bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.009,location=(.075*math.sin(q),-.157+.01*abs(q),g+1.01-.035*math.cos(q)+.035-.03)); bpy.context.object.data.materials.append(ck)
    rod((0,-.15,g+1.055),(.0,-.33,g+1.035),.022,cr,.003); 
    for s in (-1,1): rod((s*.2,0,g+.76),(s*.55,-.06,g+1.0),.013,wd,.008); rod((s*.46,-.045,g+.94),(s*.56,-.05,g+.9),.007,wd,.004); rod((s*.46,-.045,g+.94),(s*.5,-.07,g+1.06),.006,wd,.004)
    loft('scarf',[[(( .155+.035*math.cos(p))*math.cos(q),(.155+.035*math.cos(p))*math.sin(q),g+.915+.036*math.sin(p)+.01*math.sin(q*3)) for p in np.linspace(0,6.283,13)[:-1]] for q in np.linspace(0,6.283,60)],wl,close=True,capends=False); o=box((.07,-.225,g+.8),(.085,.03,.25),wl,rot=(-.18,0,.15),bev=.012)
    s=[[(k*.168*math.cos(q)*(1+.012*(j%2)),k*.168*math.sin(q)*(1+.012*(j%2))+.01,g+1.13+z+.0) for j in range(80) for q in [6.283*j/80]] for z,k in ((0,1.0),(-.012,1.06),(.0,1.1),(.035,1.1),(.045,1.03),(.08,.93),(.115,.72),(.14,.42),(.15,.05))]; loft('cap',s,kn,close=True,capends=False); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=.05,location=(0,.01,g+1.31)); bpy.context.object.data.materials.append(kn)
    c=camera((0,-3,1),(0,0,.7),40,2.4); sn=snowfall(1600,((-3,-4,-.5),(3,6,4)),.008)
    def u(t): sn(t); path(c,t,a,b,(-.85,-2.3,g+.45),(.45,-1.95,g+.95),(0,0,g+.86),(0,0,g+.92),True); c.data.dof.focus_distance=(c.location-V((0,-.1,g+.9))).length
    return u
SHOTS=[('s01',0,.8,A1,{}),('s02',.8,1.5,A2,{}),('s03',1.5,3.3,T1,{}),('s04',3.3,5.2,B1,{}),('s05',5.2,7.3,A3,{}),('s06',7.3,9.8,C1,{}),('s07',9.8,13.9,F1,{}),('s08',13.9,18.1,A1,dict(var=1)),('s09',18.1,20.8,D1,{}),('s10',20.8,23,F2,{}),('s11',23,25.2,A5,{}),('s12',25.2,27.6,B2,{}),('s13',27.6,29.2,F3,{}),('s14',43,44.5,S1,{}),('s15',44.5,46.3,S1,dict(var=1)),('s16',46.3,47.7,K1,{}),('s17',47.7,49.2,K2,{}),('s18',49.2,52,D1,dict(var=1)),('s19',52,53.7,F1,dict(var=1)),('s20',53.7,55.4,J1,{}),('s21',55.4,57.9,G1,{}),('s22',57.9,62.7,F5,{}),('s23',62.7,65.2,N1,{}),('s24',65.2,67.6,B1,dict(var=1)),('s25',67.6,71,C1,dict(var=1))]
if __name__=='__main__':
    # scenes.py still 360 s01,s05 [frac,...]  |  scenes.py film s01
    mode=sys.argv[1]; out=K+('st/' if mode=='still' else 'fr/'); os.makedirs(out,exist_ok=True)
    for sid in sys.argv[3].split(','):
        s=[q for q in SHOTS if q[0]==sid][0]; reset(); random.seed(1); np.random.seed(1); T=time.time(); w=int(sys.argv[2]); u=s[3](s[1],s[2],**s[4]); setup(w,w*16//9,4,exposure=.55 if s[0] in ('s01','s02','s04','s12','s13','s22') else .4); tb=time.time()-T
        if mode=='still':
            for q in (float(x) for x in sys.argv[4].split(',')): t=s[1]+(s[2]-s[1])*q; u(t); T=time.time(); shoot(f'{out}{sid}_{int(q*100):02d}.jpg'); print('OK',sid,q,'build',round(tb,1),'render',round(time.time()-T,1),flush=True)
        else:
            fps=30 if s[1]<3.2 else 15 if sid in ('s04','s12','s14','s24') else 10; a=math.ceil(s[1]*fps-1e-6); b=math.ceil(s[2]*fps-1e-6)
            for i in range(a,b+(fps<30)):
                p=f'{out}{sid}_{i:05d}.jpg'
                if os.path.exists(p): continue
                u(i/fps); shoot(p); print('F',p[-13:],round(time.time()-T),flush=True)
