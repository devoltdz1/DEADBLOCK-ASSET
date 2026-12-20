import bpy, math, os, random, json
import numpy as np
from mathutils import Vector, Quaternion
from math import pi
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'))
random.seed(48)
rng=np.random.default_rng(48)
bpy.ops.wm.read_factory_settings(use_empty=True)
M={}
def tex(name, color, kind):
    n=256
    y,x=np.mgrid[:n,:n]/n
    coarse=np.zeros((n,n))
    for i in (3,7,13,29):
        raw=rng.normal(0,1,(n,n)); fy,fx=np.meshgrid(np.fft.fftfreq(n),np.fft.fftfreq(n),indexing='ij'); filt=np.exp(-(fx*fx+fy*fy)/(2*(i/n)**2)); smooth=np.fft.ifft2(np.fft.fft2(raw)*filt).real; coarse += smooth/(smooth.std()+1e-8) * (.25 if i<10 else .13)
    noise=rng.normal(0,.025,(n,n))
    v=coarse*.095+noise*.72
    if kind=='wood':
        v+=.08*np.sin(160*y+8*np.sin(9*x))+ .035*np.sin(460*y+15*np.sin(13*x))
    if kind=='concrete':
        v+= rng.random((n,n))*.07-.035
    if kind=='rubber':
        v*=.45
    if kind=='cloth':
        v*=.60; v+=.009*(np.sin(x*2*pi*80)+np.sin(y*2*pi*80))
    rgb=np.clip(np.array(color)[None,None,:]+v[:,:,None],0,1)
    if kind in ('paint','metal'):
        rust=(coarse + rng.normal(0,.13,(n,n)))>.73
        rgb[rust]=np.clip(np.array([.34,.14,.055])+noise[rust,None],0,1)
        scratch=(np.sin(2*pi*37*x+5*np.sin(y*13))>.997)&(coarse>.05)
        rgb[scratch]=np.clip(rgb[scratch]+.19,0,1)
    im=bpy.data.images.new(name+' albedo',width=n,height=n,alpha=False)
    rgba=np.dstack([rgb,np.ones((n,n))]).astype('float32')
    im.pixels.foreach_set(rgba.ravel()); im.pack()
    return im
def mat(name,c,metal=0,rough=.75,kind='concrete'):
    m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
    nt=m.node_tree; bs=nt.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*c,1);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
    t=nt.nodes.new('ShaderNodeTexImage');t.image=tex(name,c,kind);nt.links.new(t.outputs['Color'],bs.inputs['Base Color'])
    M[name]=m;return m
for args in [
 ('Concrete',(.45,.43,.39),0,.91,'concrete'),('Mortar',(.25,.25,.23),0,.96,'concrete'),('Brick',(.40,.20,.13),0,.9,'concrete'),('Steel',(.23,.25,.24),.75,.54,'metal'),('Rust',(.30,.13,.06),.42,.83,'metal'),('Olive paint',(.29,.32,.22),.35,.69,'paint'),('Red paint',(.43,.14,.09),.35,.72,'paint'),('Cream paint',(.60,.55,.42),.12,.8,'paint'),('Wood',(.35,.23,.14),0,.89,'wood'),('Dark wood',(.19,.13,.085),0,.86,'wood'),('Rubber',(.055,.056,.052),0,.86,'rubber'),('Gunmetal',(.12,.14,.145),.76,.46,'metal'),('Polymer',(.085,.09,.085),0,.72,'rubber'),('Canvas',(.28,.29,.23),0,.97,'cloth'),('Skin',(.42,.43,.34),0,.85,'cloth'),('Wound',(.26,.075,.045),0,.83,'cloth'),('Denim',(.17,.21,.23),0,.91,'cloth'),('Bone',(.61,.57,.42),0,.76,'concrete'),('Glass',(.065,.10,.11),.20,.20,'rubber'),('Yellow',(.69,.49,.12),.15,.74,'paint'),('White',(.69,.67,.60),0,.8,'concrete'),('Black',(.025,.027,.023),0,.8,'rubber')]:mat(*args)
def clear():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def assign(o,m):
    o.data.materials.append(M[m]);return o
