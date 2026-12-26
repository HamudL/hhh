"""Cycles scene: the ink tiger frozen in a wall of ice. python ice.py <shot> <w> <h> <spp> <out> """
import bpy, sys, math, random, time, numpy as np
import os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from paths import D,font_file,gpu
shot,W,H,spp,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
random.seed(7);np.random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.engine='CYCLES';c=sc.cycles
print('DEVICE',gpu(sc));c.samples=spp;c.use_adaptive_sampling=True;c.adaptive_threshold=.02;c.use_denoising=False
c.max_bounces=8;c.transmission_bounces=6;c.glossy_bounces=3;c.diffuse_bounces=2;c.transparent_max_bounces=12;c.caustics_reflective=False;c.caustics_refractive=False;c.sample_clamp_indirect=6
sc.render.resolution_x,sc.render.resolution_y=W,H
vl=sc.view_layers[0]
wd=bpy.data.worlds.new('w');sc.world=wd;wd.use_nodes=True;wd.node_tree.nodes['Background'].inputs[0].default_value=(.004,.007,.012,1)
def P(x,y,z=0): return ((x-1145)/1000,-z/1000,(1200-y)/1000)      # drawing units -> metres
def link(o): sc.collection.objects.link(o);return o
def mat(name):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();return m,nt
def N(nt,t,**k):
    n=nt.nodes.new(t)
    for a,v in k.items():
        if a.startswith('i_'): n.inputs[a[2:].replace('_',' ')].default_value=v
        else: setattr(n,a,v)
    return n
def group(name):
    if name not in vl.lightgroups: vl.lightgroups.add(name=name)
    return name
# ---- tiger
z=np.load(D+'tiger.npz');V=z['V'];T=z['T']
def deform(v):
    """same pose as the site: jaw open, brow down, snarl"""
    x,y=v[:,0].copy(),v[:,1].copy();dz=v[:,2].copy()
    ss=lambda a,b,t:(lambda q:q*q*(3-2*q))(np.clip((t-a)/(b-a),0,1))
    jx=1-ss(290,560,np.abs(x-1138));jy=ss(1360,1840,y)*(1-.62*ss(1950,2240,y))
    ox,oy=x.copy(),y.copy();JAW,SN,BR=POSE
    oy+=(JAW-1)*215*jx*jy;ox-=(x-1138)*(JAW-1)*.07*jx*jy
    g=lambda cx,cy,rx,ry:np.exp(-((x-cx)/rx)**2-((y-cy)/ry)**2)
    oy-=SN*44*g(1140,1190,330,190);k=np.exp(-((np.abs(x-1138)-250)/130)**2-((y-1330)/150)**2);ox+=np.sign(x-1138)*22*SN*k;oy-=12*SN*k
    oy+=BR*46*g(1160,745,290,125);oy-=BR*13*np.exp(-((np.abs(x-1160)-430)/170)**2-((y-690)/110)**2)
    return np.stack([ox,oy,dz],1)
POSE=(.98,.35,.85)
def mesh(name,co,tri,smooth=True):
    me=bpy.data.meshes.new(name);me.vertices.add(len(co));me.vertices.foreach_set('co',co.astype(np.float32).ravel())
    me.loops.add(len(tri)*3);me.loops.foreach_set('vertex_index',tri.astype(np.int32).ravel())
    me.polygons.add(len(tri));me.polygons.foreach_set('loop_start',np.arange(0,len(tri)*3,3,dtype=np.int32));me.polygons.foreach_set('loop_total',np.full(len(tri),3,np.int32))
    me.update(calc_edges=True);me.validate()
    if smooth: me.polygons.foreach_set('use_smooth',np.ones(len(tri),bool))
    return link(bpy.data.objects.new(name,me))
