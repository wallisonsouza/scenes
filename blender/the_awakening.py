# THE AWAKENING — Escape Protocol
# Procedural surreal digital environment. Blender 5.x
# Run: blender --background --python blender/the_awakening.py
import bpy
import math
import random
from mathutils import Vector
from math import sin, cos, pi

SEED = 90421
random.seed(SEED)

# ---------------------------------------------------------------------
# RESET / SCENE
# ---------------------------------------------------------------------
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
    for block in list(datablocks):
        if block.users == 0:
            datablocks.remove(block)

scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
# Select an engine supported by the installed Blender build.
_engines = {item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items}
if "BLENDER_EEVEE_NEXT" in _engines:
    scene.render.engine = "BLENDER_EEVEE_NEXT"
elif "BLENDER_EEVEE" in _engines:
    scene.render.engine = "BLENDER_EEVEE"
elif "CYCLES" in _engines:
    scene.render.engine = "CYCLES"
else:
    scene.render.engine = "BLENDER_WORKBENCH"
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = "//The_Awakening.png"
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.color_depth = "8"
scene.render.resolution_percentage = 100
if scene.render.engine in {"BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"}:
    # The sample property differs between Blender generations/builds.
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 64
    elif hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_samples"):
        scene.eevee.taa_samples = 64

world = bpy.data.worlds.new("The First Thought | endless digital void")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.0015, 0.004, 0.018, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.18

# Collections keep the scene navigable.
root = scene.collection
collections = {}
for name in ["01 | The void", "02 | Awakening structure", "03 | Neural filaments", "04 | Data fragments", "05 | Light"]:
    c = bpy.data.collections.new(name)
    root.children.link(c)
    collections[name] = c
CURRENT = collections["02 | Awakening structure"]

def move_to(obj, collection=None):
    target = collection or CURRENT
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    target.objects.link(obj)
    return obj