def bevel(o,w=.015,s=2):
    if w:
        mod=o.modifiers.new('Worn edges','BEVEL');mod.width=w;mod.segments=s
        mod=o.modifiers.new('Face normals','WEIGHTED_NORMAL');mod.keep_sharp=True
    return o
def box(name,loc,dim,m,b=.012,rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object;o.name=name;o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if rot:o.rotation_euler=rot
    assign(o,m);return bevel(o,b)
def cyl(name,loc,r,depth,m,rot=None,vertices=20,b=.006,r2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices,radius1=r,radius2=r if r2 is None else r2,depth=depth,location=loc)
    o=bpy.context.object;o.name=name
    if rot:o.rotation_euler=rot
    assign(o,m)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)<5
    return bevel(o,b,1)
def rod(name,a,b,r,m,r2=None,vertices=12):
    a,b=Vector(a),Vector(b);o=cyl(name,(a+b)/2,r,(b-a).length,m,vertices=vertices,r2=r2)
    o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
def sphere(name,loc,dim,m,seg=16,rings=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=rings,location=loc)
    o=bpy.context.object;o.name=name;o.scale=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);assign(o,m)
    for p in o.data.polygons:p.use_smooth=True
    return o
def torus(name,loc,major,minor,m,rot=None):
    bpy.ops.mesh.primitive_torus_add(major_segments=24,minor_segments=8,location=loc,major_radius=major,minor_radius=minor)
    o=bpy.context.object;o.name=name;assign(o,m)
    if rot:o.rotation_euler=rot
    for p in o.data.polygons:p.use_smooth=True
    return o
def polygon(name,pts,depth,m):
    # points in x,z, extrusion along y
    n=len(pts);vs=[(x,y,z) for y in (-depth/2,depth/2) for x,z in pts]
    fs=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
    o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);assign(o,m)
    bpy.ops.object.select_all(action='DESELECT');bpy.context.view_layer.objects.active=o;o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.uv.smart_project(island_margin=.03);bpy.ops.object.mode_set(mode='OBJECT');o.select_set(False)
    return bevel(o,.008)
def bolts(x,y,z,m='Steel'):
    return cyl('Fastener',(x,y,z),.018,.025,m,(pi/2,0,0),6,.002)
def export(rel,desc,combine=True):
    if combine:
        # Apply modifiers, consolidate per material: bounded draw calls.
        groups={}
        for o in list(bpy.context.scene.objects):
            if o.type!='MESH':continue
            bpy.context.view_layer.objects.active=o
            for mod in list(o.modifiers):
                try:bpy.ops.object.modifier_apply(modifier=mod.name)
                except:pass
            key=o.data.materials[0].name
            groups.setdefault(key,[]).append(o)
        for name,objs in groups.items():
            bpy.ops.object.select_all(action='DESELECT')
            for o in objs:o.select_set(True)
            bpy.context.view_layer.objects.active=objs[0]
            if len(objs)>1:bpy.ops.object.join()
            objs[0].name=name
    path=os.path.join(ROOT,'models',rel+'.glb')
    bpy.ops.export_scene.gltf(filepath=path,export_format='GLB',export_yup=True,export_animations=True,export_apply=False)
    manifest.append({'file':'models/'+rel+'.glb','label':rel.split('/')[-1].replace('_',' ').title(),'description':desc})
    print('ASSET',rel,flush=True)
    clear()
