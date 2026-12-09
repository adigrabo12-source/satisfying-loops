import bpy,bmesh,math,sys,os,colorsys
import numpy as np
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]
v=int(A[0]);outdir=A[1];fr0=int(A[2]);fr1=int(A[3])
W=int(os.environ.get('RW',540));H=int(os.environ.get('RH',960));SAMP=int(os.environ.get('SAMP',12))
NF=288;FPS=24;GN=int(os.environ.get('GN',260))
# sand rgb, ball kind, rim rgb, bg rgb, pattern
CFG=[
((224,196,145),'brass',(70,110,115),(40,28,22),('rose',5,2)),
((236,230,220),'silver',(60,60,70),(30,30,36),('rose',7,3)),
((226,176,170),'copper',(150,110,90),(48,30,30),('spiro',5,3)),
((70,66,68),'silver',(150,130,100),(20,20,22),('spiro',7,2))]
sand,bk,rim,bgc,(pk,pa,pb)=CFG[v]
def lin(c):return tuple((x/255.0)**2.2 for x in c)
RW_=3.0  # world radius of sand
N=6000;th=np.linspace(0,1,N)
if pk=='rose':
    k=pa/pb;ang=th*2*math.pi*pb*2;rad=np.cos(k*ang)*0.92;x=rad*np.cos(ang);y=rad*np.sin(ang)
elif pk=='spiro':
    rr,r_=1.0,pa/(pa+pb+1.0)*0.9;ang=th*2*math.pi*pb;d=0.8
    x=(rr-r_)*np.cos(ang)+d*r_*np.cos((rr-r_)/r_*ang);y=(rr-r_)*np.sin(ang)-d*r_*np.sin((rr-r_)/r_*ang)
    m=max(abs(x).max(),abs(y).max());x/=m/0.92;y/=m/0.92
else:
    ang=th*2*math.pi*2;x=np.sin(pa*ang+0.6)*0.9;y=np.sin(pb*ang)*0.9