v=deform(V);co=np.stack([(v[:,0]-1145)/1000,-v[:,2]/1000,(1200-v[:,1])/1000],1)
tiger=mesh('tiger',co,T)
m,nt=mat('ink')
o_=N(nt,'ShaderNodeOutputMaterial');b=N(nt,'ShaderNodeBsdfPrincipled');b.inputs['Base Color'].default_value=(.006,.006,.009,1);b.inputs['Roughness'].default_value=.3;b.inputs['Coat Weight'].default_value=.6;b.inputs['Coat Roughness'].default_value=.08
no=N(nt,'ShaderNodeTexNoise');no.inputs['Scale'].default_value=38;no.inputs['Detail'].default_value=5;tc=N(nt,'ShaderNodeTexCoord');nt.links.new(tc.outputs['Object'],no.inputs['Vector'])
bu=N(nt,'ShaderNodeBump');bu.inputs['Strength'].default_value=.22;bu.inputs['Distance'].default_value=.012;nt.links.new(no.outputs['Fac'],bu.inputs['Height']);nt.links.new(bu.outputs['Normal'],b.inputs['Normal'])
# what is deeper in the ice disappears in it: cheap fog from the length of the ray
lp=N(nt,'ShaderNodeLightPath');ge=N(nt,'ShaderNodeNewGeometry');sx=N(nt,'ShaderNodeSeparateXYZ');nt.links.new(ge.outputs['Position'],sx.inputs[0])
mr=N(nt,'ShaderNodeMapRange');mr.inputs['From Min'].default_value=-.75;mr.inputs['From Max'].default_value=.15;mr.inputs['To Min'].default_value=0;mr.inputs['To Max'].default_value=.62;nt.links.new(sx.outputs['Y'],mr.inputs['Value'])
em=N(nt,'ShaderNodeEmission');em.inputs[0].default_value=(.10,.26,.40,1);em.inputs[1].default_value=.55
mx=N(nt,'ShaderNodeMixShader');nt.links.new(mr.outputs[0],mx.inputs[0]);nt.links.new(b.outputs[0],mx.inputs[1]);nt.links.new(em.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],o_.inputs[0])
tiger.data.materials.append(m);tiger.lightgroup=group('fog')
# whiskers
WH=[[[890,1125],[700,1060],[560,1022],[390,990],[200,935]],[[905,1178],[650,1180],[400,1178],[145,1175]],[[945,1218],[800,1245],[650,1275],[520,1297],[300,1340]],[[1400,1140],[1600,1090],[1760,1052],[1960,1012],[2130,987]],[[1445,1182],[1650,1168],[1800,1146],[1950,1132],[2100,1132],[2215,1146]],[[1385,1228],[1600,1238],[1790,1255],[1900,1270],[2000,1305],[2120,1355]]]
for w in WH:
    cu=bpy.data.curves.new('wh','CURVE');cu.dimensions='3D';cu.bevel_depth=.0085;cu.bevel_resolution=3;sp=cu.splines.new('NURBS');sp.points.add(len(w)-1);sp.use_endpoint_u=True;sp.order_u=3
    for i,(x,y) in enumerate(w):
        k=i/(len(w)-1);sp.points[i].co=(*P(x,y,700-430*k+120*math.sin(k*3)),1);sp.points[i].radius=1-.75*k
    o=link(bpy.data.objects.new('wh',cu));cu.materials.append(m);o.lightgroup='fog'
