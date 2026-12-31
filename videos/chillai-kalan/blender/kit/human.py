from kit.base import *
_on=False
def _mp():
    global _on
    addon_utils.enable('bl_ext.user_default.mpfb',default_set=True)
    from bl_ext.user_default.mpfb.services import HumanService,TargetService
    return HumanService,TargetService
def human(name,age=.8,gender=1.,weight=.55,muscle=.5,skin='old_caucasian_male',hair=None,beard=(.75,.74,.72),brow=1,clothes=(),height=.5,race=(.75,.25,0),blen=.05):
    H,T=_mp(); d=T.get_default_macro_info_dict(); d.update(age=age,gender=gender,weight=weight,muscle=muscle,height=height,proportions=.5); d['race'].update(caucasian=race[0],asian=race[1],african=race[2])
    b=H.create_human(macro_detail_dict=d,scale=.1); b.name=name; rig=H.add_builtin_rig(b,'game_engine')
    H.set_character_skin(f'{MH}skins/{skin}/{skin}.mhmat',b,skin_type='ENHANCED_SSS'); 
    H.add_mhclo_asset(MH+'eyes/high-poly/high-poly.mhclo',b,asset_type='Eyes',material_type='MAKESKIN'); H.add_mhclo_asset(MH+f'eyebrows/eyebrow00{brow}/eyebrow00{brow}.mhclo',b,asset_type='Eyebrows')
    if hair: H.add_mhclo_asset(MH+f'hair/{hair}/{hair}.mhclo',b,asset_type='Hair')
    for c in clothes: H.add_mhclo_asset(MH+f'clothes/{c}/{c}.mhclo',b,asset_type='Clothes')
    return b,rig
def bones(rig): return {b.name:(np.array(rig.matrix_world@b.head_local),np.array(rig.matrix_world@b.tail_local)) for b in rig.data.bones}
def pheran(b,rig,M,length=.42,name='pheran',flare=.36,h=.014):
    """loose Kashmiri wool cloak around the resting body, then skinned to the same skeleton"""
    B=bones(rig); p=lambda k,i=0:B[k][i]; el=[p('lowerarm_l'),p('lowerarm_r')]; wr=[p('hand_l'),p('hand_r')]; sh=[p('upperarm_l')*np.array([.9,1,1])-np.array([0,0,.03]),p('upperarm_r')*np.array([.9,1,1])-np.array([0,0,.03])]
    neck=p('neck_01'); zt=neck[2]+.02
    def f(x,y,z):
        g=(x,y,z); a=np.arctan2(y-.0,x); t=np.clip((1.3-z)/(1.3-length),0,1); rx=.205+(flare-.205)*t**.8; ry=.175+(flare*.85-.175)*t**.8
        fold=(.018*np.sin(a*9+2*np.sin(z*3))+.012*np.sin(a*17+z*5))*t**.7; r=np.sqrt((x/rx)**2+((y-.01)/ry)**2); d=(r-1)*np.minimum(rx,ry)+fold
        d=np.maximum(d,z-1.36); d=smin(d,cap(g,(0,.0,1.30),(0,-.005,zt-.04),.17,.075),.1)
        for s in range(2):
            d=smin(d,cap(g,sh[s]*np.array([.75,1,1]),sh[s],.078,.078),.07); wrk=.007*np.sin(z*70+x*40)+.005*np.sin(z*37-y*60)
            d=smin(d,cap(g,sh[s],el[s],.08,.083)+wrk,.05); d=smin(d,cap(g,el[s],wr[s]+(wr[s]-el[s])*.02,.088,.085)+wrk,.03)
        in_=d+.02; hole=np.minimum(cap(g,(0,-.03,1.38),(0,-.05,1.7),.055,.085),1e9)
        d=np.maximum(d,-in_*1.0) if False else d
        d=np.maximum(d,-hole); d=np.maximum(d,length-z)
        for s in range(2):
            v=(wr[s]-el[s]); v=v/np.linalg.norm(v); d=np.maximum(d,-cap(g,wr[s]-v*.05,wr[s]+v*.3,.05,.062))
        return d+.004*np.sin(x*31+z*13)*np.sin(y*27+z*21)
    o=sdfmesh(name,f,(-.72,-.5,length-.03),(.72,.5,zt+.06),h,M); s=o.modifiers.new('s','SMOOTH'); s.factor=.5; s.iterations=3; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='s')
    # skin by nearest body point, legs follow the pelvis
    names=[k for k in B if k.startswith(('spine','clav','upperarm','lowerarm','neck'))]+['pelvis']; vs=np.array([v.co[:] for v in o.data.vertices]); W=[]
    for k in names:
        a,c=B[k]; d=cap(vs.T,a,c,0,0); W.append(d)
    W=np.array(W); sidex=vs[:,0]
    for i,k in enumerate(names):
        if k.endswith('_l') and 'clav' not in k: W[i][sidex<.12]+=1
        if k.endswith('_r') and 'clav' not in k: W[i][sidex>-.12]+=1
        if 'lowerarm' in k or 'upperarm' in k: W[i]-=.05
        if 'arm' in k: W[i][(np.minimum.reduce([cap(vs.T,*B[q],.13,.115) for q in ('upperarm_l','lowerarm_l','upperarm_r','lowerarm_r')])>0)|((vs[:,2]<1.02)&(np.abs(sidex)<.36))]+=9
    W=1/np.clip(W,.015,9)**5; W[:, vs[:,2]<.95]*=np.array([[1.] if ('arm' in k or k=='pelvis') else [.05] for k in names]); W/=W.sum(0)
    for i,k in enumerate(names):
        g=o.vertex_groups.new(name=k); 
        for j in np.nonzero(W[i]>.01)[0]: g.add([int(j)],float(W[i][j]),'REPLACE')
    o.parent=rig; m=o.modifiers.new('a','ARMATURE'); m.object=rig; c=o.modifiers.new('c','CORRECTIVE_SMOOTH'); c.iterations=6; c.factor=.6; c.use_only_smooth=True
    return o
