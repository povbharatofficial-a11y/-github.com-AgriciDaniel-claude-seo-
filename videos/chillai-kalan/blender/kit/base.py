import bpy,os,math,random,numpy as np,addon_utils
from mathutils import Vector as V, Matrix, noise, Euler
from skimage import measure
# working folder: holds as/ (Poly Haven files), mp/data (MakeHuman CC0 assets) and receives fr/ (frames)
K=os.path.join(os.environ.get('CK_WORK',os.getcwd()),''); AS=K+'as/'; MH=K+'mp/data/'
S=bpy.context.scene; C=bpy.context
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); global S; S=bpy.context.scene; return S
def link(o): bpy.context.scene.collection.objects.link(o); return o
def mesh(name,v,f,mat=None,smooth=True,uv=None):
    m=bpy.data.meshes.new(name); m.from_pydata([tuple(x) for x in v],[],[tuple(int(i) for i in x) for x in f]); m.update()
    if smooth: m.shade_smooth()
    if mat: m.materials.append(mat)
    return link(bpy.data.objects.new(name,m))
def img(p,nc=False):
    i=bpy.data.images.load(p,check_existing=True)
    if nc: i.colorspace_settings.name='Non-Color'
    return i
def mat(name,col=(.5,.5,.5),rough=.6,tex=None,scale=1.,bump=0,noise=0,nscale=8,metal=0,snow=0,mix=None,trans=0,emit=None,estr=0,normal=1.,sat=None,ior=1.45,coords='Object',nsharp=False):
    """principled material: colour or box-mapped scan texture, extra noise bump, optional snow on upward faces"""
    m=bpy.data.materials.new(name); m.use_fake_user=True; m.use_nodes=True; N=m.node_tree.nodes; L=m.node_tree.links; N.clear()
    out=N.new('ShaderNodeOutputMaterial'); b=N.new('ShaderNodeBsdfPrincipled'); L.new(b.outputs[0],out.inputs[0]); I=b.inputs
    I['Base Color'].default_value=(*col,1); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal; I['Transmission Weight'].default_value=trans; I['IOR'].default_value=ior
    if emit: I['Emission Color'].default_value=(*emit,1); I['Emission Strength'].default_value=estr
    tc=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(scale,)*3; L.new(tc.outputs[coords],mp.inputs[0]); colr=None; nor=None
    def T(sfx,nc):
        p=f'{AS}t/{tex}_{sfx}.jpg'
        if not os.path.exists(p): return None
        t=N.new('ShaderNodeTexImage'); t.image=img(p,nc); t.projection='BOX'; t.projection_blend=.3; L.new(mp.outputs[0],t.inputs[0]); return t.outputs[0]
    if tex:
        d=T('d',False)
        if d:
            if mix is not None:
                x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; L.new(d,x.inputs[6]); x.inputs[7].default_value=(*mix,1); d=x.outputs[2]
            if sat is not None:
                h=N.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value=sat; L.new(d,h.inputs['Color']); d=h.outputs[0]
            colr=d
        r=T('r',True); 
        if r: L.new(r,I['Roughness'])
        n=T('n',True)
        if n: nm=N.new('ShaderNodeNormalMap'); nm.inputs[0].default_value=normal; L.new(n,nm.inputs[1]); nor=nm.outputs[0]
    if bump:
        z=N.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=nscale; z.inputs['Detail'].default_value=6; L.new(tc.outputs[coords],z.inputs['Vector']); bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.05; L.new(z.outputs[0],bp.inputs['Height'])
        if nor: L.new(nor,bp.inputs['Normal'])
        nor=bp.outputs[0]
    if noise:
        z=N.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=nscale*.5; z.inputs['Detail'].default_value=5; L.new(tc.outputs[coords],z.inputs['Vector']); x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=noise
        if colr: L.new(colr,x.inputs[6])
        else: x.inputs[6].default_value=(*col,1)
        L.new(z.outputs[0],x.inputs[7]); g=N.new('ShaderNodeHueSaturation'); g.inputs['Value'].default_value=1+noise*.9; L.new(x.outputs[2],g.inputs['Color']); colr=g.outputs[0]
    if snow:
        geo=N.new('ShaderNodeNewGeometry'); sp=N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'],sp.inputs[0]); z=N.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=2.5; z.inputs['Detail'].default_value=6; L.new(geo.outputs['Position'],z.inputs['Vector']); a=N.new('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; a.inputs[1].default_value=.55; L.new(z.outputs[0],a.inputs[0]); L.new(sp.outputs[2],a.inputs[2])
        mr=N.new('ShaderNodeMapRange'); mr.inputs[1].default_value=1.15-snow*.8; mr.inputs[2].default_value=1.3-snow*.8; L.new(a.outputs[0],mr.inputs[0]); x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(mr.outputs[0],x.inputs[0])
        if colr: L.new(colr,x.inputs[6])
        else: x.inputs[6].default_value=(*col,1)
        x.inputs[7].default_value=(.82,.88,.95,1); colr=x.outputs[2]
    if colr: L.new(colr,I['Base Color'])
    if nor: L.new(nor,I['Normal'])
    return m