# eyes
m2,nt=mat('eye');o_=N(nt,'ShaderNodeOutputMaterial');em=N(nt,'ShaderNodeEmission');tc=N(nt,'ShaderNodeTexCoord');uv=tc.outputs['Object'];ln=N(nt,'ShaderNodeVectorMath',operation='LENGTH');nt.links.new(uv,ln.inputs[0])
cr=N(nt,'ShaderNodeValToRGB');e=cr.color_ramp.elements;e[0].position=.30;e[0].color=(0,0,0,1);e[1].position=.37;e[1].color=(1,.50,.12,1)
for p_,c_ in ((.55,(1,.26,.035,1)),(.80,(1,.085,.012,1)),(.93,(.30,.012,.002,1)),(1.0,(.02,.0,.0,1))): q=e.new(p_);q.color=c_
nt.links.new(ln.outputs['Value'],cr.inputs[0])
gr=N(nt,'ShaderNodeVectorMath',operation='NORMALIZE');nt.links.new(uv,gr.inputs[0])
def fib(scale,detail,mul,add,wob):
    v=N(nt,'ShaderNodeVectorMath',operation='MULTIPLY_ADD');v.inputs[1].default_value=(scale,)*3;nt.links.new(gr.outputs[0],v.inputs[0]);k=N(nt,'ShaderNodeVectorMath',operation='SCALE');nt.links.new(uv,k.inputs[0]);k.inputs['Scale'].default_value=wob;nt.links.new(k.outputs[0],v.inputs[2])
    n=N(nt,'ShaderNodeTexNoise');n.inputs['Scale'].default_value=1;n.inputs['Detail'].default_value=detail;nt.links.new(v.outputs[0],n.inputs['Vector']);q=N(nt,'ShaderNodeMath',operation='MULTIPLY_ADD');q.use_clamp=False;q.inputs[1].default_value=mul;q.inputs[2].default_value=add;nt.links.new(n.outputs['Fac'],q.inputs[0]);mm=N(nt,'ShaderNodeMath',operation='MAXIMUM');mm.inputs[1].default_value=.05;nt.links.new(q.outputs[0],mm.inputs[0]);return mm.outputs[0]
f1=fib(11,5,6.4,-2.2,1.6);f2=fib(3.2,3,3.2,-.6,2.2);mu=N(nt,'ShaderNodeMath',operation='MULTIPLY');nt.links.new(f1,mu.inputs[0]);nt.links.new(f2,mu.inputs[1])
nt.links.new(cr.outputs[0],em.inputs[0]);nt.links.new(mu.outputs[0],em.inputs[1]);nt.links.new(em.outputs[0],o_.inputs[0])
m6,nt=mat('cornea');o_=N(nt,'ShaderNodeOutputMaterial');tr=N(nt,'ShaderNodeBsdfTransparent');gl=N(nt,'ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=.03;fr=N(nt,'ShaderNodeFresnel');fr.inputs[0].default_value=1.7;mx=N(nt,'ShaderNodeMixShader');nt.links.new(fr.outputs[0],mx.inputs[0]);nt.links.new(tr.outputs[0],mx.inputs[1]);nt.links.new(gl.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],o_.inputs[0])
NOEMB=bpy.data.collections.new('noember')
EY=[(866,863+18,47,1),(1468,861+18,54,-1)]
for x,y,r,side in EY:
    # iris: a disc whose top is cut off by the angry lid, slanting down towards the nose
    n=160;a=np.linspace(0,2*np.pi,n,endpoint=False);u,w_=np.cos(a),np.sin(a);lim=.50-.42*u*side;w_=np.minimum(w_,lim)
    co=np.concatenate([[[0,0,0]],np.stack([u,np.zeros(n),w_],1)]);t=np.array([[0,1+i,1+(i+1)%n] for i in range(n)])
    o=mesh('iris',co,t,False);o.location=P(x,y,410);s_=r*1.10/1000;o.scale=(s_,s_,s_);o.data.materials.append(m2);o.lightgroup=group('iris')
    # the lid itself: one more brush stroke
    cu=bpy.data.curves.new('lid','CURVE');cu.dimensions='3D';cu.bevel_depth=.0115;cu.bevel_resolution=4;sp=cu.splines.new('NURBS');sp.points.add(4);sp.use_endpoint_u=True;sp.order_u=3
    for i,k in enumerate(np.linspace(-1.75,1.75,5)): sp.points[i].co=(*P(x+k*r,y-(.56-.42*k*side)*r-6*(1-abs(k)/1.75),424),1);sp.points[i].radius=(.55,1.05,1.25,1.05,.55)[i]
    lo=link(bpy.data.objects.new('lid',cu));cu.materials.append(m);lo.lightgroup='fog'
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=1,location=P(x,y,398));o=bpy.context.object;o.scale=(s_*1.04,s_*.58,s_*1.04);bpy.ops.object.shade_smooth();o.data.materials.append(m6);NOEMB.objects.link(o)
    l=bpy.data.lights.new('el','POINT');l.energy=5.5;l.color=(1,.23,.05);l.shadow_soft_size=.05;o=link(bpy.data.objects.new('el',l));o.location=P(x,y,560);o.lightgroup=group('ember');o.visible_camera=False;o.visible_transmission=False;o.visible_glossy=True;o.light_linking.receiver_collection=NOEMB