manifest=[]
# Modular architecture, all bottom at z=0, wall length x and thickness y
def wall(opening=None):
    if opening=='door':
        box('Left jamb',(-1.2,0,1.5),(1.6,.28,3),'Concrete');box('Right jamb',(1.2,0,1.5),(1.6,.28,3),'Concrete');box('Lintel',(0,0,2.65),(.8,.28,.7),'Concrete')
    elif opening=='window':
        box('Left pier',(-1.35,0,1.5),(1.3,.28,3),'Concrete');box('Right pier',(1.35,0,1.5),(1.3,.28,3),'Concrete');box('Sill',(0,0,.5),(1.4,.28,1),'Concrete');box('Header',(0,0,2.65),(1.4,.28,.7),'Concrete')
        for x in [-.68,.68,0]:box('Window frame',(x,0,1.65),(.045,.16,1.3),'Rust')
        for z in [1.02,2.3,1.65]:box('Window frame',(0,0,z),(1.4,.16,.045),'Steel')
    else:box('Wall',(0,0,1.5),(4,.28,3),'Concrete')
    for x in (-1.92,1.92):
        box('Structural pilaster',(x,0,1.5),(.16,.43,3),'Mortar')
    for z in (.10,2.92):
        if opening=='door' and z<1:
            for x in (-1.2,1.2):box('Skirting',(x,-.155,z),(1.6,.045,.12),'Mortar')
        else:box('Cap',(0,0,z),(4,.39,.13),'Mortar')
    for x in (-1.75,-1.48,1.48,1.75):
        for z in (.45,.57,.69):
            if random.random()<.75:box('Exposed brick',(x+random.uniform(-.04,.04),-.147,z),(.24,.018,.105),'Brick',.005)
    for x in (-1.85,1.85):
        for z in (.35,1.2,2.2,2.75):bolts(x,-.225,z)
for o in [None,'door','window']:
    wall(o);export('architecture/wall_'+(o or 'solid'),'4 m wide × 3 m high concrete bay; '+('open '+o+' aperture' if o else 'solid wall')+'.')
# rolling shutter opening building module
box('Concrete threshold',(0,0,.07),(3.6,.48,.14),'Concrete')
for x in (-1.68,1.68):box('Steel column',(x,0,1.55),(.21,.36,3.1),'Steel')
box('Header',(0,0,3.07),(3.6,.53,.24),'Concrete')
for z in np.arange(1.65,2.96,.11):box('Shutter slat',(0,0,float(z)),(3.12,.09,.1),'Olive paint',.007)
for x in (-1.57,1.57):box('Guide rail',(x,0,1.55),(.07,.16,2.9),'Rust')
export('architecture/roller_shutter','3.6 m industrial shutter bay with walkable opening below.')
# Road concrete barrier
polygon('Jersey barrier',[(-1.45,0),(1.45,0),(1.45,.16),(1.25,.82),(-1.25,.82),(-1.45,.16)],.61,'Concrete')
for x in [-.95,0,.95]:
    box('Old hazard marking',(x,-.309,.42),(.20,.013,.51),'Yellow',.002,rot=(0,.28,0))
for x in [-1,1]:torus('Lifting eye',(x,0,.82),.06,.012,'Rust',(pi/2,0,0))
export('props/concrete_barrier','2.9 m traffic barrier with weathered hazard stripes.')
# barricade
for x in [-.8,.8]:
    box('Foot',(x,0,.08),(.19,.85,.16),'Wood')
    box('Upright',(x,0,.77),(.14,.15,1.45),'Dark wood',rot=(0,.1 if x<0 else -.1,0))
for i,z in enumerate((.38,.65,.93,1.19)):
    box('Board',(0,-.115,z),(2.05,.12,.22),'Wood',rot=(0,random.uniform(-.045,.045),0))
    for x in (-.79,.79):bolts(x,-.19,z,'Rust')
rod('Brace',(-.83,.13,.2),(.83,.13,1.23),.043,'Dark wood')
export('props/timber_barricade','2 m temporary nailed timber barricade.')
# crate
box('Crate',(0,0,.34),(.91,.66,.67),'Dark wood')
for y in [-.34,.34]:
    for z in [.12,.32,.52]:box('Face plank',(0,y,z),(.91,.045,.18),'Wood')
for x in [-.46,.46]:
    for z in [.12,.32,.52]:box('End plank',(x,0,z),(.04,.66,.18),'Wood')
for x in [-.32,.32]:
    for y in [-.35,.35]:
        box('Corner strap',(x,y,.34),(.10,.045,.68),'Steel')
        for z in [.1,.58]:bolts(x,y+(-.027 if y<0 else .027),z,'Rust')