def snowmat(name='snow',scale=1,blue=0):
    m=bpy.data.materials.new(name); m.use_fake_user=True; m.use_nodes=True; N=m.node_tree.nodes; L=m.node_tree.links; b=N['Principled BSDF']; b.inputs['Base Color'].default_value=(.83,.89,.96,1); b.inputs['Roughness'].default_value=.55; g=N.new('ShaderNodeNewGeometry').outputs['Position']; prev=None
    for s,d,st in ((.9,.12,.5),(7,.02,.45),(90,.0025,.5)):
        z=N.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=s*scale; z.inputs['Detail'].default_value=3; L.new(g,z.inputs['Vector']); q=N.new('ShaderNodeBump'); q.inputs['Strength'].default_value=st; q.inputs['Distance'].default_value=d; L.new(z.outputs[0],q.inputs['Height'])
        if prev: L.new(prev,q.inputs['Normal'])
        prev=q.outputs[0]
    L.new(prev,b.inputs['Normal']); return m
def sdfmesh(name,fn,lo,hi,h,mat=None,smooth=1):
    """marching-cubes mesh of a signed distance function given as fn(x,y,z)"""
    lo=np.array(lo,float); hi=np.array(hi,float); n=np.ceil((hi-lo)/h).astype(int)+1; g=np.meshgrid(*[lo[i]+np.arange(n[i])*h for i in range(3)],indexing='ij'); d=fn(*g); v,f,_,_=measure.marching_cubes(d.astype(np.float32),0,spacing=(h,)*3); return mesh(name,v+lo,f[:,::-1],mat)
def cap(p,a,b,ra,rb):
    a=np.array(a,float); b=np.array(b,float); ab=b-a; t=np.clip(((p[0]-a[0])*ab[0]+(p[1]-a[1])*ab[1]+(p[2]-a[2])*ab[2])/(ab@ab),0,1); return np.sqrt(sum((p[i]-a[i]-ab[i]*t)**2 for i in range(3)))-(ra+(rb-ra)*t)
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b+(a-b)*h-k*h*(1-h)
def join(obs,name=None):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]; bpy.ops.object.join(); o=obs[0]
    if name: o.name=name
    return o
def box(c,s,mat,rot=(0,0,0),bev=.01):
    bpy.ops.mesh.primitive_cube_add(size=1,location=c,rotation=rot); o=bpy.context.object; o.scale=s; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=2
    o.data.materials.append(mat); return o
def rod(a,b,r,mat,r2=None,n=14):
    a=V(a); b=V(b); d=b-a; bpy.ops.mesh.primitive_cone_add(vertices=n,radius1=r,radius2=r if r2 is None else r2,depth=d.length,location=(a+b)/2); o=bpy.context.object; o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); o.data.shade_smooth(); o.data.materials.append(mat); return o
def loft(name,secs,mat,close=False,capends=True,smooth=True):
    n=len(secs[0]); v=[p for s in secs for p in s]; f=[]
    for i in range(len(secs)-1):
        for j in range(n if close else n-1): k=(j+1)%n; f.append((i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j))
    if capends and close: f+= [tuple(range(n))[::-1],tuple(range((len(secs)-1)*n,len(secs)*n))]
    return mesh(name,v,f,mat,smooth)
def gltf(i,name=None,h=None):
    b=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{AS}{i}/{i}.gltf'); n=[o for o in bpy.data.objects if o not in b]; ms=[o for o in n if o.type=='MESH']; o=join(ms,name or i) if len(ms)>1 else ms[0]; o.rotation_mode='XYZ'
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply()
    if h: z=[v.co.z for v in o.data.vertices]; k=h/(max(z)-min(z)); o.scale=(k,)*3; bpy.ops.object.transform_apply()
    return o