for k in NOEMB.collection_objects: k.light_linking.link_state='EXCLUDE'
# ---- glow behind him
m3,nt=mat('glow');o_=N(nt,'ShaderNodeOutputMaterial');em=N(nt,'ShaderNodeEmission');tc=N(nt,'ShaderNodeTexCoord');mp=N(nt,'ShaderNodeMapping');mp.inputs['Scale'].default_value=(.62,.62,.50);nt.links.new(tc.outputs['Object'],mp.inputs[0]);ln=N(nt,'ShaderNodeVectorMath',operation='LENGTH');nt.links.new(mp.outputs[0],ln.inputs[0])
cr=N(nt,'ShaderNodeValToRGB');e=cr.color_ramp.elements;cr.color_ramp.interpolation='EASE';e[0].position=.05;e[0].color=(.42,.74,.95,1);e[1].position=1;e[1].color=(.004,.012,.022,1);q=e.new(.42);q.color=(.085,.23,.36,1)
ns=N(nt,'ShaderNodeTexNoise');ns.inputs['Scale'].default_value=2.2;ns.inputs['Detail'].default_value=7;ns.inputs['Distortion'].default_value=1.1;nt.links.new(tc.outputs['Object'],ns.inputs['Vector'])
ad=N(nt,'ShaderNodeMath',operation='MULTIPLY_ADD');ad.inputs[1].default_value=.55;nt.links.new(ns.outputs['Fac'],ad.inputs[0]);sb=N(nt,'ShaderNodeMath',operation='SUBTRACT');sb.inputs[1].default_value=.28;nt.links.new(ln.outputs['Value'],sb.inputs[0]);nt.links.new(sb.outputs[0],ad.inputs[2]);nt.links.new(ad.outputs[0],cr.inputs[0]);nt.links.new(cr.outputs[0],em.inputs[0]);em.inputs[1].default_value=1.0;nt.links.new(em.outputs[0],o_.inputs[0])
bpy.ops.mesh.primitive_plane_add(size=12,location=(0,.55,0),rotation=(math.pi/2,0,0));o=bpy.context.object
# plane is rotated: object coords are x,y -> use them directly
mp.inputs['Scale'].default_value=(.62,.50,0);o.data.materials.append(m3);o.lightgroup=group('back')
# ---- fracture sheets inside the ice
m4,nt=mat('crack');o_=N(nt,'ShaderNodeOutputMaterial');tr=N(nt,'ShaderNodeBsdfTransparent');gl=N(nt,'ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=.16;gl.inputs['Color'].default_value=(.75,.92,1,1);tl=N(nt,'ShaderNodeBsdfTranslucent');tl.inputs[0].default_value=(.7,.9,1,1)
tc=N(nt,'ShaderNodeTexCoord');n1=N(nt,'ShaderNodeTexNoise');n1.inputs['Scale'].default_value=2.6;n1.inputs['Detail'].default_value=9;n1.inputs['Roughness'].default_value=.62;n1.inputs['Distortion'].default_value=.6;nt.links.new(tc.outputs['Object'],n1.inputs['Vector'])
r1=N(nt,'ShaderNodeValToRGB');r1.color_ramp.elements[0].position=.50;r1.color_ramp.elements[1].position=.70;nt.links.new(n1.outputs['Fac'],r1.inputs[0]);ln=N(nt,'ShaderNodeVectorMath',operation='LENGTH');nt.links.new(tc.outputs['Object'],ln.inputs[0]);f=N(nt,'ShaderNodeMapRange');f.inputs['From Min'].default_value=1.0;f.inputs['From Max'].default_value=.35;f.inputs['To Max'].default_value=.6;nt.links.new(ln.outputs['Value'],f.inputs['Value']);mu=N(nt,'ShaderNodeMath',operation='MULTIPLY');nt.links.new(r1.outputs[0],mu.inputs[0]);nt.links.new(f.outputs[0],mu.inputs[1])
bn=N(nt,'ShaderNodeBump');bn.inputs['Strength'].default_value=.5;bn.inputs['Distance'].default_value=.05;nt.links.new(n1.outputs['Fac'],bn.inputs['Height']);nt.links.new(bn.outputs[0],gl.inputs['Normal'])
a1=N(nt,'ShaderNodeMixShader');a1.inputs[0].default_value=.45;nt.links.new(gl.outputs[0],a1.inputs[1]);nt.links.new(tl.outputs[0],a1.inputs[2]);a2=N(nt,'ShaderNodeMixShader');nt.links.new(mu.outputs[0],a2.inputs[0]);nt.links.new(tr.outputs[0],a2.inputs[1]);nt.links.new(a1.outputs[0],a2.inputs[2]);nt.links.new(a2.outputs[0],o_.inputs[0])
def sheet(loc,rot,size,bend):
    n=40;g=np.linspace(-1,1,n);X,Y=np.meshgrid(g,g);Z=bend*(X**2*.5+.35*X*Y)+.05*np.sin(X*5+Y*3)
    co=np.stack([X,Y,Z],-1).reshape(-1,3);i=np.arange(n*n).reshape(n,n);t=np.concatenate([np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:]],-1).reshape(-1,3),np.stack([i[:-1,:-1],i[1:,1:],i[1:,:-1]],-1).reshape(-1,3)])
    o=mesh('sheet',co,t);o.location=loc;o.rotation_euler=rot;o.scale=(size,)*3;o.data.materials.append(m4);return o