for i in range(5):box('Lid plank',(0,-.27+i*.135,.69),(.92,.127,.052),'Wood')
export('props/supply_crate','Stackable wood supply crate with metal reinforcing straps.')
# drum
cyl('Drum',(0,0,.44),.295,.85,'Red paint',vertices=32)
for z in (.06,.31,.56,.84):torus('Rolled rib',(0,0,z),.29,.016,'Rust')
cyl('Lid',(0,0,.868),.278,.025,'Steel',vertices=32)
for x,r in ((.10,.043),(-.11,.023)):cyl('Bung',(x,0,.889),r,.018,'Rust',vertices=12)
box('Faded label',(0,-.294,.44),(.17,.006,.18),'Cream paint',.001)
export('props/fuel_drum','0.9 m rusted steel fuel drum.')
# generator cage
box('Base',(0,0,.13),(.88,.55,.12),'Steel')
box('Engine',(0,.02,.37),(.46,.36,.34),'Gunmetal',.04)
box('Tank',(0,0,.65),(.72,.43,.17),'Olive paint',.035)
cyl('Filler cap',(.21,0,.75),.065,.04,'Black',vertices=16)
for x in [-.43,.43]:
    for y in [-.29,.29]:rod('Cage stanchion',(x,y,.09),(x,y,.79),.026,'Steel')
for z in [.09,.79]:
    for y in [-.29,.29]:rod('Cage rail',(-.43,y,z),(.43,y,z),.026,'Steel')
    for x in [-.43,.43]:rod('Cage rail',(x,-.29,z),(x,.29,z),.026,'Steel')
box('Control panel',(0,-.22,.42),(.55,.08,.23),'Black')
for x in [-.18,.0,.18]:
    cyl('Socket',(x,-.269,.43),.048,.025,'Rubber',(pi/2,0,0),16)
for z in np.arange(.25,.54,.04):box('Cooling fin',(.27,.04,float(z)),(.20,.34,.015),'Steel',.002)
for x in [-.40,.40]:box('Foot',(x,0,.045),(.12,.47,.09),'Rubber')
export('props/portable_generator','Portable fuel generator with protective steel cage.')
# wreck car stylized detail
box('Body',(0,0,.63),(4.2,1.76,.51),'Olive paint',.13)
box('Hood',(1.38,0,.96),(1.31,1.65,.18),'Rust',.06)
box('Rear deck',(-1.52,0,.96),(.93,1.65,.18),'Olive paint',.05)
polygon('Cabin profile',[(-1.17,1.0),(-.68,1.62),(.55,1.62),(1.08,1.0)],1.51,'Glass')
box('Roof',(-.05,0,1.64),(1.32,1.54,.12),'Olive paint',.06)
for side in [-1,1]:
    for x in [-.85,.03,.79]:rod('Pillar',(x,side*.77,1.0),(x*.65,side*.71,1.64),.047,'Olive paint')
    for x in [-.54,.40]:
        box('Door',(x,side*.885,.88),(.86,.06,.44),'Olive paint',.035)
        box('Handle',(x-.22,side*.928,1.02),(.16,.04,.045),'Steel')
    for x in [-1.35,1.35]:
        cyl('Tire',(x,side*.88,.37),.37,.26,'Rubber',(pi/2,0,0),28,.03)
        cyl('Rim',(x,side*1.022,.37),.22,.035,'Steel',(pi/2,0,0),16)
        for a in range(5):
            t=a*2*pi/5;cyl('Lug',(x+.095*math.cos(t),side*1.05,.37+.095*math.sin(t)),.025,.02,'Rust',(pi/2,0,0),6)
for x in [-2.12,2.12]:
    box('Bumper',(x,0,.55),(.15,1.8,.22),'Gunmetal',.04)
    for y in [-.64,.64]:box('Light',(x,y,.86),(.045,.36,.14),'Cream paint' if x>0 else 'Red paint',.02)
