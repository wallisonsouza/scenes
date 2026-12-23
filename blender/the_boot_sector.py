# The Boot Sector — complete one-command Blender generator
import bpy, math, random, sys, os
from mathutils import Vector
from math import sin, cos, pi
SEED = 73191
random.seed(SEED)
# The Boot Sector — Escape Protocol
# Blender 4.x / 5.x scene generator
# Run: blender --background --python the_boot_sector.py
# The scene is built at architectural scale (1 Blender unit = 1 metre).
# It intentionally uses layered geometry, bevels, procedural materials,
# practical lights, atmospheric depth and repeated industrial detailing.

import bpy, math, random
from mathutils import Vector
from math import sin, cos, pi
from mathutils.noise import noise_vector

SEED = 73191
random.seed(SEED)
# ----------------------------- CONFIG ---------------------------------
CFG = {
    "render_samples": 24,
    "resolution_x": 2560,
    "resolution_y": 1440,
    "render_scale": 100,
    "camera_lens": 32,
    "detail_density": 0.65,  # balanced density for faster full-scene generation
    "create_interior_cameras": True,
    "save_file": "//The_Boot_Sector.blend",
}
# ----------------------------- RESET ----------------------------------
# Always build the complete scene from a clean file.
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0
scene.render.engine = "CYCLES"
scene.cycles.samples = CFG["render_samples"]
scene.cycles.use_denoising = True
scene.render.resolution_x = CFG["resolution_x"]
scene.render.resolution_y = CFG["resolution_y"]
scene.render.resolution_percentage = CFG["render_scale"]
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX"
scene.world.color = (0.012, 0.018, 0.026)
scene.render.image_settings.color_mode = "RGBA"

# -------------------------- MATERIALS ---------------------------------
def material(name, color, metallic=0.0, rough=0.5, noise_scale=0.0,
             bump_strength=0.0, bump_distance=0.08, variation=0.12):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    n = m.node_tree.nodes
    l = m.node_tree.links
    bs = n.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = rough
    if noise_scale:
        tex = n.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = 5
        tex.inputs["Roughness"].default_value = 0.72
        ramp = n.new("ShaderNodeValToRGB")
        dark = tuple(max(0, c*(1-variation)) for c in color) + (1,)
        light = tuple(min(1, c*(1+variation)) for c in color) + (1,)
        ramp.color_ramp.elements[0].position = 0.22
        ramp.color_ramp.elements[0].color = dark
        ramp.color_ramp.elements[1].position = 0.8
        ramp.color_ramp.elements[1].color = light
        l.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        l.new(ramp.outputs["Color"], bs.inputs["Base Color"])
        if bump_strength:
            b = n.new("ShaderNodeBump")
            b.inputs["Strength"].default_value = bump_strength
            b.inputs["Distance"].default_value = bump_distance
            l.new(tex.outputs["Fac"], b.inputs["Height"])
            l.new(b.outputs["Normal"], bs.inputs["Normal"])
    return m

CONCRETE = material("Concrete | cast, weathered, stained", (0.24,0.255,0.25), 0.05,0.88,3.8,0.22,0.12)
CONCRETE_DARK = material("Concrete | deep shadow", (0.075,0.09,0.095),0.08,0.9,5,0.2)
CONCRETE_LIGHT = material("Concrete | worn edges", (0.39,0.4,0.37),0.0,0.84,7,0.16)
STEEL = material("Steel | graphite structural", (0.055,0.075,0.083),0.82,0.34,38,0.12,0.025)
STEEL_WORN = material("Steel | worn zinc", (0.26,0.30,0.29),0.78,0.38,55,0.16,0.018)
STEEL_BLACK = material("Steel | blackened", (0.018,0.026,0.03),0.72,0.42,32,0.08)
RUST = material("Oxidised steel", (0.22,0.075,0.035),0.48,0.72,18,0.2,0.035)
YELLOW = material("Safety yellow | chipped paint", (0.82,0.48,0.055),0.28,0.52,24,0.13,0.012)
WHITE = material("Paint | old ivory", (0.68,0.68,0.60),0.12,0.72,16,0.08)
GLASS = material("Reinforced smoked glass", (0.025,0.085,0.105),0.72,0.18)
CABLE = material("Cable rubber", (0.012,0.018,0.021),0.12,0.82)
COPPER = material("Copper busbar", (0.48,0.19,0.065),0.8,0.28,45,0.08)
FLOOR = material("Floor | sealed industrial concrete", (0.12,0.145,0.15),0.18,0.68,8,0.15,0.06)
EMERGENCY = material("Emergency red emissive", (0.5,0.012,0.006),0.15,0.25)
EMERGENCY.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value=(0.8,0.012,0.003,1)
EMERGENCY.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=2.5
CYAN = material("Cold status light", (0.008,0.25,0.32),0.25,0.22)
CYAN.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value=(0.015,0.55,0.8,1)
CYAN.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=3.0
AMBER = material("Amber status light", (0.8,0.23,0.015),0.15,0.25)
AMBER.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value=(1.0,0.22,0.012,1)
AMBER.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=2.2

# ---------------------------- HELPERS ---------------------------------
def apply_mat(obj, mat):
    if mat: obj.data.materials.append(mat)
    return obj

def bevel(obj, width=0.08, segments=3):
    if width > 0:
        mod = obj.modifiers.new("Small manufactured edge radii", "BEVEL")
        mod.width, mod.segments = width, segments
        mod.profile = 0.5
        mod2 = obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
        mod2.keep_sharp = True
    return obj

_PRIMITIVE_MESHES = {}

def _mat_key(mat):
    return mat.name if mat else "__none__"