for i in range(15):
    a=random.uniform(0,6.28);r=random.uniform(.75,1.5);sheet((math.cos(a)*r,random.uniform(-.95,.2),math.sin(a)*r*1.15),(random.uniform(.6,2.5),random.uniform(-.9,.9),random.uniform(-1.2,1.2)),random.uniform(.5,1.05),random.uniform(-.4,.4))
for i in range(4): sheet((random.uniform(-.7,.7),random.uniform(-1.05,-.9),random.uniform(-.9,.9)),(random.uniform(.9,2.2),random.uniform(-.5,.5),random.uniform(-1,1)),random.uniform(.3,.5),.3)
m7,nt=mat('bubble');o_=N(nt,'ShaderNodeOutputMaterial');tr=N(nt,'ShaderNodeBsdfTransparent');gl=N(nt,'ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=.12;df=N(nt,'ShaderNodeBsdfDiffuse');df.inputs[0].default_value=(.8,.93,1,1);lw=N(nt,'ShaderNodeLayerWeight');lw.inputs[0].default_value=.35;a1=N(nt,'ShaderNodeMixShader');a1.inputs[0].default_value=.5;nt.links.new(gl.outputs[0],a1.inputs[1]);nt.links.new(df.outputs[0],a1.inputs[2]);mx=N(nt,'ShaderNodeMixShader');nt.links.new(lw.outputs['Facing'],mx.inputs[0]);nt.links.new(tr.outputs[0],mx.inputs[1]);nt.links.new(a1.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],o_.inputs[0])
bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,radius=1);bs=bpy.context.object;bpy.ops.object.shade_smooth();bs.data.materials.append(m7);bs.location=(0,40,0)
for col in range(26):
    a=random.uniform(0,6.28);r=random.uniform(.55,1.7);bx,bz=math.cos(a)*r,math.sin(a)*r*1.1;q=random.uniform(.004,.017)
    for k in range(random.randint(3,11)):
        o=bpy.data.objects.new('b',bs.data);link(o);s_=q*random.uniform(.35,1.25);o.location=(bx+random.gauss(0,.05),random.uniform(-.98,-.35),bz+random.gauss(0,.05));o.scale=(s_,s_*random.uniform(.3,.6),s_)