box('Grille',(2.126,0,.81),(.055,.78,.20),'Black')
for y in np.arange(-.33,.34,.085):box('Grille rib',(2.16,float(y),.81),(.025,.013,.18),'Steel',.002)
export('props/abandoned_sedan','Original weathered sedan exterior; simplified cabin and opaque windows.')
# street lamp
box('Base',(0,0,.08),(.5,.5,.16),'Concrete')
cyl('Pole',(0,0,2.43),.075,4.7,'Steel',r2=.045)
rod('Lamp arm',(0,0,4.75),(.77,0,5.12),.045,'Steel')
box('Lamp head',(.97,0,5.12),(.51,.26,.14),'Steel',.035)
box('Lens',(.97,0,5.043),(.40,.19,.035),'Cream paint',.015)
export('props/street_lamp','5.2 m industrial street lamp; lens is decorative, add a runtime light.')
# weapons: original fictional external appearance, visual props only
# x is long axis, front +x. Blender Y=width, Z=up.
def rail(x0,x1,z):
    box('Rail',((x0+x1)/2,0,z),(x1-x0,.038,.024),'Gunmetal',.003)
    for x in np.arange(x0+.01,x1,.034):box('Rail lug',(float(x),0,z+.018),(.019,.047,.012),'Gunmetal',.002)
def guard(x,z,span=.09):
    for a,b in [((x-span/2,0,z),(x-span/2,0,z-.06)),((x-span/2,0,z-.06),(x+span/2,0,z-.06)),((x+span/2,0,z-.06),(x+span/2,0,z))]:
        rod('Trigger guard',a,b,.008,'Gunmetal',vertices=8)
    rod('Trigger silhouette',(x,0,z),(x+.01,0,z-.034),.006,'Gunmetal',vertices=8)
def weapon_base():
    box('Receiver',(-.02,0,.19),(.29,.065,.10),'Gunmetal',.012)
    box('Upper receiver',(-.01,0,.25),(.33,.069,.047),'Steel',.006)
    polygon('Grip',[(-.12,.16),(-.055,.155),(-.085,.025),(-.155,.025)],.052,'Polymer')
    guard(.015,.16)
    for y in [-.035,.035]:
        for x in [-.11,.04,.11]:cyl('Receiver fastener',(x,y,.22),.007,.008,'Steel',(pi/2,0,0),8,.001)
# fictional carbine
weapon_base()
box('Handguard',(.255,0,.235),(.26,.075,.085),'Olive paint',.014)
for x in np.arange(.16,.36,.04):
    for y in [-.04,.04]:box('Vent insert',(float(x),y,.235),(.023,.008,.020),'Black',.003)
rod('Barrel exterior',(.35,0,.245),(.54,0,.245),.014,'Gunmetal')
cyl('Muzzle prop',(.55,0,.245),.025,.05,'Gunmetal',(0,pi/2,0),16)
polygon('Stock',[(-.46,.24),(-.18,.22),(-.18,.17),(-.36,.10),(-.46,.10)],.055,'Polymer')
box('Butt pad',(-.47,0,.17),(.028,.07,.17),'Rubber',.008)
polygon('Magazine silhouette',[(.045,.16),(.115,.16),(.15,.02),(.13,-.02),(.065,-.005)],.05,'Steel')
rail(-.15,.36,.285)
for x in [-.11,.31]:box('Iron sight',(x,0,.33),(.035,.045,.05),'Gunmetal',.004)
export('weapons/scavenger_carbine','Fictional visual-only carbine prop; front +X, no mechanical internals.')
# shotgun
weapon_base()
polygon('Wood stock',[(-.50,.21),(-.17,.20),(-.17,.16),(-.34,.085),(-.50,.08)],.067,'Wood')
rod('Upper tube',(.12,0,.25),(.57,0,.25),.019,'Gunmetal')
rod('Lower tube',(.12,0,.195),(.49,0,.195),.018,'Steel')
box('Foregrip',(.30,0,.19),(.20,.077,.077),'Dark wood',.014)
for x in np.arange(.225,.39,.023):box('Grip ribs',(float(x),0,.15),(.009,.078,.012),'Rubber',.002)
box('Butt pad',(-.51,0,.145),(.025,.07,.15),'Rubber',.006)
cyl('Front bead',(.535,0,.274),.007,.01,'Cream paint',vertices=8)
export('weapons/warden_shotgun','Fictional long gun exterior with timber stock; visual-only.')
# pistol
box('Slide',(0,0,.16),(.225,.037,.056),'Gunmetal',.008)
box('Frame',(-.01,0,.122),(.19,.035,.033),'Polymer',.005)
polygon('Grip',[(-.08,.12),(-.026,.12),(-.04,.015),(-.105,.015)],.042,'Polymer')
guard(.015,.105,.078)
for x in np.arange(-.09,-.035,.012):
    for y in [-.020,.020]:box('Slide serration',(float(x),y,.16),(.006,.005,.038),'Steel',.001)
