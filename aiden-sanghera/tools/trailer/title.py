"""Letters cut from ice, one light behind every letter. python title.py <key> <w> <h> <spp> <out>"""
import bpy, sys, math, random, time, numpy as np
from mathutils import Vector
import os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from paths import D,font_file,gpu
key,W,H,spp,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
LINES={'cold_v':['COLD','ER'],'cold_h':['COLDER'],'name_v':['AIDEN','SANGHERA'],'name_h':['AIDEN SANGHERA']}[key]
random.seed(11);bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.engine='CYCLES';c=sc.cycles
print('DEVICE',gpu(sc));c.samples=spp;c.use_adaptive_sampling=True;c.adaptive_threshold=.02;c.use_denoising=False
c.max_bounces=12;c.transmission_bounces=10;c.glossy_bounces=4;c.diffuse_bounces=1;c.transparent_max_bounces=8;c.caustics_reflective=False;c.caustics_refractive=False;c.sample_clamp_indirect=5
sc.render.resolution_x,sc.render.resolution_y=W,H;vl=sc.view_layers[0]
wd=bpy.data.worlds.new('w');sc.world=wd;wd.use_nodes=True;wd.node_tree.nodes['Background'].inputs[0].default_value=(.0025,.005,.009,1)
def link(o): sc.collection.objects.link(o);return o
def group(n):
    if n not in vl.lightgroups: vl.lightgroups.add(name=n)
    return n
def N(nt,t,**k):
    n=nt.nodes.new(t)
    for a,v in k.items(): setattr(n,a,v)
    return n