def tobone(o,rig,bone):
    mw=o.matrix_world.copy(); o.parent=rig; o.parent_type='BONE'; o.parent_bone=bone; pb=rig.data.bones[bone]; o.matrix_parent_inverse=(rig.matrix_world@Matrix.Translation(pb.vector)@pb.matrix_local.to_4x4() if False else rig.matrix_world@pb.matrix_local@Matrix.Translation((0,pb.length,0))).inverted(); o.matrix_world=mw
def evalco(b):
    dg=bpy.context.evaluated_depsgraph_get(); e=b.evaluated_get(dg); m=e.to_mesh(); v=np.array([x.co[:] for x in m.vertices]); n=np.array([x.normal[:] for x in m.vertices]); f=[tuple(p.vertices) for p in m.polygons]; e.to_mesh_clear(); return v,n,f
def cap_hat(b,rig,M,brim=True):
    """knitted cap: starts just above the eyebrows, dips behind to cover the back of the head"""
    v,_,_=evalco(b); B=bones(rig); hz=B['head'][0][2]; eb=[o for o in bpy.data.objects if o.name.startswith(b.name) and 'eyebrow' in o.name][0]; ev,_,_=evalco(eb); zb=ev[:,2].max()+.016
    sk=v[(v[:,2]>zb)&(np.abs(v[:,0])<.12)&(v[:,2]<hz+.4)]; top=sk[:,2].max(); band=sk[sk[:,2]<zb+.03]; ex=np.abs(band[:,0]).max(); y0,y1=band[:,1].min(),sk[:,1].max(); cy=(y0+y1)/2; ry=(y1-y0)/2; H=top-zb+.018; n=96; secs=[]
    prof=[(-.0,.99),(-.004,1.05),(.012,1.085),(.04,1.085),(.046,1.05)]+[(.046+(H-.046)*math.sin(a),1.055*math.cos(a)**.62) for a in np.linspace(.12,1.55,12)]
    for dz,k in prof:
        t=max(0,1-dz/H); secs.append([(ex*k*math.cos(q)*(1+.01*(j%2)),cy+ry*k*math.sin(q)*(1+.01*(j%2)),zb+dz-.055*t*(.5+.5*math.sin(q))**1.0) for j in range(n) for q in [2*math.pi*j/n]])
    o=loft('hat',secs,M,close=True,capends=False); s=o.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=1; tobone(o,rig,'head'); return o