box('Front sight',(.083,0,.194),(.014,.014,.012),'Gunmetal',.002)
box('Rear sight',(-.085,0,.194),(.014,.028,.012),'Gunmetal',.002)
export('weapons/sidearm','Fictional handgun external mesh; visual-only.')
# articulated humanoid: rigid-weighted mesh sections on a real armature.
# front is -Y; origin ground, height ~1.78m
arm=bpy.data.armatures.new('Infected skeleton'); rig=bpy.data.objects.new('Infected rig',arm);bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
bones={}
def bone(n,h,t,p=None):
    b=arm.edit_bones.new(n);b.head=h;b.tail=t
    if p:b.parent=arm.edit_bones[p]
    bones[n]=(h,t)
bone('hips',(0,0,.86),(0,0,1.02))
bone('spine',(0,0,1.02),(0,-.02,1.43),'hips')
bone('head',(0,-.02,1.43),(0,-.05,1.75),'spine')
for s,sign in [('L',1),('R',-1)]:
    bone('upper_arm.'+s,(sign*.19,-.02,1.42),(sign*.34,-.01,1.15),'spine')
    bone('forearm.'+s,(sign*.34,-.01,1.15),(sign*.39,-.08,.91),'upper_arm.'+s)
    bone('hand.'+s,(sign*.39,-.08,.91),(sign*.40,-.12,.78),'forearm.'+s)
    bone('thigh.'+s,(sign*.10,0,.92),(sign*.12,.005,.52),'hips')
    bone('shin.'+s,(sign*.12,.005,.52),(sign*.13,-.02,.13),'thigh.'+s)
    bone('foot.'+s,(sign*.13,-.02,.13),(sign*.13,-.20,.07),'shin.'+s)
bpy.ops.object.mode_set(mode='OBJECT')
pieces=[]
def skin(o,b):
    pieces.append((o,b));return o
skin(sphere('Pelvis',(0,0,.95),(.19,.13,.17),'Denim'), 'hips')
skin(sphere('Torn jacket torso',(0,-.01,1.23),(.22,.135,.28),'Canvas',24,14),'spine')
skin(sphere('Shirt opening',(0,-.13,1.36),(.09,.024,.15),'Skin'),'spine')
skin(box('Jacket zipper',(0,-.147,1.19),(.018,.015,.25),'Steel',.003),'spine')
for x in [-.12,.12]:skin(box('Jacket pocket',(x,-.127,1.25),(.09,.028,.095),'Denim',.012),'spine')
skin(sphere('Neck',(0,-.025,1.47),(.073,.067,.105),'Skin'),'head')
skin(sphere('Cranium',(0,-.065,1.615),(.096,.092,.125),'Skin',24,16),'head')
skin(sphere('Jaw',(0,-.09,1.535),(.073,.054,.064),'Skin'),'head')
skin(sphere('Nose',(0,-.167,1.61),(.026,.035,.041),'Skin'),'head')
for x in [-.044,.044]:
    skin(sphere('Sunken socket',(x,-.151,1.65),(.028,.010,.017),'Black'),'head')
    skin(sphere('Clouded eye',(x,-.159,1.65),(.011,.006,.009),'Bone'),'head')
    skin(sphere('Ear',(x/abs(x)*.102,-.058,1.61),(.018,.038,.045),'Skin'),'head')