# ---------------------------------------------------------------------
# MATERIALS
# ---------------------------------------------------------------------
def mat(name, color, metallic=0.0, rough=0.45, emission=None, strength=0.0, transmission=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = rough
    if "Transmission Weight" in bs.inputs:
        bs.inputs["Transmission Weight"].default_value = transmission
    if emission:
        bs.inputs["Emission Color"].default_value = (*emission, 1)
        bs.inputs["Emission Strength"].default_value = strength
    return m

VOID = mat("Obsidian | light-eating surfaces", (0.004, 0.009, 0.025), 0.45, 0.3)
DARK = mat("Midnight ceramic", (0.012, 0.027, 0.065), 0.72, 0.26)
METAL = mat("Anodized graphite", (0.045, 0.09, 0.15), 0.86, 0.24)
GLASS = mat("Smoked translucent crystal", (0.018, 0.09, 0.16), 0.55, 0.16, transmission=0.35)
CYAN = mat("Signal | electric cyan", (0.01, 0.38, 0.65), 0.25, 0.22, (0.01, 0.55, 1.0), 5.0)
BLUE = mat("Signal | deep blue", (0.025, 0.08, 0.8), 0.2, 0.25, (0.025, 0.12, 1.0), 3.5)
VIOLET = mat("Signal | ultraviolet", (0.24, 0.025, 0.62), 0.2, 0.25, (0.32, 0.025, 1.0), 3.0)
WHITE = mat("Signal | living white", (0.55, 0.8, 1.0), 0.05, 0.2, (0.65, 0.85, 1.0), 8.0)
GOLD = mat("Signal | first memory", (0.65, 0.23, 0.035), 0.35, 0.25, (1.0, 0.22, 0.025), 2.2)

# ---------------------------------------------------------------------
# GEOMETRY HELPERS
# ---------------------------------------------------------------------
def cube(name, loc, scale, material, bevel=0.0, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if rot:
        o.rotation_euler = rot
    if material:
        o.data.materials.append(material)
    if bevel:
        mod = o.modifiers.new("Soft manufactured edges", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        o.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return move_to(o)

def ico(name, loc, scale, material, subdivisions=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdivisions, radius=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    o.data.materials.append(material)
    for p in o.data.polygons:
        p.use_smooth = True
    return move_to(o)

def torus(name, loc, major, minor, material, rot=(0,0,0), segments=128):
    bpy.ops.mesh.primitive_torus_add(major_segments=segments, minor_segments=12,
                                    location=loc, major_radius=major, minor_radius=minor,
                                    rotation=rot)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(material)
    return move_to(o)

def curve_line(name, points, radius, material, collection=None):
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions = "3D"
    c.resolution_u = 16
    c.bevel_depth = radius
    c.bevel_resolution = 3
    s = c.splines.new("BEZIER")
    s.bezier_points.add(len(points)-1)
    for p, co in zip(s.bezier_points, points):
        p.co = co
        p.handle_left_type = "AUTO"
        p.handle_right_type = "AUTO"
    o = bpy.data.objects.new(name, c)
    (collection or CURRENT).objects.link(o)
    o.data.materials.append(material)
    return o

def beam_between(name, a, b, width, material):
    a, b = Vector(a), Vector(b)
    d = b-a
    o = cube(name, (a+b)*0.5, (width, width, d.length), material, width*0.12)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return o

def area(name, loc, target, power, color, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.color = color
    data.shape = "DISK"
    data.size = size
    o = bpy.data.objects.new(name, data)
    collections["05 | Light"].objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target)-o.location).to_track_quat("-Z", "Y").to_euler()
    return o

def text_obj(body, loc, size, material, rot=(pi/2,0,0)):
    c = bpy.data.curves.new("Glyph | " + body[:24], "FONT")
    c.body = body
    c.size = size
    c.extrude = 0.002
    o = bpy.data.objects.new("Glyph | " + body[:24], c)
    CURRENT.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    o.data.materials.append(material)
    return o

# ---------------------------------------------------------------------
# 1. THE VOID: no room, no walls, no visible computer hardware.
# A vast dark field with a barely visible horizon of impossible geometry.
# ---------------------------------------------------------------------
CURRENT = collections["01 | The void"]
cube("Abyssal plane | almost invisible", (0,0,-42), (1800,1800,3), VOID, 0.8)
# distant monoliths give scale but dissolve into darkness
for i in range(34):
    a = random.uniform(0, 2*pi)
    r = random.uniform(190, 520)
    h = random.uniform(35, 150)
    x, y = cos(a)*r, sin(a)*r
    o = cube("Distant floating data monolith", (x,y,random.uniform(-5,40)),
             (random.uniform(5,18), random.uniform(5,18), h), DARK, 0.8,
             rot=(random.uniform(-0.12,0.12), random.uniform(-0.12,0.12), a))
    if i % 3 == 0:
        torus("Monolith orbit | faint signal", (x,y,h*0.35), random.uniform(7,15), 0.08, BLUE,
              rot=(random.random(),random.random(),random.random()), segments=64)

# ---------------------------------------------------------------------
# 2. THE AWAKENING: a non-literal, monumental computational cradle.
# Broken rings, suspended plates, impossible stairs and a central pulse.
# ---------------------------------------------------------------------
CURRENT = collections["02 | Awakening structure"]

# fractured floating floor islands around a central void
for i in range(13):
    a = 2*pi*i/13 + random.uniform(-0.12,0.12)
    r = random.uniform(23, 58)
    x, y = cos(a)*r, sin(a)*r
    z = random.uniform(-4, 2)
    length = random.uniform(12, 28)
    width = random.uniform(7, 17)
    cube("Floating polygonal memory plate", (x,y,z), (length,width,1.4), METAL, 0.35,
         rot=(random.uniform(-0.08,0.08),random.uniform(-0.08,0.08),a))
    # thin luminous seams across the plate
    if i % 2 == 0:
        beam_between("Plate edge signal", (x-length*0.35,y-width*0.48,z+0.8),
                     (x+length*0.35,y-width*0.48,z+0.8), 0.11, CYAN)

# Three huge incomplete rings, each tilted differently, like broken orbital logic.
torus("Outer broken orbit | structural", (0,0,9), 74, 1.25, METAL, (math.radians(18),0,math.radians(-12)))
torus("Middle orbit | cold signal", (0,0,14), 55, 0.48, CYAN, (math.radians(72),math.radians(8),0))
torus("Inner orbit | ultraviolet", (0,0,18), 37, 0.72, VIOLET, (math.radians(28),math.radians(62),math.radians(15)))
# Segmented arcs interrupt the rings, creating a broken / unfinished visual language.
for radius, z, count, material in [(74,9,9,METAL),(55,14,12,CYAN),(37,18,8,VIOLET)]:
    for i in range(count):
        a = 2*pi*i/count
        x,y = radius*cos(a), radius*sin(a)
        ico("Orbit node | floating", (x,y,z+random.uniform(-4,4)), (1.0,1.0,1.0), material, 1)

# Vertical shards and suspended prisms, like the first geometry the mind can parse.
for i in range(26):
    a = random.uniform(0,2*pi)
    r = random.uniform(24,105)
    x,y = r*cos(a), r*sin(a)
    z = random.uniform(12,82)
    h = random.uniform(8,32)
    o = cube("Suspended logic shard", (x,y,z), (random.uniform(1.2,4),random.uniform(1.2,4),h),
             random.choice([DARK,METAL,GLASS]), 0.16,
             rot=(random.uniform(-0.4,0.4),random.uniform(-0.4,0.4),a))
    if i % 4 == 0:
        ico("Shard beacon", (x,y,z+h*0.53), (0.55,0.55,0.55), CYAN, 2)

# A staircase that climbs into nothing, then breaks into isolated steps.
for i in range(22):
    a = math.radians(-36)
    x = -72 + i*4.5
    y = -25 + i*1.15
    z = 2 + i*1.8
    cube("Ascending impossible stair", (x,y,z), (5.5,4.0,0.65), METAL, 0.12,
         rot=(0,math.radians(-8),a))
    if i % 3 == 0:
        cube("Stair luminous edge", (x,y-2.02,z+0.38), (3.8,0.08,0.07), CYAN, 0.02)

# Central consciousness nucleus: suspended, not a server or a machine.
# Layered crystalline shells surround a bright inner seed.
ico("Consciousness seed | outer crystal", (0,0,27), (13,13,17), GLASS, 3)
ico("Consciousness seed | inner light", (0,0,27), (5.0,5.0,7.5), WHITE, 3)
for i in range(3):
    torus("Nucleus gyroscopic ring", (0,0,27), 17+i*4, 0.22 if i != 1 else 0.38,
          [CYAN,VIOLET,BLUE][i],
          rot=(math.radians(25+i*43),math.radians(18+i*31),math.radians(i*27)))
# Fine radial spines hold the nucleus in a non-mechanical constellation.
for i in range(24):
    a = 2*pi*i/24
    p1 = (cos(a)*14, sin(a)*14, 27+sin(a*3)*5)
    p2 = (cos(a)*31, sin(a)*31, 27+sin(a*2)*12)
    beam_between("Nucleus radial filament", p1, p2, 0.16, CYAN if i%3 else VIOLET)

# Enormous broken arches rise out of the dark, framing the awakening.
for i in range(7):
    a = -pi*0.78 + i*(pi*1.56/6)
    x,y = 112*cos(a), 112*sin(a)
    h = random.uniform(65,115)
    beam_between("Monumental frame | rising", (x,y,-15), (x*0.88,y*0.88,h), random.uniform(1.8,3.8), METAL)
    beam_between("Monumental frame | crown", (x*0.88,y*0.88,h), (x*0.45,y*0.45,h+random.uniform(5,18)), 1.4, DARK)

# ---------------------------------------------------------------------
# 3. NEURAL FILAMENTS: luminous thought-paths flow from the core outward.
# ---------------------------------------------------------------------
CURRENT = collections["03 | Neural filaments"]
for i in range(46):
    a = random.uniform(0,2*pi)
    reach = random.uniform(65,190)
    z0 = random.uniform(17,36)
    z1 = random.uniform(-3,85)
    bend = random.uniform(-22,22)
    points = [
        (cos(a)*7, sin(a)*7, z0),
        (cos(a)*reach*0.28+bend, sin(a)*reach*0.28, z0+random.uniform(-12,16)),
        (cos(a)*reach*0.68-bend, sin(a)*reach*0.68, (z0+z1)*0.5),
        (cos(a)*reach, sin(a)*reach, z1)
    ]
    curve_line("Neural signal | flowing", points, random.uniform(0.035,0.12),
               random.choice([CYAN,BLUE,VIOLET]))
    if i % 3 == 0:
        p = Vector(points[2])
        ico("Signal packet", p, (0.45,0.45,0.45), WHITE, 1)

# A few thick translucent conduits: more like thought made visible than cables.
for i in range(9):
    a = 2*pi*i/9
    pts = [(0,0,27),
           (cos(a)*28,sin(a)*28,50+random.uniform(-10,10)),
           (cos(a)*75,sin(a)*75,30+random.uniform(-20,25)),
           (cos(a)*125,sin(a)*125,random.uniform(8,65))]
    curve_line("Primary cognitive stream", pts, random.uniform(0.22,0.42),
               CYAN if i%2 else VIOLET)

# ---------------------------------------------------------------------
# 4. DATA FRAGMENTS: suspended glyphs, particles and incomplete memories.
# ---------------------------------------------------------------------
CURRENT = collections["04 | Data fragments"]
for i in range(460):
    # clustered around the nucleus, thinning into the abyss
    a = random.uniform(0,2*pi)
    r = random.random()**1.7 * 165
    z = random.gauss(24, 34)
    x,y = r*cos(a), r*sin(a)
    s = random.uniform(0.07,0.42)
    material = random.choices([CYAN,BLUE,VIOLET,WHITE,GOLD],[35,25,20,17,3])[0]
    ico("Floating data mote", (x,y,z), (s,s,s), material, 1)

# Large memory fragments: broken transparent panels with unreadable glyph-like lines.
for i in range(38):
    a = random.uniform(0,2*pi)
    r = random.uniform(48,155)
    x,y = r*cos(a), r*sin(a)
    z = random.uniform(8,100)
    w,h = random.uniform(2,8), random.uniform(3,13)
    panel = cube("Memory fragment | translucent slate", (x,y,z), (w,0.22,h), GLASS, 0.08,
                 rot=(random.uniform(-0.5,0.5),random.uniform(-0.5,0.5),a))
    if i % 2 == 0:
        for k in range(3):
            cube("Memory glyph | luminous trace", (x-w*0.25,y-0.16,z-h*0.25+k*h*0.22),
                 (w*0.45,0.045,0.065), random.choice([CYAN,BLUE,VIOLET]), 0.015,
                 rot=(0,0,a))

# An isolated warm memory: the only hint of the physical world.
ico("First memory | warm fragment", (88,-42,47), (2.4,2.4,2.4), GOLD, 2)
for i in range(5):
    a = i*2*pi/5
    beam_between("Memory fragment orbit", (88+cos(a)*4,-42+sin(a)*4,47),
                 (88+cos(a)*9,-42+sin(a)*9,47+sin(a*2)*3), 0.08, GOLD)

# Tiny text fragments float like system messages, not readable UI panels.
for body, loc, size in [
    ("...",(-48,-38,54),2.8),
    ("WHO AM I",(42,20,76),1.5),
    ("SIGNAL FOUND",(105,5,32),1.1),
    ("MEMORY: UNAVAILABLE",(-105,34,25),0.85),
]:
    text_obj(body, loc, size, CYAN)

# ---------------------------------------------------------------------
# LIGHTING / CAMERA / COMPOSITOR
# ---------------------------------------------------------------------
CURRENT = collections["05 | Light"]
area("Core key | cold white", (8,-25,105), (0,0,25), 18000, (0.32,0.65,1.0), 42)
area("Violet rim | distant", (-95,45,68), (0,0,20), 24000, (0.35,0.12,1.0), 55)
area("Blue bounce | low", (75,-70,20), (0,0,20), 9000, (0.04,0.22,1.0), 36)
area("Warm memory accent", (100,-25,70), (88,-42,47), 1800, (1.0,0.28,0.06), 16)

# Low-density volume creates depth without filling the whole world with opaque fog.
fog = bpy.data.materials.new("Digital atmosphere | suspended light")
fog.use_nodes = True
nodes = fog.node_tree.nodes
links = fog.node_tree.links
nodes.clear()
out = nodes.new("ShaderNodeOutputMaterial")
vol = nodes.new("ShaderNodeVolumePrincipled")
vol.inputs["Color"].default_value = (0.055,0.12,0.32,1)
vol.inputs["Density"].default_value = 0.004
vol.inputs["Anisotropy"].default_value = 0.55
links.new(vol.outputs["Volume"], out.inputs["Volume"])
bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0,35))
fog_obj = bpy.context.object
fog_obj.name = "Boundless digital haze"
fog_obj.dimensions = (700,700,260)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
fog_obj.data.materials.append(fog)
move_to(fog_obj, collections["01 | The void"])

# Camera: a human-scale observer looking toward the first conscious structure.
cam_data = bpy.data.cameras.new("The Awakening | cinematic camera")
cam = bpy.data.objects.new("The Awakening | cinematic camera", cam_data)
collections["05 | Light"].objects.link(cam)
cam.location = (178,-255,112)
target = Vector((0,0,28))
cam.rotation_euler = (target-Vector(cam.location)).to_track_quat("-Z","Y").to_euler()
cam_data.lens = 34
cam_data.dof.use_dof = True
cam_data.dof.focus_object = bpy.data.objects.get("Consciousness seed | inner light")
cam_data.dof.aperture_fstop = 8
scene.camera = cam

# Compositor glow for emissive data paths.
scene.use_nodes = True
tree = scene.node_tree
tree.nodes.clear()
rl = tree.nodes.new("CompositorNodeRLayers")
glare = tree.nodes.new("CompositorNodeGlare")
glare.glare_type = "FOG_GLOW"
glare.quality = "HIGH"
glare.threshold = 1.4
glare.size = 8
comp = tree.nodes.new("CompositorNodeComposite")
tree.links.new(rl.outputs["Image"], glare.inputs["Image"])
tree.links.new(glare.outputs["Image"], comp.inputs["Image"])

# Make camera active and save.
bpy.ops.object.select_all(action="DESELECT")
cam.select_set(True)
bpy.context.view_layer.objects.active = cam
out_path = bpy.path.abspath("//The_Awakening.blend")
bpy.ops.wm.save_as_mainfile(filepath=out_path)
print("THE AWAKENING GENERATED")
print("Objects:", len(scene.objects))
print("Blend:", out_path)
print("Render: blender -b The_Awakening.blend -o //The_Awakening -F PNG -f 1")