def world(hdr,strength=1,rot=0,tint=None,bg=None):
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; N=w.node_tree.nodes; L=w.node_tree.links; N.clear(); o=N.new('ShaderNodeOutputWorld'); b=N.new('ShaderNodeBackground'); L.new(b.outputs[0],o.inputs[0]); b.inputs[1].default_value=strength
    if hdr:
        e=N.new('ShaderNodeTexEnvironment'); e.image=img(AS+f'h/{hdr}.hdr'); tc=N.new('ShaderNodeTexCoord'); m=N.new('ShaderNodeMapping'); m.inputs['Rotation'].default_value[2]=rot; L.new(tc.outputs['Generated'],m.inputs[0]); L.new(m.outputs[0],e.inputs[0]); c=e.outputs[0]
        if tint: x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; L.new(c,x.inputs[6]); x.inputs[7].default_value=(*tint,1); c=x.outputs[2]
        L.new(c,b.inputs[0])
        if bg:
            g=N.new('ShaderNodeBackground'); g.inputs[1].default_value=1; mx=N.new('ShaderNodeMixShader'); lp=N.new('ShaderNodeLightPath'); L.new(lp.outputs['Is Camera Ray'],mx.inputs[0]); L.new(b.outputs[0],mx.inputs[1]); L.new(g.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],o.inputs[0]); sp=N.new('ShaderNodeSeparateXYZ'); tc=N.new('ShaderNodeTexCoord'); L.new(tc.outputs['Generated'],sp.inputs[0]); r=N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.0; r.color_ramp.elements[0].color=(*bg[0],1); r.color_ramp.elements[1].position=.45; r.color_ramp.elements[1].color=(*bg[1],1); L.new(sp.outputs[2],r.inputs[0]); L.new(r.outputs[0],g.inputs[0])
    else: b.inputs[0].default_value=(*(tint or (.5,.6,.7)),1)
def sun(az,el,energy,col=(1,.95,.88),angle=3):
    l=bpy.data.lights.new('sun','SUN'); l.energy=energy; l.color=col; l.angle=math.radians(angle); o=link(bpy.data.objects.new('sun',l)); o.rotation_euler=(math.radians(90-el),0,math.radians(az)); return o
def area(loc,target,energy,size,col=(1,1,1)):
    l=bpy.data.lights.new('a','AREA'); l.energy=energy; l.size=size; l.color=col; o=link(bpy.data.objects.new('a',l)); o.location=loc; o.rotation_euler=(V(target)-V(loc)).to_track_quat('-Z','Y').to_euler(); return o
def camera(loc,look,lens=35,fstop=None,focus=None):
    c=bpy.data.cameras.new('cam'); o=link(bpy.data.objects.new('cam',c)); c.sensor_fit='VERTICAL'; c.sensor_height=36; c.lens=lens; c.clip_end=5000; c.clip_start=.02; aim(o,loc,look); bpy.context.scene.camera=o
    if fstop: c.dof.use_dof=True; c.dof.aperture_fstop=fstop; c.dof.focus_distance=focus or (V(look)-V(loc)).length
    return o
def aim(o,loc,look,roll=0): o.location=loc; q=(V(look)-V(loc)).to_track_quat('-Z','Y'); o.rotation_euler=(q.to_matrix()@Matrix.Rotation(roll,3,'Z')).to_euler()
def setup(w=720,h=1280,spp=12,denoise=True,exposure=0,look='AgX - Medium High Contrast'):
    s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles; c.samples=spp; c.use_denoising=denoise; c.denoiser='OPENIMAGEDENOISE'; c.denoising_quality='FAST'; c.denoising_prefilter='FAST'; c.use_adaptive_sampling=False; c.max_bounces=4; c.diffuse_bounces=1; c.glossy_bounces=1; c.volume_bounces=0; s.cycles.volume_step_rate=3; s.cycles.volume_max_steps=48; c.transmission_bounces=4; c.transparent_max_bounces=8; c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=4; c.sample_clamp_direct=20; s.render.use_persistent_data=True; s.render.resolution_x=w; s.render.resolution_y=h; s.render.resolution_percentage=100; s.view_settings.view_transform='AgX'; s.view_settings.look=look; s.view_settings.exposure=exposure; s.render.image_settings.file_format='JPEG'; s.render.image_settings.quality=95
def shoot(path):
    bpy.context.scene.render.filepath=path; bpy.ops.render.render(write_still=True)