def muffler(b,rig,M):
    c=bones(rig)['neck_01']; o=loft('muff',[[((.088+.03*math.cos(p)+.006*math.sin(q*5))*math.cos(q),c[0][1]+.012+(.092+.03*math.cos(p))*math.sin(q),c[0][2]+.012+.034*math.sin(p)+.022*math.sin(q)+.006*math.sin(q*3+p)) for p in np.linspace(0,6.283,17)[:-1]] for q in np.linspace(0,6.283,61)],M,close=True,capends=False); tobone(o,rig,'neck_01'); return o
def trousers(b,rig,M,h=.012):
    """loose wool shalwar with ankle folds, skinned to the legs"""
    B=bones(rig); T=[(B[f'thigh_{s}'][0],B[f'calf_{s}'][0],B[f'foot_{s}'][0]) for s in 'lr']
    def f(x,y,z):
        g=(x,y,z); d=cap(g,(0,.01,.95),(0,.01,.86),.165,.16); fo=.006*np.sin(z*60+x*25)*np.clip((.45-z)*4,0,1)+.004*np.sin(z*33+y*40)
        for a,k,c in T: d=smin(d,smin(cap(g,a,k,.1,.09),cap(g,k,c+np.array([0,.005,.015]),.092,.072),.03),.05)
        return np.maximum(d+fo,z-1.0)
    o=sdfmesh('trousers',f,(-.36,-.26,.03),(.36,.28,1.02),h,M); s=o.modifiers.new('s','SMOOTH'); s.iterations=3; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='s'); vs=np.array([v.co[:] for v in o.data.vertices]); K=['pelvis']+[f'{q}_{s}' for q in ('thigh','calf') for s in 'lr']; W=np.array([cap(vs.T,*B[k],0,0) for k in K])
    for i,k in enumerate(K):
        if k[-2:]=='_l': W[i][vs[:,0]<-.005]+=9
        if k[-2:]=='_r': W[i][vs[:,0]>.005]+=9
    W=1/np.clip(W,.02,99)**5; W/=W.sum(0)
    for i,k in enumerate(K):
        q=o.vertex_groups.new(name=k)
        for j in np.nonzero(W[i]>.01)[0]: q.add([int(j)],float(W[i][j]),'REPLACE')
    o.parent=rig; m=o.modifiers.new('a','ARMATURE'); m.object=rig; return o
def boots(b,rig,M,sole):
    B=bones(rig); out=[]
    for s in 'lr':
        a=B[f'foot_{s}'][0]; t=B[f'ball_{s}'][1]; k=np.array([a[0],a[1]+.01,.17])
        def f(x,y,z,g=None):
            g=(x,y,z); d=smin(cap(g,k+np.array([0,0,.03]),(a[0],a[1]+.02,.06),.066,.062),cap(g,(a[0],a[1]+.02,.048),(t[0],t[1]+.0,.036),.056,.05),.05); return np.maximum(np.maximum(d,-z-.0),z-.21)
        o=sdfmesh('boot',f,(a[0]-.12,t[1]-.12,-.01),(a[0]+.12,a[1]+.14,.23),.008,M); q=o.vertex_groups.new(name=f'foot_{s}'); q.add(list(range(len(o.data.vertices))),1,'REPLACE'); o.parent=rig; m=o.modifiers.new('a','ARMATURE'); m.object=rig; out.append(o)
    return out
def kashmiri(name='man',old=True,cloth=(.62,.5,.42),hatc=(.03,.045,.06),bcol=(.6,.58,.55),length=.42,skin=None,blen=.028,seed=1,scarf=(.3,.32,.34)):
    b,rig=human(name,age=.8 if old else .5,skin=skin or ('old_caucasian_male' if old else 'middleage_caucasian_male')); wool=mat('wool',(.12,.105,.095),.95,tex='poly_wool_herringbone',scale=3.2,mix=cloth,bump=.25,nscale=45); knit=mat('knit',hatc,.95,bump=.6,nscale=120)
    ph=pheran(b,rig,wool,length=length); tr=trousers(b,rig,mat('trs',(.05,.048,.05),.95,bump=.3,nscale=60)); boots(b,rig,mat('boot',(.018,.012,.009),.45,bump=.25,nscale=40),None); cap_hat(b,rig,knit); muffler(b,rig,mat('muff',(.2,.03,.03),.95,tex='wool_boucle',scale=5,mix=tuple(min(1,q*1.5) for q in scarf))); beard(b,rig,bcol,blen,seed=seed)
    eb=[o for o in bpy.data.objects if o.name.startswith(b.name) and 'eyebrow' in o.name][0]; eb.data.materials.clear(); eb.data.materials.append(mat('brow',tuple(q*.5 for q in bcol),.8)) if False else None
    import bmesh; bm=bmesh.new(); bm.from_mesh(b.data); bmesh.ops.delete(bm,geom=[v for v in bm.verts if (v.co.z<1.3 and abs(v.co.x)<.32) or v.co.z<.9],context='VERTS'); bm.to_mesh(b.data); bm.free()
    return b,rig,ph
