bl_info = {
    "name": "Orami Multiview Assembly",
    "author": "Panorama / Orami",
    "version": (1, 0, 0),
    "blender": (4, 3, 0),
    "location": "View3D > Sidebar > Orami 3D",
    "description": "Import locally reconstructed meshes, create orthographic views, inspect topology, and arrange named parts.",
    "category": "Import-Export",
}
import bpy, bmesh, math, json
from pathlib import Path
from bpy.props import StringProperty, EnumProperty, FloatProperty
from bpy_extras.io_utils import ImportHelper
from mathutils import Vector

def meshes_selected(context):
    ms=[o for o in context.selected_objects if o.type=='MESH']
    return ms or [o for o in context.scene.objects if o.type=='MESH']

def world_bounds(objects):
    pts=[o.matrix_world@Vector(x) for o in objects for x in o.bound_box]
    if not pts: raise ValueError("No meshes to inspect")
    lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)))
    hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
    return (lo+hi)/2,hi-lo

class ORAMI_OT_import(bpy.types.Operator,ImportHelper):
    bl_idname="orami.import_mesh";bl_label="Import Local GLB / OBJ"
    filter_glob:StringProperty(default="*.glb;*.gltf;*.obj",options={'HIDDEN'})
    def execute(self,context):
        path=Path(self.filepath)
        if not path.is_file(): self.report({'ERROR'},"File not found");return {'CANCELLED'}
        old=set(context.scene.objects)
        if path.suffix.lower() in {'.glb','.gltf'}:bpy.ops.import_scene.gltf(filepath=str(path))
        elif path.suffix.lower()=='.obj':bpy.ops.wm.obj_import(filepath=str(path))
        else:self.report({'ERROR'},"Unsupported local mesh file");return {'CANCELLED'}
        objs=[o for o in context.scene.objects if o not in old]
        coll=bpy.data.collections.new("ORAMI Reconstructed Assembly");context.scene.collection.children.link(coll)
        for o in objs:
            for c in list(o.users_collection):c.objects.unlink(o)
            coll.objects.link(o)
        self.report({'INFO'},f"Imported {len(objs)} independently editable objects")
        return {'FINISHED'}

class ORAMI_OT_cameras(bpy.types.Operator):
    bl_idname="orami.create_views";bl_label="Create 8 Orthographic Cameras"
    def execute(self,context):
        objects=meshes_selected(context)
        try:center,size=world_bounds(objects)
        except ValueError as e:self.report({'ERROR'},str(e));return {'CANCELLED'}
        distance=max(size)*3
        col=bpy.data.collections.get("ORAMI Review Cameras")
        if col is None:col=bpy.data.collections.new("ORAMI Review Cameras");context.scene.collection.children.link(col)
        for a in range(0,360,45):
            n=f"ORAMI View {a:03d}deg";o=bpy.data.objects.get(n)
            if o is None:
                cam=bpy.data.cameras.new(n);o=bpy.data.objects.new(n,cam);col.objects.link(o)
            r=math.radians(a);o.location=center+Vector((math.sin(r),-math.cos(r),0))*distance
            o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
            o.data.type='ORTHO';o.data.ortho_scale=max(size)*1.12
        return {'FINISHED'}

class ORAMI_OT_validate(bpy.types.Operator):
    bl_idname="orami.validate_topology";bl_label="Validate Assembly"
    def execute(self,context):
        records=[]
        for o in meshes_selected(context):
            bm=bmesh.new();bm.from_mesh(o.data)
            records.append({"object":o.name,"vertices":len(bm.verts),"faces":len(bm.faces),"open_edges":sum(e.is_boundary for e in bm.edges),"nonmanifold_edges":sum(not e.is_manifold and not e.is_boundary for e in bm.edges)})
            bm.free()
        t=bpy.data.texts.get("ORAMI Topology Report") or bpy.data.texts.new("ORAMI Topology Report");t.clear();t.write(json.dumps(records,indent=2))
        self.report({'INFO'},f"Checked {len(records)} meshes; see ORAMI Topology Report")
        return {'FINISHED'}

class ORAMI_OT_explode(bpy.types.Operator):
    bl_idname="orami.explode_assembly";bl_label="Explode Selected Parts"
    amount:FloatProperty(default=.35,min=0.0,max=2.0)
    def execute(self,context):
        objects=meshes_selected(context)
        if not objects:return {'CANCELLED'}
        center,size=world_bounds(objects)
        for o in objects:
            if "orami_original_location" not in o:o["orami_original_location"]=list(o.location)
            if o.parent:continue
            objcenter=sum((o.matrix_world@Vector(v) for v in o.bound_box),Vector())/8
            d=objcenter-center
            if d.length>1e-7:o.location=Vector(o["orami_original_location"])+d.normalized()*max(size)*self.amount
        return {'FINISHED'}

class ORAMI_OT_restore(bpy.types.Operator):
    bl_idname="orami.restore_assembly";bl_label="Restore Original Placement"
    def execute(self,context):
        for o in context.scene.objects:
            if "orami_original_location" in o:o.location=Vector(o["orami_original_location"]);del o["orami_original_location"]
        return {'FINISHED'}

class ORAMI_PT_panel(bpy.types.Panel):
    bl_label="Orami Multiview Assembly";bl_idname="ORAMI_PT_multiview";bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='Orami 3D'
    def draw(self,context):
        l=self.layout;l.operator("orami.import_mesh");l.operator("orami.create_views");l.operator("orami.validate_topology");l.operator("orami.explode_assembly");l.operator("orami.restore_assembly")
CLASSES=(ORAMI_OT_import,ORAMI_OT_cameras,ORAMI_OT_validate,ORAMI_OT_explode,ORAMI_OT_restore,ORAMI_PT_panel)
def register():
    for c in CLASSES:bpy.utils.register_class(c)
def unregister():
    for c in reversed(CLASSES):bpy.utils.unregister_class(c)
if __name__=='__main__':register()
