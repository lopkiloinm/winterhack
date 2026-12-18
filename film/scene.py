import bpy as b, os, math
from mathutils import Vector
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='BLENDER_EEVEE_NEXT';s.eevee.taa_render_samples=5
s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=96
s.render.fps=24;s.frame_end=192
s.world=b.data.worlds.new('Midnight');s.world.color=(.005,.008,.014)
b.ops.import_scene.gltf(filepath=os.path.abspath('scope.glb'))
parts=list(b.context.selected_objects);assert len(parts)==3
for obj in parts:
    bev=obj.modifiers.new('Precision chamfer','BEVEL');bev.width=.022;bev.segments=3
    obj.modifiers.new('Smooth','WEIGHTED_NORMAL')
    for f,z in [(1,0),(100,{'iris':1.28,'focus':.64,'barrel':0}[obj.name]),(192,0)]:
        obj.location.z=z;obj.keyframe_insert('location',frame=f)

def material(name,color,emission=0):
    m=b.data.materials.new(name);m.use_nodes=True
    n=m.node_tree.nodes.get('Principled BSDF').inputs;n['Base Color'].default_value=(*color,1);n['Metallic'].default_value=.85;n['Roughness'].default_value=.18;n['Emission Color'].default_value=(*color,1);n['Emission Strength'].default_value=emission;return m
amber=material('Signal',(1,.065,.005),4);glass=material('Sapphire',(.023,.095,.19));silver=material('Scale',(.45,.6,.75),.4)
b.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=64,radius=.98,location=(0,0,.15));lens=b.context.object;lens.scale.z=.4;lens.data.materials.append(glass);b.ops.object.shade_smooth()
for radius,z,parent in [(1.47,.17,'barrel'),(.85,.68,'iris'),(.7,.40,'barrel')]:
    b.ops.mesh.primitive_torus_add(major_radius=radius,minor_radius=.009,major_segments=128,location=(0,0,z));o=b.context.object;o.data.materials.append(amber);o.parent=b.data.objects[parent]
for i in range(120):
    a=i*math.pi/60;b.ops.mesh.primitive_cube_add(size=1,location=(1.17*math.cos(a),1.17*math.sin(a),.401));o=b.context.object;o.scale=(.19 if i%5==0 else .09,.014,.008);o.rotation_euler.z=a;o.data.materials.append(silver);o.parent=b.data.objects['focus']
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
for pos,color,power in [((3,-4,5),(.6,.8,1),850),((-4,2,3),(1,.28,.08),750),((0,4,4),(.68,.83,1),1200),((-3,-3,-1),(.2,.47,1),900)]:
    b.ops.object.light_add(type='AREA',location=pos);l=b.context.object;l.data.energy=power;l.data.color=color;l.data.shape='RECTANGLE';l.data.size=5;l.data.size_y=.65;aim(l,(0,0,0))
b.ops.object.camera_add();cam=b.context.object;s.camera=cam;cam.data.lens=48;cam.data.shift_x=-.195
for f,pos,z in [(1,(3,-4,3.4),.2),(96,(6,-6,4),.85),(192,(-.35,-2.4,7.6),.25)]:
    cam.location=pos;aim(cam,(0,0,z));cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_euler',frame=f)
s.render.filepath=os.path.abspath('public/eevee/')+'/';s.frame_set(1);b.ops.wm.save_as_mainfile(filepath=os.path.abspath('Rival.blend'))