PX=x*(RW_-0.35);PY=y*(RW_-0.35)
seg=np.hypot(np.diff(PX),np.diff(PY));s=np.concatenate([[0],np.cumsum(seg)]);s/=s[-1]
# height grid
G1=GN+1;cell=2*RW_/GN
gx=(np.arange(G1)-GN/2)*cell
GX,GY=np.meshgrid(gx,gx)
RR=np.hypot(GX,GY)
rng=np.random.default_rng(v+5)
Hm=(0.5*np.sin(RR/0.07)*(RR<RW_)*0.5+rng.standard_normal((G1,G1))*0.05).astype(np.float32)
SC=0.16  # height units -> world
bs=int(0.3/cell);gy_,gx_=np.mgrid[-bs:bs+1,-bs:bs+1]
dd=np.hypot(gx_,gy_)*cell
T=(-1.0*np.exp(-dd**2/(2*0.04**2))+0.30*np.exp(-(dd-0.14)**2/(2*0.04**2))).astype(np.float32)
blob=(0.55*np.exp(-dd**2/(2*0.15**2))).astype(np.float32)
def stamp(px,py):
    ci=int(round(px/cell+GN/2));cj=int(round(py/cell+GN/2))
    i0,i1,j0,j1=cj-bs,cj+bs+1,ci-bs,ci+bs+1
    a0=max(0,-i0);b0=max(0,-j0);a1=(2*bs+1)-max(0,i1-G1);b1=(2*bs+1)-max(0,j1-G1)
    i0=max(i0,0);j0=max(j0,0);i1=min(i1,G1);j1=min(j1,G1)
    if i1>i0 and j1>j0:
        bl=blob[a0:a1,b0:b1]
        Hm[i0:i1,j0:j1]=Hm[i0:i1,j0:j1]*(1-bl)+T[a0:a1,b0:b1]*bl
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=SAMP;sc.cycles.use_denoising=True;sc.cycles.max_bounces=3
sc.render.resolution_x=W;sc.render.resolution_y=H;sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=95
sc.view_settings.view_transform='Standard'
def mat(rgb,rough=0.6,metal=0.0):
    m=bpy.data.materials.new('m');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*rgb,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    return m
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(*lin(bgc),1);bg.inputs[1].default_value=0.6
# sand mesh
mesh=bpy.data.meshes.new('sand');obj=bpy.data.objects.new('sand',mesh);sc.collection.objects.link(obj)
bm=bmesh.new()
bmesh.ops.create_grid(bm,x_segments=GN,y_segments=GN,size=RW_)
bm.verts.ensure_lookup_table()
# remove vertices outside the disc (keep order by recomputing positions each frame from the kept set)
dele=[vv for vv in bm.verts if math.hypot(vv.co.x,vv.co.y)>RW_+0.02]
bmesh.ops.delete(bm,geom=dele,context='VERTS')
bm.to_mesh(mesh);bm.free()
for p in mesh.polygons:p.use_smooth=True
VX=np.empty(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get('co',VX);VX=VX.reshape(-1,3)
vi=np.clip(np.round(VX[:,1]/cell+GN/2).astype(int),0,GN);vj=np.clip(np.round(VX[:,0]/cell+GN/2).astype(int),0,GN)
sandmat=mat(lin(sand),0.95)
obj.data.materials.append(sandmat)
def update_mesh():
    z=Hm[vi,vj]*SC;VX[:,2]=z
    mesh.vertices.foreach_set('co',VX.ravel());mesh.update()
# rim ring
bpy.ops.mesh.primitive_torus_add(major_radius=RW_+0.18,minor_radius=0.28,major_segments=96,minor_segments=24,location=(0,0,-0.02));ring=bpy.context.object;bpy.ops.object.shade_smooth();ring.data.materials.append(mat(lin(rim),0.35,0.0))
bpy.ops.mesh.primitive_plane_add(size=60,location=(0,0,-0.35));fl=bpy.context.object;fl.data.materials.append(mat(lin(bgc),0.9))
# ball
BR=0.32
bcol={'brass':(215,170,70),'silver':(205,210,220),'copper':(205,120,80)}[bk]
bpy.ops.mesh.primitive_uv_sphere_add(radius=BR,segments=48,ring_count=24);ball=bpy.context.object;bpy.ops.object.shade_smooth();ball.data.materials.append(mat(lin(bcol),0.18,1.0))
# lights
bpy.ops.object.light_add(type='SUN',location=(0,0,10));sun=bpy.context.object;sun.data.energy=4.5;sun.data.angle=0.06
sun.rotation_euler=(math.radians(72),0,math.radians(215))
bpy.ops.object.light_add(type='AREA',location=(2,-3,6));L=bpy.context.object;L.data.energy=250;L.data.size=5
# camera
bpy.ops.object.camera_add();cam=bpy.context.object;sc.camera=cam
cam.location=(0,-4.2,8.8);cam.data.lens=50;cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36
cam.rotation_euler=(Vector((0,0,0))-cam.location).to_track_quat('-Z','Y').to_euler()
os.makedirs(outdir,exist_ok=True)
draw_f=int(NF*0.82);last=0
update_mesh()
for f in range(NF):
    u=min(1,f/draw_f);u=u*u*(3-2*u) if u<1 else 1
    idx=min(int(np.searchsorted(s,u)),N-1)
    for i in range(last,idx+1):stamp(PX[i],PY[i])
    last=idx
    if fr0<=f<fr1:
        update_mesh()
        bx,by=PX[idx],PY[idx]
        ci=int(round(bx/cell+GN/2));cj=int(round(by/cell+GN/2))
        zb=float(Hm[min(max(cj,0),GN),min(max(ci,0),GN)])*SC
        ball.location=(bx,by,zb+BR*0.8)
        sc.render.filepath=f'{outdir}/f{f:04d}.jpg';bpy.ops.render.render(write_still=True)