def _cube_mesh(mat):
    key = ("cube", _mat_key(mat))
    mesh = _PRIMITIVE_MESHES.get(key)
    if mesh is None:
        mesh = bpy.data.meshes.new("Shared unit cube")
        mesh.from_pydata([(-.5,-.5,-.5),(.5,-.5,-.5),(.5,.5,-.5),(-.5,.5,-.5),
                          (-.5,-.5,.5),(.5,-.5,.5),(.5,.5,.5),(-.5,.5,.5)], [],
                         [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        if mat: mesh.materials.append(mat)
        mesh.update()
        _PRIMITIVE_MESHES[key] = mesh
    return mesh

def cube(name, loc, scale, mat, edge=0.04, rot=None):
    o = bpy.data.objects.new(name, _cube_mesh(mat))
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.scale = scale
    if rot: o.rotation_euler = rot
    if edge >= 0.12 and min(scale) >= 0.25:
        mod = o.modifiers.new("Manufactured edge radius", "BEVEL")
        mod.width = min(edge / max(min(scale), 0.001), 0.35)
        mod.segments = 1
    return o

def _cylinder_mesh(mat, vertices):
    key = ("cylinder", _mat_key(mat), vertices)
    mesh = _PRIMITIVE_MESHES.get(key)
    if mesh is None:
        verts = []
        for z in (-0.5, 0.5):
            for i in range(vertices):
                a = 2.0 * pi * i / vertices
                verts.append((cos(a), sin(a), z))
        faces = [tuple(range(vertices-1, -1, -1)), tuple(range(vertices, vertices*2))]
        for i in range(vertices):
            j = (i + 1) % vertices
            faces.append((i, j, j + vertices, i + vertices))
        mesh = bpy.data.meshes.new("Shared unit cylinder")
        mesh.from_pydata(verts, [], faces)
        if mat: mesh.materials.append(mat)
        mesh.update()
        for poly in mesh.polygons:
            if len(poly.vertices) == 4: poly.use_smooth = True
        _PRIMITIVE_MESHES[key] = mesh
    return mesh

def cyl(name, loc, radius, depth, mat, vertices=24, rot=None, edge=0.025):
    o = bpy.data.objects.new(name, _cylinder_mesh(mat, vertices))
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.scale = (radius, radius, depth)
    if rot: o.rotation_euler = rot
    if edge >= 0.08 and radius >= 0.25:
        mod = o.modifiers.new("Manufactured edge radius", "BEVEL")
        mod.width = min(edge / max(min(radius, depth), 0.001), 0.25)
        mod.segments = 1
    return o

def _sphere_mesh(mat, segments=16, rings=8):
    key = ("sphere", _mat_key(mat), segments, rings)
    mesh = _PRIMITIVE_MESHES.get(key)
    if mesh is None:
        verts = [(0.0, 0.0, -1.0)]
        for j in range(1, rings):
            phi = -pi/2 + pi*j/rings
            for i in range(segments):
                theta = 2*pi*i/segments
                verts.append((cos(phi)*cos(theta), cos(phi)*sin(theta), sin(phi)))
        top = len(verts)
        verts.append((0.0, 0.0, 1.0))
        faces = []
        for i in range(segments):
            ni = (i+1) % segments
            faces.append((0, 1+ni, 1+i))
        for j in range(rings-2):
            row = 1 + j*segments
            nxt = row + segments
            for i in range(segments):
                ni = (i+1) % segments
                faces.append((row+i, row+ni, nxt+ni, nxt+i))
        last = 1 + (rings-2)*segments
        for i in range(segments):
            ni = (i+1) % segments
            faces.append((last+i, last+ni, top))
        mesh = bpy.data.meshes.new("Shared UV sphere")
        mesh.from_pydata(verts, [], faces)
        if mat: mesh.materials.append(mat)
        mesh.update()
        for poly in mesh.polygons: poly.use_smooth = True
        _PRIMITIVE_MESHES[key] = mesh
    return mesh

def uv_sphere(name, loc, scale, mat):
    o = bpy.data.objects.new(name, _sphere_mesh(mat))
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.scale = scale
    return o

def beam(name, a, b, width, mat, depth=None):
    a,b=Vector(a),Vector(b); d=b-a
    o=cube(name,(a+b)/2,(width, depth or width, d.length),mat,min(width*0.12,0.06))
    o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    return o

def pipe(name, points, radius, mat, resolution=2):
    c=bpy.data.curves.new(name,"CURVE"); c.dimensions="3D"; c.resolution_u=12
    c.bevel_depth=radius; c.bevel_resolution=resolution
    s=c.splines.new("BEZIER"); s.bezier_points.add(len(points)-1)
    for p,co in zip(s.bezier_points,points):
        p.co=co; p.handle_left_type="AUTO"; p.handle_right_type="AUTO"
    o=bpy.data.objects.new(name,c); bpy.context.collection.objects.link(o); apply_mat(o,mat)
    return o

def point_at(obj, target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

def area_light(name, loc, target, power, color, size):
    d=bpy.data.lights.new(name,"AREA"); d.energy=power; d.color=color; d.shape="DISK"; d.size=size
    o=bpy.data.objects.new(name,d); bpy.context.collection.objects.link(o); o.location=loc; point_at(o,target)
    return o

def text_obj(body, loc, size, mat, rot=(pi/2,0,0), name=None):
    c=bpy.data.curves.new(name or body,"FONT"); c.body=body; c.size=size; c.extrude=0.002
    o=bpy.data.objects.new(name or body,c); bpy.context.collection.objects.link(o); o.location=loc; o.rotation_euler=rot
    apply_mat(o,mat); return o

def label_panel(body, x,y,z, width=5.0, height=1.3, accent=CYAN):
    cube("Enamelled wayfinding plaque",(x,y,z),(width,height,0.16),STEEL_BLACK,0.04)
    cube("Plaque luminous strip",(x-width*0.43,y-height*0.36,z+0.1),(width*0.08,0.045,0.025),accent,0.01)
    text_obj(body,(x-width*0.37,y-height*0.15,z+0.105),0.32,WHITE)

def bolts_line(start, end, count, radius=0.045, mat=STEEL_WORN):
    a,b=Vector(start),Vector(end)
    for i in range(count):
        t=(i+0.5)/count
        p=a.lerp(b,t)
        cyl("Hex bolt",p,radius,0.035,mat,6,edge=0.006)

def floor_grid(cx,cy,w,h,z=-0.18,spacing=5):
    # All floor seams for this grid are one mesh object, not hundreds of cubes.
    verts, faces = [], []
    def add_strip(x1, y1, x2, y2, width):
        base = len(verts)
        dx, dy = x2-x1, y2-y1
        length = math.hypot(dx, dy)
        nx, ny = -dy/length*width*0.5, dx/length*width*0.5
        verts.extend([(x1+nx,y1+ny,z-0.006),(x2+nx,y2+ny,z-0.006),
                      (x2-nx,y2-ny,z-0.006),(x1-nx,y1-ny,z-0.006)])
        faces.append((base,base+1,base+2,base+3))
    for x in range(int(-w/2),int(w/2)+1,spacing):
        add_strip(cx+x,cy-h/2,cx+x,cy+h/2,0.035)
    for y in range(int(-h/2),int(h/2)+1,spacing):
        add_strip(cx-w/2,cy+y,cx+w/2,cy+y,0.035)
    mesh = bpy.data.meshes.new("Floor expansion joints mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(STEEL_BLACK)
    mesh.update()
    obj = bpy.data.objects.new("Floor expansion joints", mesh)
    bpy.context.collection.objects.link(obj)
    # Service sockets are deferred to the optional detail stage.

def hazard_stripe(x,y,z,length,axis="X"):
    # Individual diagonal yellow/black markings, not a flat texture.
    for i in range(int(length/0.7)):
        xx=x+i*0.7 if axis=="X" else x
        yy=y if axis=="X" else y+i*0.7
        cube("Hazard stripe",(xx,yy,z),(0.34,0.12,0.018),YELLOW,0.005,rot=(0,0,pi/4))

def industrial_door(x,y,z,width=12,height=18):
    cube("Blast door recess",(x,y,z+height/2),(width+3,1.0,height+3),CONCRETE_DARK,0.18)
    cube("Blast door leaf",(x,y-0.62,z+height/2),(width,0.8,height),STEEL,0.16)
    for side in (-1,1):
        sx=x+side*width*0.36
        cube("Door locking rail",(sx,y-1.12,z+height/2),(0.42,0.34,height*0.9),STEEL_WORN,0.05)
        for k in range(5):
            cyl("Hydraulic locking pin",(sx,y-1.36,z+2+k*3.1),0.19,0.55,COPPER,16,rot=(pi/2,0,0))
    for k in range(3):
        cube("Door reinforcement rib",(x,y-1.08,z+2+k*6),(width*0.82,0.16,0.18),STEEL_WORN,0.035)
    label_panel("SEALED / PRESSURISED",x,y-1.65,z+height+1,width=7,height=1.1,accent=AMBER)

def catwalk(x1,x2,y,z,width=3.2,rail_h=1.25):
    cube("Grated catwalk",( (x1+x2)/2,y,z),(x2-x1,width,0.28),STEEL,0.05)
    # dense crossbars simulate open metal grating
    n=max(4,int((x2-x1)/1.2))
    for i in range(n):
        x=x1+(x2-x1)*i/(n-1)
        cube("Catwalk grating bar",(x,y,z+0.16),(0.045,width,0.035),STEEL_WORN,0.008)
    for side in (-1,1):
        yy=y+side*(width/2-0.08)
        beam("Catwalk handrail post",(x1,yy,z),(x1,yy,z+rail_h),0.12,STEEL_WORN)
        beam("Catwalk handrail post",(x2,yy,z),(x2,yy,z+rail_h),0.12,STEEL_WORN)
        beam("Upper safety rail",(x1,yy,z+rail_h),(x2,yy,z+rail_h),0.12,YELLOW)
        beam("Mid safety rail",(x1,yy,z+rail_h*0.48),(x2,yy,z+rail_h*0.48),0.075,STEEL_WORN)

def stairs(x,y,z,steps=16,width=3,rise=0.28,run=0.38, direction=1):
    for i in range(steps):
        yy=y+direction*i*run
        zz=z+i*rise
        cube("Industrial stair tread",(x,yy,zz),(width,run+0.08,0.16),STEEL_WORN,0.035)
        cube("Anti-slip tread insert",(x,yy-direction*0.08,zz+0.09),(width*0.86,0.035,0.018),STEEL_BLACK,0.005)
    for side in (-1,1):
        beam("Stair stringer",(x+side*width/2,y,z),(x+side*width/2,y+direction*(steps-1)*run,z+(steps-1)*rise),0.22,STEEL)

def truss_span(x1,x2,y,z,height=5,spacing=4):
    beam("Truss lower chord",(x1,y,z),(x2,y,z),0.42,STEEL)
    beam("Truss upper chord",(x1,y,z+height),(x2,y,z+height),0.42,STEEL_WORN)
    n=max(2,int((x2-x1)/spacing))
    for i in range(n+1):
        x=x1+(x2-x1)*i/n
        beam("Truss vertical web",(x,y,z),(x,y,z+height),0.22,STEEL_WORN)
        if i<n:
            xn=x1+(x2-x1)*(i+1)/n
            beam("Truss diagonal web",(x,y,z),(xn,y,z+height),0.17,STEEL)
            beam("Truss diagonal web",(x,y,z+height),(xn,y,z),0.17,STEEL)
    for x in (x1,x2):
        for dz in (0,height):
            cyl("Truss gusset",(x,y,z+dz),0.36,0.12,STEEL_WORN,8,rot=(pi/2,0,0))

def cable_run(points, radius=0.075, mat=CABLE, sag=0.0):
    pts=[Vector(p) for p in points]
    if sag and len(pts)==2:
        mid=(pts[0]+pts[1])*0.5; mid.z-=sag; pts=[pts[0],mid,pts[1]]
    pipe("Suspended power cable",pts,radius,mat,3)
    for p in pts[1:-1]:
        cyl("Cable clamp",p, radius*1.7,0.22,STEEL_WORN,12)

def duct_run(x1,x2,y,z,size=2.0,mat=STEEL_WORN):
    cube("Rectangular ventilation duct",((x1+x2)/2,y,z),(x2-x1,size,size),mat,0.14)
    for x in [x1+i*2 for i in range(int((x2-x1)/2)+1)]:
        cube("Duct flange",(x,y,z),(0.16,size+0.18,size+0.18),STEEL,0.025)
        for sy in (-1,1):
            cyl("Duct flange bolt",(x,y+sy*(size/2+0.1),z),0.045,0.06,STEEL_WORN,8,rot=(pi/2,0,0))

def pipe_rack(x1,x2,y,z,levels=3,spacing=1.1,radius=0.22):
    for level in range(levels):
        zz=z+level*spacing
        pipe("Long industrial process pipe",[(x1,y,zz),(x2,y,zz)],radius, COPPER if level==0 else STEEL_WORN,2)
        for x in (x1+2,x2-2):
            cube("Pipe support saddle",(x,y,zz-0.35),(0.55,0.65,0.8),STEEL,0.06)
        for x in range(int(x1+5),int(x2),10):
            cyl("Pipe coupling",(x,y,zz),radius*1.22,0.22,STEEL,20,rot=(0,pi/2,0))
        # Valve wheels and actuators
        for x in (x1+(x2-x1)*0.32,x1+(x2-x1)*0.72):
            cyl("Pipe valve body",(x,y,zz),radius*1.7,0.55,RUST,16,rot=(0,pi/2,0))
            cyl("Valve handwheel",(x,y,zz+0.55),0.42,0.09,STEEL_WORN,16,rot=(pi/2,0,0))
            beam("Valve spindle",(x,y,zz+0.25),(x,y,zz+0.8),0.09,COPPER)

def wall_service_bay(x,y,z,width=5,height=6):
    cube("Recessed service bay",(x,y,z+height/2),(width,0.55,height),STEEL_BLACK,0.12)
    cube("Service bay inner panel",(x,y-0.31,z+height/2),(width*0.82,0.12,height*0.82),STEEL,0.05)
    for i in range(6):
        cube("Breaker module",(x-width*0.34+i*width*0.135,y-0.42,z+height*0.55),(0.42,0.15,1.45),STEEL_WORN,0.04)
        cyl("Breaker indicator",(x-width*0.34+i*width*0.135,y-0.54,z+height*0.55),0.095,0.06,CYAN if i%3 else AMBER,12,rot=(pi/2,0,0))
    for i in range(4):
        cube("Vent slot",(x,y-0.42,z+0.7+i*0.22),(width*0.6,0.06,0.07),STEEL_BLACK,0.01)

def floodlight(x,y,z, direction=(0,0,-1), power=1800):
    cube("Floodlight housing",(x,y,z),(1.0,0.8,0.35),STEEL,0.1)
    cube("Floodlight diffuser",(x,y,z-0.2),(0.78,0.58,0.08),WHITE,0.03)
    d=bpy.data.lights.new("Industrial floodlight","AREA"); d.energy=power; d.color=(0.72,0.82,1.0); d.shape="RECTANGLE"; d.size=1.2; d.size_y=0.6
    o=bpy.data.objects.new("Industrial floodlight",d); bpy.context.collection.objects.link(o); o.location=(x,y,z-0.3); point_at(o,(x+direction[0]*10,y+direction[1]*10,z+direction[2]*10))


def build_environment():
    # ----------------------- ENVIRONMENT SHELL ---------------------------
    # Vast excavated subterranean cavity with a raised central industrial spine.
    cube("Lower foundation slab",(0,0,-4),(900,700,8),CONCRETE_DARK,0.5)
    cube("Main sealed floor",(0,0,0),(840,640,1.2),FLOOR,0.3)
    floor_grid(0,0,820,620,-0.58,10)
    # Distant cavern walls, intentionally irregular stepped retaining structures.
    for side in (-1,1):
        x=side*420
        for i in range(18):
            yy=-300+i*35
            h=random.uniform(55,105)
            cube("Excavation retaining wall",(x+random.uniform(-5,5),yy,h/2-3),(18,38,h),CONCRETE,0.6)
            cube("Retaining wall buttress",(x-side*10,yy,h/2-2),(9,5,h+8),CONCRETE_DARK,0.3)
            for z in range(8,int(h),12):
                cube("Wall anchor plate",(x-side*5,yy,z),(0.45,2.2,1.0),STEEL_WORN,0.06)
    for side in (-1,1):
        y=side*320
        for i in range(22):
            xx=-410+i*39
            h=random.uniform(60,115)
            cube("Cavern end retaining wall",(xx,y,h/2-3),(42,16,h),CONCRETE,0.6)
    # Huge ceiling ribs and suspended utility bridges
    for x in range(-400,401,40):
        beam("Cavern roof arch rib",(x,-300,88),(x,300,88),1.8,STEEL)
        beam("Roof cross girder",(x,-300,88),(x,300,88),0.75,STEEL_WORN)
    for y in (-250,-120,20,160,270):
        truss_span(-400,400,y,66,8,8)
    # Deep overhead service trunks
    for y,z in [(-270,82),(-210,91),(205,88),(260,80)]:
        duct_run(-400,400,y,z,3.0,STEEL)
        pipe_rack(-390,390,y+5,z-3,3,1.05,0.18)
    # distant wall gantries
    for x in (-390,390):
        for y in range(-260,261,45):
            catwalk(x-8,x+8,y,28,3)
            beam("Maintenance ladder",(x-5,y,0),(x-5,y,28),0.18,STEEL_WORN)
            for z in range(0,29,1):
                cube("Ladder rung",(x-5,y-0.3,z),(0.18,0.6,0.12),STEEL_WORN,0.02)
    
    

def build_spine():
    # -------------------------- MAIN SPINE --------------------------------
    # The player sees five immense sectors across one continuous facility.
    # Each district is physically separated by monumental transfer portals.
    def district_floor(cx,cy,w,h,material=FLOOR):
        cube("District reinforced floor",(cx,cy,-0.85),(w,h,0.65),material,0.18)
        floor_grid(cx,cy,w-4,h-4,-0.52,8)
        # Drain channels and grates around perimeter
        for side in (-1,1):
            cube("Floor drainage channel",(cx+side*(w/2-1.3),cy,-0.48),(0.6,h-6,0.1),STEEL_BLACK,0.02)
            for y in range(int(cy-h/2+5),int(cy+h/2-5),3):
                cube("Drain grate",(cx+side*(w/2-1.3),y,-0.4),(0.8,0.08,0.06),STEEL_WORN,0.01)
    
    # Five districts arranged west-to-east, connected by heavy transit corridors.
    districts = [
        ("01 / AWAKENING CHAMBER",-300,0,150,150),
        ("02 / POWER DISTRIBUTION",-125,0,170,190),
        ("03 / INITIALIZATION PLANT",75,0,210,220),
        ("04 / BOOT SECURITY",280,0,150,180),
        ("05 / BOOT CONTROL",440,0,125,160),
    ]
    for name,x,y,w,h in districts:
        district_floor(x,y,w,h)
        label_panel(name,x,y-h/2+4,3,width=15,height=1.7)
    
    

def build_awakening():
    # ---------------------- 01 AWAKENING CHAMBER --------------------------
    cx,cy=-300,0
    # Massive concrete chamber walls with open front to reveal interior.
    for x in (cx-73,cx+73):
        cube("Awakening chamber side wall",(x,cy,23),(5,150,48),CONCRETE,0.4)
        for z in range(4,48,8):
            cube("Wall recessed pilaster",(x-3,cy,z),(1.1,150,1.0),CONCRETE_LIGHT,0.12)
    cube("Awakening rear wall",(cx,cy+73,24),(150,5,50),CONCRETE,0.4)
    cube("Awakening upper ceiling",(cx,cy,49),(150,150,3),STEEL,0.2)
    for x in range(int(cx-65),int(cx+66),13):
        beam("Ceiling transfer girder",(x,cy-70,47),(x,cy+70,47),0.8,STEEL_WORN)
    # central emergence platform
    cyl("Cryogenic awakening dais",(cx,cy-4,1.0),19,1.5,STEEL,64)
    cyl("Dais lower plinth",(cx,cy-4,0.2),22,1.0,CONCRETE_DARK,64)
    for i in range(32):
        a=2*pi*i/32
        x=cx+17*cos(a); y=cy-4+17*sin(a)
        cube("Dais radial luminous inlay",(x,y,1.82),(1.1,0.13,0.035),CYAN,0.015,rot=(0,0,a))
    for i in range(12):
        a=2*pi*i/12
        x=cx+25*cos(a); y=cy-4+25*sin(a)
        cyl("Dais hydraulic actuator",(x,y,1.2),0.65,2.0,COPPER,16)
    # empty vertical containment pods, detailed with ribs, glass and bases
    for row in range(3):
        for col in range(5):
            x=cx-52+col*26; y=cy+22+row*22
            cyl("Pod containment base",(x,y,1.2),5.8,2.2,STEEL,32)
            cyl("Pod lower collar",(x,y,2.7),5.1,0.9,STEEL_WORN,32)
            cyl("Pod glass vessel",(x,y,10.5),4.15,14.5,GLASS,32,edge=0)
            for a in range(8):
                ang=2*pi*a/8
                px=x+4.5*cos(ang); py=y+4.5*sin(ang)
                beam("Pod vertical containment rib",(px,py,3.4),(px,py,18),0.24,STEEL_WORN)
            cyl("Pod top cap",(x,y,18.2),5.1,0.9,STEEL,32)
            for a in range(4):
                ang=2*pi*a/4
                px=x+5*cos(ang); py=y+5*sin(ang)
                uv_sphere("Pod status beacon",(px,py,18.8),(0.24,0.24,0.3),AMBER if (row+col)%4==0 else CYAN)
            # glass condensation traces and interior spine
            cyl("Pod inner piston",(x,y,10),0.32,12,COPPER,16)
            for z in (5,15):
                cyl("Pod internal ring",(x,y,z),3.8,0.18,STEEL_WORN,32)
    # overhead pod umbilicals
    for row in range(3):
        for col in range(5):
            x=cx-52+col*26; y=cy+22+row*22
            cable_run([(x,y,19),(x,y,25),(x+random.uniform(-4,4),y+random.uniform(-3,3),39)],0.12,CABLE,1.5)
    # observation/control gallery
    cube("Observation gallery",(cx,cy-60,24),(110,2.0,14),STEEL,0.1)
    cube("Gallery laminated glazing",(cx,cy-61.1,25),(100,0.16,10),GLASS,0.02)
    for x in range(int(cx-48),int(cx+49),8):
        beam("Gallery mullion",(x,cy-61.3,20),(x,cy-61.3,30),0.12,STEEL_WORN)
    catwalk(cx-66,cx+66,cy-67,17,4)
    stairs(cx+60,cy-50,1,20,4,0.8,0.48,1)
    for x in range(int(cx-60),int(cx+61),20):
        floodlight(x,cy-25,45,power=1100)
    for x in (cx-68,cx+68):
        wall_service_bay(x,cy+70,4,5,7)
    industrial_door(cx,cy+75,0,22,25)
    label_panel("AWAKENING / SUBJECT ZERO",cx,cy-68,33,13,1.8,CYAN)
    
    

def build_power():
    # ---------------------- 02 POWER DISTRIBUTION ------------------------
    cx,cy=-125,0
    # Transformer hall: high-voltage busbars and three transformer bays.
    for x in (cx-80,cx+80):
        cube("Power hall shear wall",(x,cy,26),(4,190,54),CONCRETE,0.35)
    for y in (-86,86):
        cube("Power hall end wall",(cx,y,26),(164,4,54),CONCRETE,0.35)
    for x in (cx-60,cx,cx+60):
        cube("Transformer containment plinth",(x,cy,1.2),(42,65,2.4),CONCRETE_DARK,0.2)
        # transformer core, radiator banks, porcelain insulators
        cube("Transformer main tank",(x,cy,13),(24,28,22),STEEL,0.5)
        for side in (-1,1):
            for k in range(9):
                yy=cy-13+k*3.2
                cube("Transformer cooling fin",(x+side*13.2,yy,13),(2.2,1.0,18),STEEL_WORN,0.08)
        for k in range(8):
            xx=x-9+k*2.5
            cyl("Transformer porcelain bushing",(xx,cy+8,27),0.9,7,CONCRETE_LIGHT,20)
            cyl("Bushing copper terminal",(xx,cy+8,31),0.45,1.2,COPPER,16)
            cable_run([(xx,cy+8,32),(xx,cy+8,38),(xx+random.uniform(-4,4),cy+18,43)],0.12,CABLE,2)
        for z in (5,20):
            for side in (-1,1):
                cube("Transformer inspection hatch",(x+side*12.3,cy-8,z),(0.12,8,5),STEEL_WORN,0.05)
        for xx in (x-10,x+10):
            cyl("Transformer pressure gauge",(xx,cy-14,20),0.65,0.3,WHITE,24,rot=(pi/2,0,0))
            cyl("Gauge needle",(xx,cy-14.2,20),0.08,0.38,EMERGENCY,8,rot=(pi/2,0,0))
    # High-voltage switchgear rows
    for row_y in (-62,62):
        for i in range(11):
            x=cx-68+i*13.5
            cube("Switchgear cubicle",(x,row_y,7),(10,14,14),STEEL,0.18)
            cube("Switchgear door",(x,row_y-7.2 if row_y<0 else row_y+7.2,7),(8,0.22,11),STEEL_WORN,0.05)
            for k in range(4):
                cube("Switchgear vent",(x-2.5+k*1.6,row_y-7.36 if row_y<0 else row_y+7.36,10),(0.65,0.08,0.08),STEEL_BLACK,0.01)
            for z in (4,7,10):
                uv_sphere("Switchgear indicator",(x+3.2,row_y-7.42 if row_y<0 else row_y+7.42,z),(0.16,0.1,0.16),CYAN if z!=7 else AMBER)
            text_obj("HV",(x-1.4,row_y-7.42 if row_y<0 else row_y+7.42,12),0.55,YELLOW)
    # overhead copper busbars on ceramic insulators
    for y in (-42,-20,2,24,46):
        beam("High voltage busbar",(cx-76,y,40),(cx+76,y,40),0.38,COPPER)
        for x in range(int(cx-70),int(cx+71),12):
            cyl("Busbar insulator",(x,y,37.5),0.72,4,CONCRETE_LIGHT,16)
            cube("Insulator footing",(x,y,35.4),(2.0,2.0,0.5),STEEL,0.08)
    # gantry frames and warning barriers
    for x in range(int(cx-75),int(cx+76),15):
        for y in (-50,50):
            beam("Switchyard gantry column",(x,y,0),(x,y,48),0.42,STEEL_WORN)
            beam("Switchyard gantry arm",(x-5,y,46),(x+5,y,46),0.35,STEEL_WORN)
            for z in range(4,44,8):
                cube("Gantry rung",(x,y-0.3,z),(0.6,0.6,0.14),YELLOW,0.02)
    # cable trench lids, giant power conduits
    for y in (-78,78):
        cube("Cable trench",(cx,y,0.2),(155,5,0.6),STEEL_BLACK,0.06)
        for x in range(int(cx-75),int(cx+76),2):
            cube("Cable trench cover",(x,y,0.58),(1.6,4.7,0.12),STEEL_WORN,0.02)
    pipe_rack(cx-75,cx+75,-88,7,4,1.1,0.25)
    pipe_rack(cx-75,cx+75,88,7,4,1.1,0.25)
    for x in (cx-73,cx+73):
        wall_service_bay(x,cy+90,5,6,8)
        floodlight(x,cy,48,power=1600)
    industrial_door(cx+82,0,0,20,28)
    label_panel("POWER DISTRIBUTION / 13.8 kV",cx,cy-92,36,16,1.8,AMBER)
    
    

def build_plant():
    # ---------------------- 03 INITIALIZATION PLANT ----------------------
    cx,cy=75,0
    # Factory nave with massive portal frames and roof crane.
    for x in (cx-100,cx+100):
        cube("Factory nave side wall",(x,cy,31),(5,220,64),CONCRETE,0.4)
    for y in (-108,108):
        cube("Factory nave end wall",(cx,y,31),(205,5,64),CONCRETE,0.4)
    for x in range(cx-95,cx+96,20):
        beam("Factory portal column",(x,-105,0),(x,-105,58),1.0,STEEL_WORN)
        beam("Factory portal column",(x,105,0),(x,105,58),1.0,STEEL_WORN)
        beam("Factory portal roof rafter",(x,-105,58),(x,105,58),1.1,STEEL)
        for y in (-105,105):
            cube("Portal frame base plate",(x,y,1.1),(3,3,0.4),STEEL_WORN,0.1)
    # central assembly line: long, multi-stage manufacturing beds
    for lane in (-55,0,55):
        cube("Automated assembly line foundation",(cx,lane,1.8),(170,17,3.6),STEEL,0.22)
        for x in range(cx-82,cx+83,5):
            cyl("Conveyor roller",(x,lane,3.8),0.42,15,STEEL_WORN,16,rot=(pi/2,0,0))
        for side in (-1,1):
            cube("Conveyor safety rail",(cx,lane+side*8.2,5.0),(168,0.28,1.6),YELLOW,0.06)
            for x in range(cx-80,cx+81,10):
                cube("Conveyor support leg",(x,lane+side*7,0.8),(0.65,0.65,2.2),STEEL,0.08)
        # assembly stations, robotic gantries
        for x in (cx-65,cx-30,cx+15,cx+60):
            for side in (-1,1):
                beam("Robot gantry upright",(x,lane+side*10,4),(x,lane+side*10,19),0.8,STEEL_WORN)
            beam("Robot gantry crossbeam",(x,lane-10,19),(x,lane+10,19),0.75,STEEL)
            cube("Robot carriage",(x,lane,18),(5,4,2),STEEL,0.18)
            beam("Robot telescopic arm",(x,lane,17),(x+random.uniform(-4,4),lane+random.uniform(-4,4),10),0.6,COPPER)
            for k in range(3):
                cyl("Robot joint",(x,lane,17-k*2),0.95,1.0,STEEL_WORN,16,rot=(pi/2,0,0))
            # articulated end effector
            beam("Manipulator wrist",(x+2,lane,10),(x+4,lane,8),0.35,STEEL)
            for side in (-1,1):
                beam("Manipulator gripper",(x+4,lane+side*0.8,8),(x+5,lane+side*0.8,6.5),0.16,STEEL_WORN)
        # partially assembled containment capsules
        for x in (cx-48,cx-12,cx+28,cx+70):
            cube("Assembly transport pallet",(x,lane,4.5),(9,7,0.55),STEEL_WORN,0.08)
            cyl("Unfinished entity capsule",(x,lane,8),2.2,6.5,GLASS,24,edge=0)
            for z in (5,11):
                cyl("Capsule metal collar",(x,lane,z),2.7,0.7,STEEL,24)
            cyl("Capsule internal core",(x,lane,8),0.55,5.2,COPPER,16)
    # enormous overhead bridge crane, rails and hoist
    for y in (-88,88):
        beam("Crane runway girder",(cx-95,y,44),(cx+95,y,44),1.6,STEEL_WORN)
        for x in range(cx-90,cx+91,15):
            cube("Crane runway bracket",(x,y,42),(2.2,2.4,4),STEEL,0.1)
    beam("Bridge crane main beam",(cx-95,-88,49),(cx-95,88,49),2.5,STEEL)
    beam("Bridge crane main beam",(cx+95,-88,49),(cx+95,88,49),2.5,STEEL)
    for y in (-88,88):
        cube("Crane end carriage",(cx,y,49),(10,6,5),STEEL_WORN,0.2)
        for x in (cx-3,cx+3):
            cyl("Crane wheel",(x,y,46.5),1.25,1.2,STEEL,24,rot=(pi/2,0,0))
    cube("Crane trolley",(cx,0,52),(24,18,5),STEEL,0.25)
    for x in (cx-8,cx+8):
        pipe("Hoist cable",[(x,0,49),(x,0,20)],0.16,CABLE)
        cyl("Hoist drum",(x,0,48),1.2,3,STEEL_WORN,24,rot=(0,pi/2,0))
    cube("Heavy lifting spreader",(cx,0,18),(18,5,1.4),YELLOW,0.18)
    # high-level service galleries
    for y in (-98,98):
        catwalk(cx-90,cx+90,y,27,3.5)
        catwalk(cx-90,cx+90,y,39,3.0)
        for x in range(cx-85,cx+86,12):
            floodlight(x,y,57,power=950)
    # plant ventilation, process pipes and control islands
    for y in (-75,75):
        duct_run(cx-90,cx+90,y,54,3.8,STEEL)
        pipe_rack(cx-90,cx+90,y+6,44,4,1.0,0.2)
    for x in (cx-95,cx+95):
        wall_service_bay(x,0,7,6,9)
    industrial_door(cx,112,0,28,32)
    label_panel("INITIALIZATION PLANT / LINE 01–03",cx,-111,44,18,2,CYAN)
    
    

def build_security():
    # ------------------------ 04 BOOT SECURITY ---------------------------
    cx,cy=280,0
    # fortified checkpoint: layered barriers, scanner portal and control towers.
    for x in (cx-73,cx+73):
        cube("Security perimeter wall",(x,cy,22),(5,180,46),CONCRETE,0.35)
    for y in (-88,88):
        cube("Security perimeter wall",(cx,y,22),(150,5,46),CONCRETE,0.35)
    # vehicle/pedestrian inspection lanes
    for lane in (-42,0,42):
        cube("Security lane raised strip",(cx,lane,0.1),(130,10,0.25),STEEL_BLACK,0.04)
        for x in range(cx-60,cx+61,5):
            cube("Lane guidance marker",(x,lane,0.25),(2.2,0.22,0.06),YELLOW,0.01)
        # retractable bollards
        for x in (cx-52,cx-38,cx+38,cx+52):
            cyl("Hydraulic security bollard",(x,lane,1.5),0.55,3,STEEL_WORN,20)
            cyl("Bollard warning collar",(x,lane,2.6),0.57,0.35,YELLOW,20)
    # central biometric scanner portal
    for x in (cx-19,cx+19):
        cube("Scanner portal pier",(x,-4,17),(5,20,34),STEEL,0.25)
        for z in range(3,32,4):
            cube("Scanner luminous slit",(x,-14.2,z),(2.5,0.12,0.18),CYAN,0.02)
    beam("Scanner portal crown",(cx-22,-4,34),(cx+22,-4,34),3.0,STEEL_WORN,depth=20)
    for x in range(int(cx-17),int(cx+18),3):
        cyl("Scanner emitter",(x,-14.5,32),0.32,0.3,CYAN,16,rot=(pi/2,0,0))
    # armored guard towers
    for x in (cx-60,cx+60):
        for y in (-65,65):
            cube("Security observation tower base",(x,y,10),(16,16,20),CONCRETE_DARK,0.2)
            cube("Armoured glass observation booth",(x,y,23),(13,13,7),GLASS,0.12)
            cube("Tower roof armour",(x,y,27),(17,17,1.4),STEEL,0.12)
            for z in (5,15):
                for side in (-1,1):
                    cube("Tower armour plate",(x+side*8,y,z),(1,12,5),STEEL_WORN,0.08)
            cyl("Tower sensor mast",(x,y,34),0.22,12,STEEL_WORN,16)
            uv_sphere("Tower sensor dome",(x,y,40),(1.2,1.2,0.8),CYAN)
            floodlight(x,y,29,power=1800)
    # razor wire / fencing
    for y in (-80,80):
        for x in range(cx-68,cx+69,5):
            beam("Security fence post",(x,y,0),(x,y,6),0.16,STEEL_WORN)
        beam("Fence top rail",(cx-68,y,5.8),(cx+68,y,5.8),0.14,STEEL_WORN)
        for x in range(cx-68,cx+69,2):
            beam("Fence mesh diagonal",(x,y,0.2),(x+2,y,5.5),0.045,STEEL_WORN)
            beam("Fence mesh diagonal",(x,y,5.5),(x+2,y,0.2),0.045,STEEL_WORN)
        pipe("Concertina razor wire",[(cx-68,y,6.3),(cx,y,7.3),(cx+68,y,6.3)],0.12,STEEL_WORN)
    # security control room with thick glazing
    cube("Security control block",(cx,65,16),(52,28,32),CONCRETE_DARK,0.3)
    cube("Control room observation glazing",(cx,49.5,20),(38,0.25,12),GLASS,0.04)
    for x in range(cx-17,cx+18,5):
        beam("Control room glazing mullion",(x,49.3,14),(x,49.3,26),0.12,STEEL_WORN)
    for x in range(cx-22,cx+23,8):
        cube("Control room facade light",(x,49.1,29),(3,0.25,0.25),AMBER,0.03)
    for x in (cx-20,cx,cx+20):
        wall_service_bay(x,79,3,5,7)
    industrial_door(cx,-91,0,25,29)
    label_panel("BOOT SECURITY / ACCESS CONTROL",cx,-84,37,16,1.8,AMBER)
    
    

def build_control():
    # ------------------------- 05 BOOT CONTROL ---------------------------
    cx,cy=440,0
    # Monumental command hall, elevated core and concentric machinery.
    for x in (cx-60,cx+60):
        cube("Control hall side pier",(x,cy,34),(6,160,68),CONCRETE,0.4)
    for y in (-78,78):
        cube("Control hall end wall",(cx,y,34),(125,6,68),CONCRETE,0.4)
    # tiered circular dais
    for radius,z,depth,mat in [(38,1.2,2.4,CONCRETE_DARK),(32,2.8,1.0,STEEL),(26,3.8,0.8,STEEL_WORN),(18,5.0,1.6,STEEL)]:
        cyl("Boot control concentric platform",(cx,cy,z),radius,depth,mat,96)
    for ring in (22,29,35):
        for i in range(96):
            a=2*pi*i/96
            cube("Concentric status light",(cx+ring*cos(a),cy+ring*sin(a),5.3),(0.8,0.18,0.07),CYAN if i%8 else AMBER,0.01,rot=(0,0,a))
    # central boot core: armored spindle and concentric rings
    cyl("Primary boot core lower housing",(cx,cy,14),13,17,STEEL,64)
    for z,r in [(7,15),(12,14),(20,12),(24,10)]:
        cyl("Core armour collar",(cx,cy,z),r,1.4,STEEL_WORN,64)
    cyl("Core luminous glass chamber",(cx,cy,30),7.2,12,GLASS,48,edge=0)
    cyl("Core inner energy column",(cx,cy,30),2.0,17,CYAN,32)
    for i in range(16):
        a=2*pi*i/16
        x=cx+10*cos(a); y=cy+10*sin(a)
        beam("Core radial support",(x,y,8),(x,y,39),0.7,STEEL_WORN)
        pipe("Core coolant line",[(x,y,10),(x*0.98+cx*0.02,y*0.98,25),(cx+7*cos(a),cy+7*sin(a),36)],0.16,COPPER)
    # giant radial control arms and overhead crown
    for i in range(8):
        a=2*pi*i/8
        x1=cx+14*cos(a); y1=cy+14*sin(a)
        x2=cx+47*cos(a); y2=cy+47*sin(a)
        beam("Radial control bridge",(x1,y1,12),(x2,y2,12),2.3,STEEL)
        beam("Radial bridge outer pylon",(x2,y2,0),(x2,y2,52),1.4,STEEL_WORN)
        for z in (8,20,32,44):
            cube("Pylon maintenance collar",(x2,y2,z),(2.5,2.5,0.7),YELLOW if z==20 else STEEL,0.08)
        cable_run([(x1,y1,22),(x2,y2,30),(x2,y2,48)],0.18,CABLE,2)
    # suspended circular gantry
    for i in range(32):
        a=2*pi*i/32
        x=cx+48*cos(a); y=cy+48*sin(a)
        beam("Control crown radial spoke",(cx,cy,60),(x,y,60),0.45,STEEL_WORN)
    cyl("Suspended command crown",(cx,cy,60),48,1.6,STEEL,96)
    for i in range(64):
        a=2*pi*i/64
        x=cx+48*cos(a); y=cy+48*sin(a)
        cube("Crown perimeter indicator",(x,y,61),(1.1,0.22,0.1),AMBER if i%8==0 else CYAN,0.01,rot=(0,0,a))
    # command consoles in a semi-circle
    for i in range(11):
        a=pi*0.12+pi*0.76*i/10
        x=cx+43*cos(a); y=cy-43*sin(a)
        cube("Boot control console pedestal",(x,y,5),(7,4,7),STEEL,0.15)
        cube("Console sloped display",(x,y-1.8,8.7),(6.5,0.22,2.4),GLASS,0.06,rot=(math.radians(-18),0,0))
        for k in range(5):
            cube("Console key",(x-2+k, y-2.0,7.3),(0.55,0.16,0.12),YELLOW if k==0 else STEEL_WORN,0.025)
        for k in range(3):
            uv_sphere("Console status lamp",(x-2+k*1.8,y-2.0,9.6),(0.13,0.08,0.13),CYAN if k%2 else AMBER)
    # massive terminal wall and blast gate
    cube("Boot control terminal wall",(cx,72,34),(110,4,66),STEEL,0.4)
    for i in range(13):
        x=cx-52+i*8.5
        cube("Terminal vertical display",(x,69.7,35),(6.4,0.18,31),GLASS,0.08)
        for z in range(23,48,4):
            cube("Terminal data line",(x,69.55,z),(4.7,0.05,0.12),CYAN if (i+z)%3 else AMBER,0.01)
    industrial_door(cx,-82,0,30,38)
    label_panel("BOOT CONTROL / CORE AUTHORITY",cx,-70,47,18,2,AMBER)
    # control hall ceiling structure
    for x in range(cx-55,cx+56,11):
        beam("Control hall roof girder",(x,-72,64),(x,72,64),0.9,STEEL_WORN)
    for y in (-65,65):
        catwalk(cx-52,cx+52,y,42,3.2)
        for x in range(cx-50,cx+51,13):
            floodlight(x,y,62,power=1300)
    
    

def build_transit():
    # -------------------- TRANSIT CORRIDORS / THRESHOLDS -----------------
    # Each connection is a real architectural threshold with pressure doors.
    def transit_link(x1,x2,y=0,width=28,height=24):
        length=x2-x1
        cx=(x1+x2)/2
        cube("Transit corridor floor",(cx,y,0),(length,width,0.8),FLOOR,0.12)
        for side in (-1,1):
            cube("Transit corridor wall",(cx,y+side*width/2, height/2),(length,2,height),CONCRETE,0.2)
            for x in range(int(x1+8),int(x2),12):
                cube("Corridor wall reinforcement",(x,y+side*(width/2-1.2),height/2),(1.2,1.2,height+1),STEEL_WORN,0.08)
                for z in range(4,height,5):
                    cube("Corridor guide strip",(x,y+side*(width/2-1.9),z),(0.16,0.08,2.8),CYAN,0.02)
        for x in range(int(x1+5),int(x2),10):
            beam("Corridor ceiling rib",(x,y-width/2, height),(x,y+width/2,height),0.65,STEEL)
            floodlight(x,y,height-1,power=450)
        duct_run(x1,x2,y-4,height-3,2.0,STEEL)
        pipe_rack(x1,x2,y+5,height-4,2,0.85,0.13)
        for x in (x1+2,x2-2):
            industrial_door(x,y,0,width*0.6,height*0.75)
    
    transit_link(-225,-210,0,26,22)
    transit_link(-40,-25,0,28,24)
    transit_link(180,205,0,26,24)
    transit_link(355,375,0,26,26)
    # exposed utility bridges between districts
    for y in (-145,145):
        catwalk(-390,500,y,20,4)
        truss_span(-390,500,y,25,5,10)
        for x in range(-380,501,20):
            cable_run([(x,y,31),(x+10,y,34),(x+20,y,31)],0.07,CABLE,0.8)
    
    

def build_details():
    # ---------------------- MICRO DETAIL PASS ----------------------------
    # Add structural bolts, access panels, pipes, conduits and local clutter.
    # These repeated details establish scale and make structures feel assembled.
    for x in range(-390,501,18):
        for y in (-300,300):
            cube("Perimeter service cabinet",(x,y,2.5),(3,2,5),STEEL,0.12)
            cube("Cabinet door",(x,y-1.08,2.6),(2.5,0.12,3.8),STEEL_WORN,0.04)
            for z in (1.5,2.5,3.5):
                uv_sphere("Cabinet status LED",(x+0.8,y-1.18,z),(0.09,0.06,0.09),CYAN if z!=2.5 else AMBER)
    # Dense overhead cable bundles spanning the entire complex.
    for bundle in range(8):
        y=-180+bundle*32
        z=56+random.uniform(-5,10)
        pts=[(-410,y,z),(-250,y+random.uniform(-5,5),z+random.uniform(-2,2)),
             (-80,y+random.uniform(-5,5),z),(100,y+random.uniform(-5,5),z+3),
             (300,y+random.uniform(-5,5),z),(500,y,z-2)]
        pipe("Overhead bundled trunk cable",pts,random.uniform(0.09,0.18),CABLE,2)
        for x in range(-380,481,30):
            cube("Cable tray hanger",(x,y,z+2),(0.25,1.0,3),STEEL_WORN,0.03)
    # Large utility risers at district boundaries.
    for x in (-220,-35,190,360):
        for y in (-130,130):
            for k in range(4):
                xx=x+k*1.6
                pipe("Vertical utility riser",[(xx,y,0),(xx,y,20),(xx+random.uniform(-1,1),y,48),(xx,y,70)],0.34 if k==0 else 0.2,COPPER if k==0 else STEEL_WORN)
                for z in range(5,70,10):
                    cube("Riser clamp",(xx,y,z),(1.2,1.2,0.3),STEEL,0.05)
    # Scattered maintenance carts, tool chests, drums and cable reels.
    for i in range(max(18, int(55 * CFG["detail_density"]))):
        x=random.uniform(-400,490); y=random.choice([-1,1])*random.uniform(100,290)
        if random.random()<0.45:
            cube("Mobile maintenance tool chest",(x,y,1.1),(2.6,1.5,2.0),STEEL,0.12)
            for z in (0.6,1.2,1.8):
                cube("Tool chest drawer",(x,y-0.78,z),(2.2,0.08,0.42),STEEL_WORN,0.04)
        else:
            cyl("Industrial cable reel",(x,y,1.3),1.2,0.7,STEEL_WORN,24,rot=(pi/2,0,0))
            cyl("Reel hub",(x,y-0.42,1.3),0.3,0.9,COPPER,16,rot=(pi/2,0,0))
    # Pipe elbows, expansion joints and support hangers in long runs.
    for y in (-290,290):
        pipe_rack(-400,500,y,12,5,1.25,0.22)
        duct_run(-400,500,y+8,30,3.2,STEEL)
        for x in range(-390,501,15):
            beam("Pipe rack portal upright",(x,y,0),(x,y,34),0.5,STEEL_WORN)
            beam("Pipe rack cross member",(x-2,y,33),(x+2,y,33),0.35,STEEL)
    # Marked walkways and painted safety boundaries
    for x in (-385,-220,-35,190,360,495):
        cube("Yellow safety boundary",(x,0,0.02),(0.22,600,0.035),YELLOW,0.005)
    for y in (-295,295):
        hazard_stripe(-400,y,0.05,800,"X")
    # access ladders on prominent structural walls
    for x in (-390,-210,-25,190,365,490):
        for y in (-295,295):
            beam("Vertical access ladder rail",(x-0.6,y,0),(x-0.6,y,24),0.13,STEEL_WORN)
            beam("Vertical access ladder rail",(x+0.6,y,0),(x+0.6,y,24),0.13,STEEL_WORN)
            for z in range(1,24):
                cube("Access ladder rung",(x,y,z),(1.3,0.16,0.12),STEEL_WORN,0.025)
    # Atmospheric steam leaks: small emissive warning beacons and vent stacks.
    for i in range(max(10, int(28 * CFG["detail_density"]))):
        x=random.uniform(-390,490); y=random.choice([-1,1])*random.uniform(120,280)
        cyl("Steam vent stack",(x,y,3),0.65,6,STEEL,20)
        cyl("Vent stack rim",(x,y,6.1),0.9,0.35,STEEL_WORN,20)
        uv_sphere("Vent status beacon",(x,y,6.6),(0.18,0.18,0.22),AMBER if i%4==0 else CYAN)
    # Practical warning lights on pillars and door frames.
    for x in range(-390,500,22):
        for y in (-305,305):
            cube("Wall warning light housing",(x,y,12),(1.2,0.5,0.8),STEEL,0.08)
            cube("Wall warning light lens",(x,y-0.28,12),(0.8,0.08,0.35),AMBER if x%3 else EMERGENCY,0.03)
    
    

def build_lighting():
    # ------------------------- LIGHTING / ATMOSPHERE ----------------------
    # A large, physically motivated cool industrial ambience with warm pools.
    world = bpy.data.worlds.new("Subterranean industrial atmosphere") if not bpy.data.worlds else bpy.data.worlds[0]
    scene.world=world; world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(0.055,0.075,0.095,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=0.22
    # Broad cool fill from the roof opening / industrial skylights.
    area_light("Cavern ambient softbox",(-100,-180,130),(0,0,0),180000,(0.58,0.70,0.82),150)
    area_light("Far cavern fill",(280,180,110),(100,0,10),125000,(0.42,0.55,0.72),120)
    area_light("Warm sodium bounce",(-100,200,65),(-100,0,5),45000,(1.0,0.52,0.22),90)
    # Stronger district-specific practical pools.
    for x,y,z,power in [(-300,-10,45,18000),(-125,0,50,26000),(75,0,55,36000),(280,0,45,24000),(440,0,60,30000)]:
        area_light("District overhead softbox",(x,y,z),(x,y,0),power,(0.64,0.76,0.92),28)
    # Slight atmospheric fog volume in the cavern for light shafts and distance falloff.
    fogmat=bpy.data.materials.new("Atmosphere | subtle industrial haze")
    fogmat.use_nodes=True
    nodes=fogmat.node_tree.nodes; links=fogmat.node_tree.links
    nodes.clear()
    out=nodes.new("ShaderNodeOutputMaterial")
    vol=nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value=(0.52,0.61,0.68,1)
    vol.inputs["Density"].default_value=0.0035
    vol.inputs["Anisotropy"].default_value=0.35
    links.new(vol.outputs["Volume"],out.inputs["Volume"])
    # Volume domain is deliberately large and low density.
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0,48))
    fog=bpy.context.object; fog.name="Atmospheric haze volume"; fog.dimensions=(820,610,125)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    fog.data.materials.append(fogmat)
    

def build_camera():
    global main_cam
    # ----------------------------- CAMERA --------------------------------
    def camera(name, loc, target, lens=35):
        d=bpy.data.cameras.new(name); d.lens=lens
        o=bpy.data.objects.new(name,d); bpy.context.collection.objects.link(o)
        o.location=loc; point_at(o,target); return o
    
    main_cam=camera("Hero | Boot Sector establishing shot",(720,-1040,690),(40,0,16),CFG["camera_lens"])
    scene.camera=main_cam
    # Secondary cameras for focused architectural renders.
    if CFG["create_interior_cameras"]:
        cams=[
            ("Awakening Chamber | interior",(-420,-210,105),(-300,0,16),24),
            ("Power Distribution | interior",(-260,-230,100),(-125,0,18),24),
            ("Initialization Plant | interior",(-10,-260,115),(75,0,22),25),
            ("Boot Security | interior",(120,-230,90),(280,0,15),26),
            ("Boot Control | interior",(540,-240,110),(440,0,25),24),
        ]
        for name,loc,target,lens in cams:
            camera(name,loc,target,lens)
    

def build_output():
    # ------------------------------ OUTPUT --------------------------------
    # Render settings suitable for a cinematic still; reduce samples for preview.
    scene.render.image_settings.file_format="PNG"
    scene.render.filepath="//The_Boot_Sector_Hero.png"
    scene.render.resolution_x=CFG["resolution_x"]
    scene.render.resolution_y=CFG["resolution_y"]
    scene.render.resolution_percentage=CFG["render_scale"]
    scene.render.film_transparent=False
    scene.cycles.use_denoising=True
    # compositor: restrained glare, no game-like neon bloom
    scene.use_nodes=True
    tree=scene.node_tree; tree.nodes.clear()
    rl=tree.nodes.new("CompositorNodeRLayers")
    gl=tree.nodes.new("CompositorNodeGlare"); gl.glare_type="FOG_GLOW"; gl.threshold=2.2; gl.quality="HIGH"; gl.size=7
    comp=tree.nodes.new("CompositorNodeComposite")
    tree.links.new(rl.outputs["Image"],gl.inputs["Image"])
    tree.links.new(gl.outputs["Image"],comp.inputs["Image"])
    # Select hero camera and save.
    for o in bpy.context.selected_objects: o.select_set(False)
    main_cam.select_set(True); bpy.context.view_layer.objects.active=main_cam
    # The complete scene is saved once at the end of the script.
    print("The Boot Sector generated. Hero camera:", main_cam.name)
    print("Saved:", bpy.path.abspath(CFG["save_file"]))
    print("Render with: blender -b The_Boot_Sector.blend -o //The_Boot_Sector_Hero -F PNG -f 1")
    

# -------------------------- COMPLETE BUILD -----------------------------
def run_build_step(label, function):
    print("\n[BOOT SECTOR] " + label + " ...", flush=True)
    function()
    print("[BOOT SECTOR] " + label + " complete | objects: " + str(len(scene.objects)), flush=True)

run_build_step("01/10 Cavern shell", build_environment)
run_build_step("02/10 District floors and main spine", build_spine)
run_build_step("03/10 Awakening Chamber", build_awakening)
run_build_step("04/10 Power Distribution", build_power)
run_build_step("05/10 Initialization Plant", build_plant)
run_build_step("06/10 Boot Security", build_security)
run_build_step("07/10 Boot Control", build_control)
run_build_step("08/10 Transit corridors", build_transit)
run_build_step("09/10 Industrial micro-details", build_details)
run_build_step("10/10 Lighting and cameras", lambda: (build_lighting(), build_camera(), build_output()))
scene = bpy.context.scene

# EEVEE preview settings keep interactive viewport and preview rendering responsive.
# Blender engine identifiers vary between releases/builds.
available_engines = {item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items}
if "BLENDER_EEVEE_NEXT" in available_engines:
    scene.render.engine = "BLENDER_EEVEE_NEXT"
elif "BLENDER_EEVEE" in available_engines:
    scene.render.engine = "BLENDER_EEVEE"
else:
    scene.render.engine = "BLENDER_WORKBENCH"
scene.render.resolution_x=1600
scene.render.resolution_y=900
scene.render.resolution_percentage=60
scene.render.image_settings.file_format="PNG"
scene.render.filepath="//The_Boot_Sector_preview.png"
scene.render.image_settings.color_mode="RGBA"
scene.render.film_transparent=False
if hasattr(scene,"eevee"): scene.eevee.taa_render_samples=16
out=bpy.path.abspath("//The_Boot_Sector.blend")
bpy.ops.wm.save_as_mainfile(filepath=out)
print("COMPLETE SCENE GENERATED | objects:", len(scene.objects), "| saved:", out, flush=True)
print("Render: blender -b The_Boot_Sector.blend -o //The_Boot_Sector_Hero -F PNG -f 1", flush=True)