def mat(name): m=bpy.data.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear();return m,m.node_tree
# ---- ice
m,nt=mat('ice');o_=N(nt,'ShaderNodeOutputMaterial');b=N(nt,'ShaderNodeBsdfPrincipled');b.inputs['Transmission Weight'].default_value=1;b.inputs['IOR'].default_value=1.31;b.inputs['Base Color'].default_value=(.80,.93,1,1)
tc=N(nt,'ShaderNodeTexCoord');n1=N(nt,'ShaderNodeTexNoise');n1.inputs['Scale'].default_value=2.4;n1.inputs['Detail'].default_value=9;n1.inputs['Roughness'].default_value=.66;n1.inputs['Distortion'].default_value=.8;nt.links.new(tc.outputs['Object'],n1.inputs['Vector'])
r1=N(nt,'ShaderNodeMapRange');r1.inputs['From Min'].default_value=.47;r1.inputs['From Max'].default_value=.72;r1.inputs['To Min'].default_value=.05;r1.inputs['To Max'].default_value=.5;nt.links.new(n1.outputs['Fac'],r1.inputs['Value']);nt.links.new(r1.outputs[0],b.inputs['Roughness'])
n2=N(nt,'ShaderNodeTexNoise');n2.inputs['Scale'].default_value=5.5;n2.inputs['Detail'].default_value=6;nt.links.new(tc.outputs['Object'],n2.inputs['Vector']);bu=N(nt,'ShaderNodeBump');bu.inputs['Strength'].default_value=.5;bu.inputs['Distance'].default_value=.05;nt.links.new(n2.outputs['Fac'],bu.inputs['Height']);nt.links.new(bu.outputs[0],b.inputs['Normal'])
# snow lies on everything that points up
ge=N(nt,'ShaderNodeNewGeometry');sx=N(nt,'ShaderNodeSeparateXYZ');nt.links.new(ge.outputs['True Normal'],sx.inputs[0]);ad=N(nt,'ShaderNodeMath',operation='MULTIPLY_ADD');ad.inputs[1].default_value=.5;nt.links.new(n2.outputs['Fac'],ad.inputs[0]);nt.links.new(sx.outputs['Z'],ad.inputs[2]);r2=N(nt,'ShaderNodeMapRange');r2.inputs['From Min'].default_value=.98;r2.inputs['From Max'].default_value=1.2;r2.inputs['To Max'].default_value=.9;nt.links.new(ad.outputs[0],r2.inputs['Value'])
sn=N(nt,'ShaderNodeBsdfDiffuse');sn.inputs[0].default_value=(.85,.93,1,1);mx=N(nt,'ShaderNodeMixShader');nt.links.new(r2.outputs[0],mx.inputs[0]);fy=N(nt,'ShaderNodeMath',operation='MULTIPLY');fy.inputs[1].default_value=-1;nt.links.new(sx.outputs['Y'],fy.inputs[0]);fm=N(nt,'ShaderNodeMapRange');fm.inputs['From Min'].default_value=.80;fm.inputs['From Max'].default_value=.99;fm.inputs['To Max'].default_value=.62;nt.links.new(fy.outputs[0],fm.inputs['Value'])
fn=N(nt,'ShaderNodeMapRange');fn.inputs['From Min'].default_value=.36;fn.inputs['From Max'].default_value=.62;fn.inputs['To Min'].default_value=.35;nt.links.new(n1.outputs['Fac'],fn.inputs['Value']);fmu=N(nt,'ShaderNodeMath',operation='MULTIPLY');nt.links.new(fm.outputs[0],fmu.inputs[0]);nt.links.new(fn.outputs[0],fmu.inputs[1])
tl=N(nt,'ShaderNodeBsdfTranslucent');tl.inputs[0].default_value=(.75,.92,1,1);fr=N(nt,'ShaderNodeMixShader');fr.inputs[0].default_value=.62;fd=N(nt,'ShaderNodeBsdfDiffuse');fd.inputs[0].default_value=(.75,.9,1,1);nt.links.new(fd.outputs[0],fr.inputs[1]);nt.links.new(tl.outputs[0],fr.inputs[2])
ic=N(nt,'ShaderNodeMixShader');nt.links.new(fmu.outputs[0],ic.inputs[0]);nt.links.new(b.outputs[0],ic.inputs[1]);nt.links.new(fr.outputs[0],ic.inputs[2])
nt.links.new(ic.outputs[0],mx.inputs[1]);nt.links.new(sn.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],o_.inputs[0])
# fracture veil inside
m4,nt=mat('veil');o_=N(nt,'ShaderNodeOutputMaterial');tr=N(nt,'ShaderNodeBsdfTransparent');tl=N(nt,'ShaderNodeBsdfTranslucent');tl.inputs[0].default_value=(.8,.94,1,1);tc=N(nt,'ShaderNodeTexCoord');n1=N(nt,'ShaderNodeTexNoise');n1.inputs['Scale'].default_value=1.9;n1.inputs['Detail'].default_value=10;n1.inputs['Roughness'].default_value=.7;n1.inputs['Distortion'].default_value=1.5;nt.links.new(tc.outputs['Object'],n1.inputs['Vector']);r1=N(nt,'ShaderNodeMapRange');r1.inputs['From Min'].default_value=.52;r1.inputs['From Max'].default_value=.72;r1.inputs['To Max'].default_value=.55;nt.links.new(n1.outputs['Fac'],r1.inputs['Value']);mx=N(nt,'ShaderNodeMixShader');nt.links.new(r1.outputs[0],mx.inputs[0]);nt.links.new(tr.outputs[0],mx.inputs[1]);nt.links.new(tl.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],o_.inputs[0])
font=bpy.data.fonts.load(font_file('cc',2003))
def area(name,loc,target,size,e,col,sy=None,cam=False):
    l=bpy.data.lights.new(name,'AREA');l.size=size;l.energy=e;l.color=col
    if sy: l.shape='RECTANGLE';l.size_y=sy
    o=link(bpy.data.objects.new(name,l));o.location=loc;o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.lightgroup=group(name);o.visible_camera=cam;return o
clouds=bpy.data.textures.new('cl','CLOUDS');clouds.noise_scale=.34;clouds.noise_depth=3
vor=bpy.data.textures.new('vo','VORONOI');vor.noise_scale=.30;vor.distance_metric='DISTANCE'
def hew(o,q):
    a=o.modifiers.new('r','REMESH');a.mode='VOXEL';a.voxel_size=.017*q
    a=o.modifiers.new('v','DISPLACE');a.texture=vor;a.strength=.020*q;a.mid_level=.35;a.texture_coords='GLOBAL'
    a=o.modifiers.new('d','DISPLACE');a.texture=clouds;a.strength=.018*q;a.mid_level=.5;a.texture_coords='GLOBAL'
    a=o.modifiers.new('n','WEIGHTED_NORMAL')