# ---- front of the ice: calm in the middle, rough hewn towards the frame
def fbm(x,y,seed,oct=5,f0=1.):
    r=np.random.RandomState(seed);o=np.zeros_like(x);a=1.
    for k in range(oct):
        f=f0*2**k
        for _ in range(4):
            t=r.uniform(0,6.28);o+=a*np.sin((x*np.cos(t)+y*np.sin(t))*f*2.4+r.uniform(0,6.28))/4
        a*=.5
    return o
n=1000;gx=np.linspace(-2.6,2.6,n);X,Z=np.meshgrid(gx,gx);R=np.hypot(X*.95,Z*.82)
from scipy.spatial import cKDTree
def chisel(num,seed,ax,az,rot,warp,amp,tilt,soft):
    """plates broken off at random angles: stretched, warped cells, every one a tilted plane with a hard edge"""
    r=np.random.RandomState(seed);c_,s_=np.cos(rot),np.sin(rot);wx=X+warp*fbm(X,Z,seed+20,3,.9);wz=Z+warp*fbm(X,Z,seed+40,3,.9)
    u=(wx*c_+wz*s_)*ax;v=(-wx*s_+wz*c_)*az;cells=r.uniform(-4.4,4.4,(num,2));hh=r.uniform(0,1,num)**1.6;tl=r.normal(0,1,(num,2))
    dist,ii=cKDTree(cells).query(np.stack([u.ravel(),v.ravel()],1),k=3);fa=hh[ii]*amp+(u.ravel()[:,None]-cells[ii,0])*tl[ii,0]*tilt+(v.ravel()[:,None]-cells[ii,1])*tl[ii,1]*tilt
    w=np.exp(-(dist-dist[:,:1])/soft);return ((fa*w).sum(1)/w.sum(1)).reshape(X.shape)
