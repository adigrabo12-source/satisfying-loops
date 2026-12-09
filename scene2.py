import bpy,math,sys,colorsys,os,random
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]
v=int(A[0]);outdir=A[1];fr0=int(A[2]);fr1=int(A[3])
W=int(os.environ.get('RW',432));H=int(os.environ.get('RH',768));SAMP=int(os.environ.get('SAMP',10))
NF=96;FPS=24
# variant table: kind, hue0, hue span, sat, val, world rgb, floor rgb, light energy scale
V=[
('cubes',.42,.15,.45,1,(.80,.95,.90),(.70,.90,.82),1.0),
('cubes',.07,.08,.5,1,(.98,.90,.78),(.96,.80,.66),1.0),
('cubes',.50,.45,.75,1,(.05,.07,.16),(.07,.09,.22),1.5),
('wave',.0,.9,.5,1,(.70,.85,.98),(.62,.78,.95),1.0),
('wave',.78,.15,.45,1,(.86,.80,.97),(.80,.72,.95),1.0),
('wave',.11,.07,.7,1,(.95,.88,.74),(.92,.80,.60),1.0),
('pend',.0,.85,.5,1,(.98,.88,.82),(.96,.80,.72),1.0),
('pend',.50,.12,.55,1,(.80,.92,.97),(.72,.88,.95),1.0),
('pend',.97,.25,.6,1,(.12,.08,.20),(.16,.10,.26),1.5),
('bars',.02,.12,.65,1,(.98,.84,.76),(.96,.76,.66),1.0),
('bars',.52,.12,.55,1,(.78,.90,.98),(.70,.86,.96),1.0),
('bars',.90,.10,.5,1,(.98,.86,.92),(.96,.78,.88),1.0),
('orbit',.55,.40,.8,1,(.04,.05,.14),(.06,.07,.18),1.6),
('orbit',.40,.10,.5,1,(.94,.98,.96),(.88,.96,.92),1.0),
('orbit',.03,.10,.5,1,(.98,.86,.88),(.95,.76,.80),1.0),
('orbit',.12,.05,.8,1,(.10,.10,.12),(.14,.14,.16),1.6),
('tori',.72,.12,.45,1,(.90,.86,.98),(.84,.78,.96),1.0),
('tori',.48,.08,.55,1,(.80,.94,.94),(.70,.90,.90),1.0),
('tori',.99,.07,.55,1,(.99,.88,.84),(.97,.78,.74),1.0),
('tori',.0,.85,.7,1,(.06,.06,.14),(.08,.08,.20),1.6),
]
kind,h0,hs,sat,val,wc,fc,le=V[v]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=SAMP;sc.cycles.use_denoising=True;sc.cycles.max_bounces=3
sc.render.resolution_x=W;sc.render.resolution_y=H;sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=95
sc.view_settings.view_transform='Standard'
def lin(c):return tuple(x**2.2 for x in c)
def mat(rgb,rough=0.15,metal=0.0):
    m=bpy.data.materials.new('m');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*rgb,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    try:b.inputs['Coat Weight'].default_value=0.4
    except:pass
    return m
def col(f):
    r,g,b=colorsys.hsv_to_rgb((h0+hs*f)%1,sat,val);return lin((r,g,b))
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(*lin(wc),1);bg.inputs[1].default_value=0.5
bpy.ops.mesh.primitive_plane_add(size=60);fl=bpy.context.object;fl.data.materials.append(mat(lin(fc),0.95))
bpy.ops.object.light_add(type='AREA',location=(3,-4,8));L=bpy.context.object;L.data.energy=650*le;L.data.size=6
bpy.ops.object.light_add(type='AREA',location=(-5,3,5));L2=bpy.context.object;L2.data.energy=160*le;L2.data.size=6
bpy.ops.object.camera_add();cam=bpy.context.object;sc.camera=cam
def look(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
TAU=2*math.pi
rn=random.Random(v)
if kind=='cubes':
    G=5;sp=0.78;objs=[]
    for ix in range(G):
        for iy in range(G):
            bpy.ops.mesh.primitive_cube_add(size=0.5,location=((ix-2)*sp,(iy-2)*sp,0.3));c=bpy.context.object
            bpy.ops.object.modifier_add(type='BEVEL');c.modifiers['Bevel'].width=0.06;c.modifiers['Bevel'].segments=4
            d=math.hypot(ix-2,iy-2);c.data.materials.append(mat(col(d/3.0)));objs.append((c,d))
    cam.location=(0,-5.2,5.6);look(cam,(0,0,0.3));cam.data.lens=38
    def pose(f):
        t=f/NF
        for c,d in objs:
            ph=(2*t-d*0.28)%1.0
            k=min(1,ph/0.55);u=k*k*(3-2*k)
            c.rotation_euler=(0,0,u*math.pi/2);c.location.z=0.3+(0.45*math.sin(math.pi*k) if ph<0.55 else 0)
elif kind=='wave':
    G=7;sp=0.6;objs=[]
    for ix in range(G):
        for iy in range(G):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2,location=((ix-3)*sp,(iy-3)*sp,0.2),segments=36,ring_count=18);b=bpy.context.object;bpy.ops.object.shade_smooth()
            d=math.hypot(ix-3,iy-3);b.data.materials.append(mat(col(d/4.2),0.12));objs.append((b,d))
    cam.location=(0,-6.0,7.2);look(cam,(0,0,0.5));cam.data.lens=40
    def pose(f):
        t=f/NF
        for b,d in objs:b.location.z=0.2+0.9*max(0,math.sin(TAU*(2*t-d*0.11)))**2