# ---- letters, laid out by hand so every one is its own block
from fontTools.ttLib import TTFont
tt=TTFont(font_file('cc',2003));gs=tt.getGlyphSet();cm=tt.getBestCmap();upm=tt['head'].unitsPerEm;cap=tt['OS/2'].sCapHeight/upm
size=1/cap;lead=1.16;letters=[];y0=(len(LINES)-1)*lead
widths=[sum(gs[cm[ord(ch)]].width for ch in L)/upm*size for L in LINES];full=max(widths)
k=0
for li,L in enumerate(LINES):
    fs=size
    if key=='name_v': fs=size*full/widths[li]                       # both lines equally wide
    x=-full/2;base=y0-li*lead if key!='name_v' else None
    if key=='name_v': base=0 if li==1 else fs*0+1.16
    for ch in L:
        adv=gs[cm[ord(ch)]].width/upm*fs
        if ch!=' ':
            cu=bpy.data.curves.new(ch,'FONT');cu.body=ch;cu.font=font;cu.size=fs;cu.extrude=.17*fs/size;cu.bevel_depth=.022;cu.bevel_resolution=1;cu.offset=-.020;cu.fill_mode='BOTH';cu.resolution_u=10
            o=link(bpy.data.objects.new(ch,cu));o.rotation_euler=(math.pi/2,0,0);o.location=(x,0,base);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(o.evaluated_get(dg));mw=o.matrix_world.copy();bpy.data.objects.remove(o);o=link(bpy.data.objects.new(ch,me));o.matrix_world=mw;me.materials.clear();me.materials.append(m);hew(o,fs/size)
            h=cap*fs;letters.append((ch,x+adv/2,base+h/2,adv,h));g=f'L{k:02d}'
            # behind every letter: its own light, big enough to fill it
            a=area(g,(x+adv/2+.12,1.5,base+h*1.05),(x+adv/2,0,base+h*.40),adv*.80,60*fs/size,(.50,.82,1),h*.45)
            if not (key.startswith('cold') and ch=='O'): bpy.ops.mesh.primitive_grid_add(x_subdivisions=2,y_subdivisions=2,size=1,location=(x+adv/2,random.uniform(-.05,.08),base+h/2),rotation=(math.pi/2+random.uniform(-.25,.25),random.uniform(-.3,.3),random.uniform(-.2,.2)));v=bpy.context.object;v.scale=(adv*.8,h*.86,1);v.data.materials.append(m4)
            k+=1
        x+=adv
