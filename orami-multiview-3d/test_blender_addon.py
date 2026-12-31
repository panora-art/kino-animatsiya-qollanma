import bpy,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import blender_addon as a
a.register()
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.mesh.primitive_cube_add(size=2)
assert bpy.ops.orami.create_views()=={'FINISHED'}
assert len([o for o in bpy.context.scene.objects if o.type=='CAMERA' and o.name.startswith('ORAMI View')])==8
assert bpy.ops.orami.validate_topology()=={'FINISHED'}
assert 'open_edges' in bpy.data.texts.get("ORAMI Topology Report").as_string()
assert bpy.ops.orami.explode_assembly()=={'FINISHED'}
assert bpy.ops.orami.restore_assembly()=={'FINISHED'}
a.unregister();print('BLENDER ADDON PASS')
