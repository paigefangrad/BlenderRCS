import bpy
from bpy.types import Operator, Object, Context

from typing import Literal
from ..core.keyframing import keyframe_bake, remove_old_keyframes
from ..core.baking import BakeError
from ..core.utils import get_decendants, get_thruster_objs
from ..core import thrusters, baking, visualization

from ..data.models import SpacecraftData
from ..data.persistence import save_bake, load_bake
from ..core.thrusters import SpacecraftConfigurationError
from ..solver import allocation


class RCS_OT_bake_craft(Operator):
    bl_idname = 'rcs.bake_craft'
    bl_label = 'rcs.bake_craft'
    bl_description = "bake out thruster firings for the current animation settings."
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context: Context) -> set[Literal['RUNNING_MODAL'] | Literal['CANCELLED'] | Literal['FINISHED'] | Literal['PASS_THROUGH'] | Literal['INTERFACE']]:
        spacecraft_object = context.active_object
        if spacecraft_object is None:
            self.report(
                {'ERROR'},
                message="No spacecraft selected"
            )
            return {'CANCELLED'}

        try:
            spacecraft_data = thrusters.collect_spacecraft(spacecraft_object)
        except SpacecraftConfigurationError as err:
            self.report({'ERROR'}, message=f"Invalid configuration: {err}")
            return {'CANCELLED'}

        allocation_data = allocation.build_allocation_matrix(spacecraft_data)

        external_force = context.scene.gravity if spacecraft_object.rcs_spacecraft.use_scene_gravity else (0.0, 0.0, 0.0)
        try:
            bake = baking.bake_animation(
                scene=context.scene,
                spacecraft_object=spacecraft_object,
                spacecraft_data=spacecraft_data,
                allocation_matrix=allocation_data,
                external_force=external_force,
                start_frame=spacecraft_object.rcs_spacecraft.bake_frame_start,
                end_frame=spacecraft_object.rcs_spacecraft.bake_frame_end,
            )
        except BakeError as err:
            self.report(
                {'ERROR'},
                message=f"{err}: {err.__cause__}",
            )
            return {'CANCELLED'}

        keyframe_bake(bake, get_thruster_objs(spacecraft_object))

        save_bake(bake, spacecraft_object.rcs_spacecraft.stable_id)

        visualization.add_or_update_craft(spacecraft_object, bake)

        return {'FINISHED'}


class RCS_OT_check_craft(Operator):
    bl_idname = "rcs.check_craft"
    bl_label = "rcs.check_craft"
    bl_description = "checks if the selected craft posesses all the components required for a bake."

    def execute(self, context: Context) -> set[Literal['RUNNING_MODAL'] | Literal['CANCELLED'] | Literal['FINISHED'] | Literal['PASS_THROUGH'] | Literal['INTERFACE']]:
        if context.object is None:
            self.report(
                {"ERROR"},
                message="no ship selected"
            )
            return {'CANCELLED'}

        spacecraft_object: Object = context.object
        try:
            spacecraft_data: SpacecraftData = thrusters.collect_spacecraft(
                spacecraft_object)

        except SpacecraftConfigurationError as err:
            self.report(
                {'ERROR'},
                message=f"Invalid configuraton: {err}",
            )
            return {'CANCELLED'}

        self.report(
            {'INFO'},
            message=f"Configuration pass: {len(spacecraft_data.thrusters)} thrusters found, center of mass found"
        )

        return {'FINISHED'}


class RCS_OT_toggle_visualization(bpy.types.Operator):
    bl_idname = "rcs.toggle_visualization"
    bl_label = "rcs.toggle_visualization"
    bl_description = "Toggles editor visualization of thruster firings."

    def execute(self, context: Context) -> set[Literal['RUNNING_MODAL'] | Literal['CANCELLED'] | Literal['FINISHED'] | Literal['PASS_THROUGH'] | Literal['INTERFACE']]:
        spacecraft_object = context.active_object
        if spacecraft_object is None or not spacecraft_object.rcs_spacecraft.is_spacecraft:
            self.report({'ERROR'}, message="No spacecraft selected")
            return {'CANCELLED'}

        if visualization.is_drawing_craft_thrusters(spacecraft_object):
            visualization.remove_craft(spacecraft_object)
        else:
            try:
                bake, _metadata = load_bake(spacecraft_object.rcs_spacecraft.stable_id)
            except FileNotFoundError:
                self.report(
                    {'ERROR'},
                    message="craft does not have a valid bake to visualize."
                )
                return {'CANCELLED'}

            visualization.add_or_update_craft(spacecraft_object, bake)

        return {'FINISHED'}


class RCS_OT_set_thruster_strength(bpy.types.Operator):
    bl_idname = "rcs.set_thruster_strength"
    bl_label = "rcs.set_thruster_strength"
    bl_description = "Sets the strength of all thrusters."
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context: Context) -> set[Literal['RUNNING_MODAL'] | Literal['CANCELLED'] | Literal['FINISHED'] | Literal['PASS_THROUGH'] | Literal['INTERFACE']]:
        spacecraft_object = context.active_object

        settings = context.scene.rcs_settings

        updated_thruster_count: int = 0
       
        for child in get_decendants(spacecraft_object):
            if child.rcs_thruster and child.rcs_thruster.is_thruster:
                child.rcs_thruster.thrust_newtons = settings.thrust_set_field
                updated_thruster_count += 1

        self.report(
            {'INFO'},
            message=f"Updated {updated_thruster_count} thrusters"
        )

        return {'FINISHED'}
    
    @classmethod
    def poll(cls, context: Context) -> bool:
        return context.active_object is not None and context.active_object.rcs_spacecraft.is_spacecraft



_CLASSES = (
    RCS_OT_check_craft,
    RCS_OT_bake_craft,
    RCS_OT_toggle_visualization,
    RCS_OT_set_thruster_strength,
)


def register():
    for cls in _CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