top=max(z+h/2 for _,_,z,_,h in letters)
# ---- floor: black ice with snow blown over it
m5,nt=mat('floor');o_=N(nt,'ShaderNodeOutputMaterial');b=N(nt,'ShaderNodeBsdfPrincipled');b.inputs['Base Color'].default_value=(.004,.008,.013,1);tc=N(nt,'ShaderNodeTexCoord');n1=N(nt,'ShaderNodeTexNoise');n1.inputs['Scale'].default_value=1.1;n1.inputs['Detail'].default_value=9;n1.inputs['Roughness'].default_value=.62;nt.links.new(tc.outputs['Object'],n1.inputs['Vector']);r1=N(nt,'ShaderNodeMapRange');r1.inputs['From Min'].default_value=.35;r1.inputs['From Max'].default_value=.68;r1.inputs['To Min'].default_value=.05;r1.inputs['To Max'].default_value=.5;nt.links.new(n1.outputs['Fac'],r1.inputs['Value']);nt.links.new(r1.outputs[0],b.inputs['Roughness']);bu=N(nt,'ShaderNodeBump');bu.inputs['Strength'].default_value=.12;bu.inputs['Distance'].default_value=.05;nt.links.new(n1.outputs['Fac'],bu.inputs['Height']);nt.links.new(bu.outputs[0],b.inputs['Normal'])
df=N(nt,'ShaderNodeBsdfDiffuse');df.inputs[0].default_value=(.7,.82,.92,1);r2=N(nt,'ShaderNodeMapRange');r2.inputs['From Min'].default_value=.56;r2.inputs['From Max'].default_value=.74;r2.inputs['To Max'].default_value=.55;nt.links.new(n1.outputs['Fac'],r2.inputs['Value']);mx=N(nt,'ShaderNodeMixShader');nt.links.new(r2.outputs[0],mx.inputs[0]);nt.links.new(b.outputs[0],mx.inputs[1]);nt.links.new(df.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],o_.inputs[0])
bpy.ops.mesh.primitive_plane_add(size=60,location=(0,0,-.035));bpy.context.object.data.materials.append(m5)
# ---- lights in front
area('rim',(-full*.35,1.6,top+2.4),(0,0,top*.5),full*.9,120,(.62,.86,1),.5)
area('key',(full*.55,-3.2,top+1.5),(0,0,top*.4),1.2,60,(.85,.95,1),2)
area('ember',(-full*.52,-1.5,.35),(0,0,top*.35),.5,46,(1,.24,.05),.7)
area('sweepl',(-full*.55,-2.4,top*.7),(-full*.1,0,top*.45),.18,55,(.9,.97,1),3)
area('sweepr',(full*.55,-2.4,top*.7),(full*.1,0,top*.45),.18,55,(.9,.97,1),3)
# ---- the tiger: behind his name, or one eye waiting far behind the O
COLD=key.startswith('cold')
if 1:
    z=np.load(D+'tiger.npz');V=z['V'];T=z['T'];PIT=0. if COLD else math.radians(21 if H>W else 9);CP,SP=math.cos(PIT),math.sin(PIT);K=(full/1700*1.0 if H>W else full/1700*.40);oz=(top*1.02 if H>W else top*.35);oy=2.6 if H>W else 2.4;ox=0.
    if COLD: K=1/200;OX,OZ=next((x,z_) for ch,x,z_,w,h in letters if ch=='O');oy=9.4;ox=OX-(866-1140)*K;oz=OZ-(750+1200-881)*K
    def rot(x,y,d): u=1200-y;v=d-200;return x-1140,(u*CP-v*SP),(u*SP+v*CP)      # he looks down at us
    def Q(x,y,d=0): a,b_,c_=rot(x,y,d);return (ox+a*K,oy-(c_+200)*K,oz+(750+b_)*K)
    a_,b2,c2=rot(V[:,0],V[:,1],V[:,2]);co_=np.stack([ox+a_*K,oy-(c2+200)*K,oz+(750+b2)*K],1);me=bpy.data.meshes.new('t');me.from_pydata(co_.tolist(),[],T.tolist());me.polygons.foreach_set('use_smooth',np.ones(len(T),bool));tg=link(bpy.data.objects.new('t',me))
    mi,nt=mat('ink');o_=N(nt,'ShaderNodeOutputMaterial');b=N(nt,'ShaderNodeBsdfPrincipled');b.inputs['Base Color'].default_value=(.006,.006,.009,1);b.inputs['Roughness'].default_value=.28;b.inputs['Coat Weight'].default_value=.6;b.inputs['Coat Roughness'].default_value=.08;nt.links.new(b.outputs[0],o_.inputs[0]);me.materials.append(mi)
    me_,nt=mat('iris');o_=N(nt,'ShaderNodeOutputMaterial');em=N(nt,'ShaderNodeEmission');tc=N(nt,'ShaderNodeTexCoord');ln=N(nt,'ShaderNodeVectorMath',operation='LENGTH');nt.links.new(tc.outputs['Object'],ln.inputs[0]);cr=N(nt,'ShaderNodeValToRGB');e=cr.color_ramp.elements;e[0].position=.30;e[0].color=(0,0,0,1);e[1].position=.37;e[1].color=(1,.50,.12,1)
    for p_,c_ in ((.55,(1,.26,.035,1)),(.80,(1,.085,.012,1)),(.93,(.30,.012,.002,1)),(1.0,(.02,.0,.0,1))): q=e.new(p_);q.color=c_
    nt.links.new(ln.outputs['Value'],cr.inputs[0]);nt.links.new(cr.outputs[0],em.inputs[0]);em.inputs[1].default_value=3;nt.links.new(em.outputs[0],o_.inputs[0])
    for x,y,r,side in ((866,881,47,1),(1468,879,54,-1)):
        n=96;a=np.linspace(0,2*np.pi,n,endpoint=False);u,w_=np.cos(a),np.sin(a);w_=np.minimum(w_,.50-.42*u*side)
        me=bpy.data.meshes.new('i');me.from_pydata([(0,0,0)]+[(p,0,q) for p,q in zip(u,w_)],[],[(0,1+i,1+(i+1)%n) for i in range(n)]);o=link(bpy.data.objects.new('i',me));o.location=Q(x,y,412);o.scale=(r*1.1*K,)*3;o.rotation_euler=(PIT,0,0);me.materials.append(me_);o.lightgroup=group('iris')
        l=bpy.data.lights.new('el','POINT');l.energy=420*K*K*1e6/9;l.color=(1,.23,.05);l.shadow_soft_size=50*K;o=link(bpy.data.objects.new('el',l));o.location=Q(x,y,600);o.lightgroup=group('glow');o.visible_camera=False
    if COLD:
        l=bpy.data.lights.new('og','POINT');l.energy=150;l.color=(1,.25,.05);l.shadow_soft_size=.10;o=link(bpy.data.objects.new('og',l));o.location=(OX,.95,OZ-.05);o.lightgroup=group('og');o.visible_camera=False
    else: area('tig',(0,oy+3.5,oz+1900*K),Q(1140,1100),full*.7,520*K*K*1e6/9*.6,(.55,.82,1),1.0)
    if not COLD: area('tigl',(-full*.9,oy-1.5,oz+1300*K),Q(1000,1100),1.0,260*K*K*1e6/9*.6,(.55,.82,1),2.5)