F=chisel(420,4,1.6,.62,.35,.22,.34,.22,.006)+chisel(900,9,1.0,2.1,-.5,.16,.10,.10,.004)*.55+.05*np.abs(fbm(X,Z,77,5,1.6))
k=np.clip((R-.80)/.75,0,1);k=k*k*(3-2*k)
Y=-1.02-(.022*fbm(X,Z,1,5,1.1)+.004*fbm(X,Z,2,3,9.))-k*(F*1.0+.10*R)
co=np.stack([X,Y,Z],-1).reshape(-1,3);i=np.arange(n*n).reshape(n,n);t=np.concatenate([np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:]],-1).reshape(-1,3),np.stack([i[:-1,:-1],i[1:,1:],i[1:,:-1]],-1).reshape(-1,3)])
front=mesh('front',co,t)
m5,nt=mat('ice');o_=N(nt,'ShaderNodeOutputMaterial');b=N(nt,'ShaderNodeBsdfPrincipled');b.inputs['Transmission Weight'].default_value=1;b.inputs['IOR'].default_value=1.31;b.inputs['Base Color'].default_value=(.93,.98,1,1)
tc=N(nt,'ShaderNodeTexCoord');n1=N(nt,'ShaderNodeTexNoise');n1.inputs['Scale'].default_value=3.1;n1.inputs['Detail'].default_value=10;n1.inputs['Roughness'].default_value=.68;nt.links.new(tc.outputs['Object'],n1.inputs['Vector'])
sx=N(nt,'ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Object'],sx.inputs[0]);cb=N(nt,'ShaderNodeCombineXYZ');nt.links.new(sx.outputs['X'],cb.inputs['X']);nt.links.new(sx.outputs['Z'],cb.inputs['Z']);ln=N(nt,'ShaderNodeVectorMath',operation='LENGTH');nt.links.new(cb.outputs[0],ln.inputs[0])
rr=N(nt,'ShaderNodeMath',operation='MULTIPLY_ADD');rr.inputs[1].default_value=.9;nt.links.new(n1.outputs['Fac'],rr.inputs[0]);s2=N(nt,'ShaderNodeMath',operation='MULTIPLY_ADD');s2.inputs[1].default_value=.42;s2.inputs[2].default_value=-.50;nt.links.new(ln.outputs['Value'],s2.inputs[0]);nt.links.new(s2.outputs[0],rr.inputs[2])
r1=N(nt,'ShaderNodeMapRange');r1.inputs['From Min'].default_value=.32;r1.inputs['From Max'].default_value=.72;r1.inputs['To Min'].default_value=.015;r1.inputs['To Max'].default_value=.55;nt.links.new(rr.outputs[0],r1.inputs['Value']);nt.links.new(r1.outputs[0],b.inputs['Roughness'])
nt.links.new(b.outputs[0],o_.inputs[0]);front.data.materials.append(m5)
# ---- lights
def area(name,loc,target,size,e,col,sy=None):
    l=bpy.data.lights.new(name,'AREA');l.size=size;l.energy=e;l.color=col
    if sy: l.shape='RECTANGLE';l.size_y=sy
    o=link(bpy.data.objects.new(name,l));o.location=loc
    from mathutils import Vector
    d=Vector(target)-Vector(loc);o.rotation_euler=d.to_track_quat('-Z','Y').to_euler();o.lightgroup=group(name);o.visible_camera=False;return o
area('top',(-1.2,-2.6,3.4),(0,-.6,.3),.5,150,(.72,.9,1),2.6)
area('side',(3.2,-1.7,.6),(0,-.6,0),.35,95,(.45,.75,1),3)
area('sweepa',(-2.9,-2.0,-.6),(0,-.7,0),.25,80,(.85,.95,1),3)
area('sweepb',(-.9,-3.6,-2.4),(0,-.7,0),.25,80,(.85,.95,1),2.4)
# ---- camera
from mathutils import Vector
cam=bpy.data.cameras.new('c');co=link(bpy.data.objects.new('c',cam));sc.camera=co;cam.sensor_fit='VERTICAL' if H>W else 'HORIZONTAL';cam.sensor_width=24 if W==H else 36
SH={'wideh':((0,-6.6,-.10),(0,0,-.05),50,1.55,11),'side':((-3.1,-4.3,-.35),(.05,-.35,-.02),62,1.9,5),'wide':((0,-6.2,-.12),(0,0,-.06),58,1.55,11),'eye':((.325,-2.9,.33),(.325,-.42,.325),92,2.05,6),'fang':((-1.25,-2.9,-1.35),(-.03,-.45,-.30),74,2.0,6),'low':((.55,-3.9,-2.5),(.02,-.35,-.02),66,2.0,7)}
loc,tgt,lens,foc,fst=SH[shot];co.location=loc;co.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler();cam.lens=lens;cam.dof.use_dof=True;cam.dof.focus_distance=(Vector(tgt)-Vector(loc)).length-(.0 if shot=='eye' else .3);cam.dof.aperture_fstop=fst/4
# ---- output
vl.use_pass_z=True;vl.cycles.denoising_store_passes=True
im=sc.render.image_settings
try: im.media_type='MULTI_LAYER_IMAGE'
except Exception as e: print(e)
im.file_format='OPEN_EXR_MULTILAYER';im.color_depth='16';im.exr_codec='DWAA'
sc.render.filepath=D+'r/'+out+'.exr'
if __name__=='__main__': t0=time.time();bpy.ops.render.render(write_still=True);print('TIME',shot,W,H,spp,round(time.time()-t0,1))