elif kind=='pend':
    N=9;sp=0.5;Ls=3.6;SL=3.0;objs=[]
    bpy.ops.mesh.primitive_cylinder_add(radius=0.05,depth=N*sp+0.6,location=(0,(N-1)*sp/2,Ls),rotation=(math.pi/2,0,0));bar=bpy.context.object;bar.data.materials.append(mat((.3,.3,.35),0.3,0.8))
    for i in range(N):
        y=i*sp;bpy.ops.object.empty_add(location=(0,y,Ls));e=bpy.context.object
        bpy.ops.mesh.primitive_cylinder_add(radius=0.012,depth=SL,location=(0,y,Ls-SL/2));s=bpy.context.object;s.parent=e;s.matrix_parent_inverse=e.matrix_world.inverted();s.data.materials.append(mat((.2,.2,.22),0.4))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.21,location=(0,y,Ls-SL),segments=40,ring_count=20);b=bpy.context.object;b.parent=e;b.matrix_parent_inverse=e.matrix_world.inverted();bpy.ops.object.shade_smooth()
        b.data.materials.append(mat(col(i/(N-1)),0.12));objs.append((e,3+i))
    cam.location=(5.2,-3.9,2.4);look(cam,(0,(N-1)*sp/2,1.7));cam.data.lens=28
    def pose(f):
        t=f/NF
        for e,k in objs:e.rotation_euler=(0,0.5*math.cos(TAU*k*t),0)
elif kind=='bars':
    G=7;sp=0.58;objs=[]
    for ix in range(G):
        for iy in range(G):
            bpy.ops.mesh.primitive_cube_add(size=1,location=((ix-3)*sp,(iy-3)*sp,0.5));c=bpy.context.object
            bpy.ops.object.modifier_add(type='BEVEL');c.modifiers['Bevel'].width=0.05;c.modifiers['Bevel'].segments=3
            d=math.hypot(ix-3,iy-3);c.data.materials.append(mat(col(d/4.2),0.2));objs.append((c,ix,iy))
    cam.location=(0,-6.4,7.0);look(cam,(0,0,0.6));cam.data.lens=40
    def pose(f):
        t=f/NF
        for c,ix,iy in objs:
            h=0.3+1.5*(0.5+0.5*math.sin(TAU*(2*t)-0.9*ix-0.9*iy))
            c.scale=(0.42,0.42,h);c.location.z=h/2
elif kind=='orbit':
    objs=[];rings=6
    for j in range(rings):
        r=0.7+j*0.5;n=6+3*j;sp_=[1,-1,2,-2,1,-1][j]
        for i in range(n):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.15,segments=32,ring_count=16);b=bpy.context.object;bpy.ops.object.shade_smooth()
            b.data.materials.append(mat(col(j/(rings-1)),0.12));objs.append((b,r,n,i,sp_,j))
    cam.location=(0,-5.6,6.4);look(cam,(0,0,0.3));cam.data.lens=34
    def pose(f):
        t=f/NF
        for b,r,n,i,sp_,j in objs:
            a=TAU*i/n+TAU*sp_*t
            b.location=(r*math.cos(a),r*math.sin(a),0.2+0.25*math.sin(TAU*(2*t)+j*0.9))
else:
    n=9;sp=0.5;objs=[]
    for i in range(n):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.0,minor_radius=0.17,location=(0,(i-4)*sp,1.3));t_=bpy.context.object;bpy.ops.object.shade_smooth()
        t_.data.materials.append(mat(col(i/(n-1)),0.15));objs.append((t_,i))
    cam.location=(5.0,-3.6,2.6);look(cam,(0,0,1.2));cam.data.lens=28
    def pose(f):
        t=f/NF
        for t_,i in objs:t_.rotation_euler=(0,TAU*t+i*0.45,0)
os.makedirs(outdir,exist_ok=True)
for f in range(fr0,fr1):
    pose(f);sc.render.filepath=f'{outdir}/f{f:04d}.jpg';bpy.ops.render.render(write_still=True)