skin(sphere('Mouth cavity',(0,-.151,1.548),(.041,.014,.020),'Black'),'head')
for x in [-.026,-.01,.01,.026]:skin(box('Teeth',(x,-.165,1.554),(.012,.012,.012),'Bone',.002),'head')
skin(sphere('Scalp hair',(0,-.035,1.696),(.105,.087,.064),'Dark wood'),'head')
for s,sign in [('L',1),('R',-1)]:
    for n,r,r2,ma in [('upper_arm',.088,.062,'Canvas'),('forearm',.063,.044,'Skin'),('thigh',.104,.077,'Denim'),('shin',.077,.053,'Denim')]:
        b=n+'.'+s;a,t=bones[b];skin(rod(n,a,t,r,ma,r2,16),b);skin(sphere('Rounded joint',a,(r,r,r),ma),b)
    skin(sphere('Palm',(sign*.40,-.10,.84),(.047,.036,.073),'Skin'),'hand.'+s)
    for i in range(4):skin(rod('Finger',(sign*.40+(i-1.5)*.018,-.10,.80),(sign*.40+(i-1.5)*.018,-.13,.75-random.random()*.015),.008,'Skin',.005,8),'hand.'+s)
    skin(sphere('Boot',(sign*.13,-.095,.09),(.082,.17,.085),'Rubber'),'foot.'+s)
    skin(sphere('Knee patch',(sign*.12,-.065,.53),(.045,.012,.04),'Dark wood'),'thigh.'+s)
# apply & join all skinned sections, vertex groups retained
for o,b in pieces:
    bpy.context.view_layer.objects.active=o
    for mod in list(o.modifiers):
        try:bpy.ops.object.modifier_apply(modifier=mod.name)
        except:pass
    vg=o.vertex_groups.new(name=b);vg.add(list(range(len(o.data.vertices))),1,'REPLACE')
bpy.ops.object.select_all(action='DESELECT')
for o,b in pieces:o.select_set(True)
bpy.context.view_layer.objects.active=pieces[0][0];bpy.ops.object.join()
mesh=bpy.context.object;mesh.name='Infected skinned geometry'
mod=mesh.modifiers.new('Skeleton','ARMATURE');mod.object=rig
# NLA actions exported independently
bpy.context.scene.render.fps=24
bpy.context.view_layer.objects.active=rig
def clip(name,length,fn):
    rig.animation_data_create();a=bpy.data.actions.new(name);rig.animation_data.action=a
    for f in range(1,length+1,3):
        for pb in rig.pose.bones:
            pb.rotation_mode='XYZ';pb.rotation_euler=(0,0,0);pb.location=(0,0,0)
        fn((f-1)/(length-1),rig.pose.bones)
        for pb in rig.pose.bones:
            pb.keyframe_insert('rotation_euler',frame=f,group=pb.name)
            if pb.name=='hips':pb.keyframe_insert('location',frame=f,group=pb.name)
    rig.animation_data.action=None
    tr=rig.animation_data.nla_tracks.new();tr.name=name;tr.strips.new(name,1,a);tr.mute=True
def idle(t,p):
    a=math.sin(t*2*pi);p['spine'].rotation_euler.x=.07+.025*a;p['head'].rotation_euler.y=.07*a
    for s in ('L','R'):p['forearm.'+s].rotation_euler.x=.12+.035*a
def walk(t,p,amp=.50):
    idle(t,p);a=math.sin(t*2*pi)
    for s,k in [('L',1),('R',-1)]:
        p['thigh.'+s].rotation_euler.x=k*a*amp
        p['shin.'+s].rotation_euler.x=max(0,-k*a)*amp*.7
        p['upper_arm.'+s].rotation_euler.x=-k*a*amp*.65-.2
    p['hips'].location.y=.022*abs(a)
def attack(t,p):
    a=math.sin(t*pi);p['spine'].rotation_euler.x=-.15*a
    for s in ('L','R'):
        p['upper_arm.'+s].rotation_euler.x=-1.45*a;p['forearm.'+s].rotation_euler.x=-.30*a
def death(t,p):
    p['hips'].rotation_euler.x=1.48*t;p['hips'].location.y=-.72*t;p['head'].rotation_euler.x=.38*t
clip('Idle',49,idle);clip('Walk',25,walk);clip('Run',19,lambda t,p:walk(t,p,.88));clip('Attack',25,attack);clip('Fall',31,death)
for tr in rig.animation_data.nla_tracks:tr.mute=False
export('infected/worker_infected','Original articulated infected prototype, rigid-weighted skinned sections; five animation clips; not a production sculpt.',False)
json.dump(manifest,open(os.path.join(ROOT,'manifest.json'),'w'),indent=2)