def beard(b,rig,col=(.6,.58,.55),length=.028,count=5200,full=True,seed=1):
    v,n,F=evalco(b); B=bones(rig); hz=B['head'][0][2]; R=random.Random(seed); face=[]
    fr=v[(np.abs(v[:,0])<.02)&(v[:,2]>hz-.02)&(v[:,2]<hz+.16)]; nose=fr[fr[:,1].argmin()]; nz,ny=nose[2],nose[1]
    pts=[]; dirs=[]
    for f in F:
        q=v[list(f)]; c=q.mean(0); x,y,z=c; dz=nz-z
        if y>ny+.115 or z<nz-.135 or z>nz+.03: continue
        side=abs(x); must=.012<dz<.026 and side<.033 and y<ny+.035; mouth=.024<dz<.052 and side<.028; chin=dz>.05 and y<ny+.09; cheek=side>.033 and dz>.012+max(0,(.062-side))*.75 and y<ny+.105; burn=side>.055 and y>ny+.07 and y<ny+.1 and dz>-.03
        if (must or chin or cheek or burn) and not mouth: a=np.linalg.norm(np.cross(q[1]-q[0],q[2]-q[0])); face.append((f,q,n[list(f)].mean(0),a,must))
    tot=sum(x[3] for x in face); crv=bpy.data.curves.new('beard','CURVE'); crv.dimensions='3D'; crv.bevel_depth=.00055; crv.bevel_resolution=0
    for f,q,nn,a,must in face:
        k=a/tot*count; k=int(k)+(R.random()<k%1)
        for _ in range(k):
            w=np.random.default_rng(R.randrange(1<<30)).dirichlet([1]*len(q)); p=(q*w[:,None]).sum(0); L=length*(.55 if must else 1)*R.uniform(.55,1.2); d=nn*.45+np.array([R.gauss(0,.22)+(np.sign(p[0])*.35 if must else 0),-.12,-.8]); d/=np.linalg.norm(d); s=crv.splines.new('POLY'); s.points.add(3)
            for i in range(4): t=i/3; e=p-nn*.001+nn*L*.35*t+d*L*t*(.5+.5*t); s.points[i].co=(*e,1); s.points[i].radius=1-.75*t
    M=mat('hair',col,.45); crv.materials.append(M); o=link(bpy.data.objects.new('beard',crv)); tobone(o,rig,'head'); return o
def ik(rig,side,name=None):
    e=link(bpy.data.objects.new(f'ik_{side}',None)); e.empty_display_size=.05; c=rig.pose.bones[f'lowerarm_{side}'].constraints.new('IK'); c.target=e; c.chain_count=2; p=link(bpy.data.objects.new(f'pole_{side}',None)); c.pole_target=p; c.pole_angle=math.radians(-90); return e,p
def rot(rig,bone,x=0,y=0,z=0,frame=None):
    b=rig.pose.bones[bone]; b.rotation_mode='XYZ'; b.rotation_euler=[math.radians(k) for k in (x,y,z)]
    if frame is not None: b.keyframe_insert('rotation_euler',frame=frame)
def world_turn(rig,bone,axis,deg):
    """turn a bone about a world axis through its own head"""
    bpy.context.view_layer.update(); pb=rig.pose.bones[bone]; mw=rig.matrix_world@pb.matrix; h=mw.translation.copy(); r=Matrix.Translation(h)@Matrix.Rotation(math.radians(deg),4,V(axis))@Matrix.Translation(-h); pb.matrix=rig.matrix_world.inverted()@r@mw; bpy.context.view_layer.update()
def grip(rig,side,curl=62):
    for f in ('index','middle','ring','pinky'):
        for i in (1,2,3): rot(rig,f'{f}_0{i}_{side}',x=curl if i>1 else curl*.7)
    rot(rig,f'thumb_02_{side}',x=25)