# ---- camera
cam=bpy.data.cameras.new('c');co=link(bpy.data.objects.new('c',cam));sc.camera=co;cam.sensor_fit='HORIZONTAL';cam.sensor_width=36
fill={'cold_v':.84,'cold_h':.80,'name_v':.84,'name_h':.84}[key];cam.lens=34 if H>W else 40;dist=full/fill*cam.lens/36
co.location=(0,-dist,.30*top);look={'cold_v':.62,'cold_h':.62,'name_v':1.62,'name_h':.95}[key]*top
co.rotation_euler=(Vector((0,0,look))-co.location).to_track_quat('-Z','Y').to_euler();cam.dof.use_dof=True;cam.dof.focus_distance=dist-.25;cam.dof.aperture_fstop=.6
vl.use_pass_z=True;vl.cycles.denoising_store_passes=True
im=sc.render.image_settings;im.media_type='MULTI_LAYER_IMAGE';im.file_format='OPEN_EXR_MULTILAYER';im.color_depth='16';im.exr_codec='DWAA'
sc.render.filepath=D+'r/'+out+'.exr'
# for the camera moves
GEO=dict(full=full,top=top,dist=dist,half=18/cam.lens*H/W,look=look,O=[OX,0,OZ] if COLD else None,eye=list(Q(866,881,412)),eyer=47*1.1*K);GEO['half1']=.50 if H>W else .25;GEO['eyed']=GEO['eyer']/((.17 if H>W else .30)*GEO['half1']);GEO['letters']=letters
# where the letters land in the picture (0..1), for the edit
from bpy_extras.object_utils import world_to_camera_view as wc
bpy.context.view_layer.update();import json
json.dump([dict(ch=ch,x=wc(sc,co,Vector((x,-.2,z)))[0],y=1-wc(sc,co,Vector((x,-.2,z)))[1],w=wc(sc,co,Vector((x+w/2,-.2,z)))[0]-wc(sc,co,Vector((x-w/2,-.2,z)))[0]) for ch,x,z,w,h in letters],open(D+'r/'+out+'.json','w'))
if __name__=='__main__': t0=time.time();bpy.ops.render.render(write_still=True);print('TIME',key,W,H,spp,round(time.time()-t0,1))
