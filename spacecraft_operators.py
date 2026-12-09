import bpy
from bpy.types import Operator, Object, Context
from .models import SpacecraftData
from . import thrusters
from . import baking
from .persistence import save_bake, load_bake
from .thrusters import SpacecraftConfigurationError
from .solver import allocation
from .visualization import toggle_thruster_visualization
# from .visualization2 import toggle_thruster_visualization

from typing import Literal
    
class RCS_OT_bake_craft(Operator):
  bl_idname='rcs.bake_craft'
  bl_label='rcs.bake_craft'
  bl_description="bake out thruster firings for the current animation settings."
  bl_options={'INTERNAL', 'UNDO'}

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
    bake = baking.bake_animation(
      scene=context.scene,
      spacecraft_object=spacecraft_object,
      spacecraft_data=spacecraft_data,
      allocation_matrix=allocation_data,
      start_frame=0.0,
      end_frame=290.0,
    )

    save_bake(bake, spacecraft_object.spacecraft.stable_id)

    return {'FINISHED'}


class RCS_OT_check_craft(Operator):
  bl_idname="rcs.check_craft"
  bl_label="rcs.check_craft"
  bl_description="checks if the selected craft posesses all the components required for a bake."
  bl_options={'INTERNAL', 'UNDO'}

  def execute(self, context: Context) -> set[Literal['RUNNING_MODAL'] | Literal['CANCELLED'] | Literal['FINISHED'] | Literal['PASS_THROUGH'] | Literal['INTERFACE']]:
    if context.object is None:
      self.report(
        {"ERROR"},
        message="no ship selected"
      )
      return {'CANCELLED'}

    spacecraft_object: Object = context.object
    try:
      spacecraft_data: SpacecraftData = thrusters.collect_spacecraft(spacecraft_object)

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

  def execute(self, context: Context) -> set[Literal['RUNNING_MODAL'] | Literal['CANCELLED'] | Literal['FINISHED'] | Literal['PASS_THROUGH'] | Literal['INTERFACE']]:
    spacecraft_object = context.active_object
    if spacecraft_object is None or not spacecraft_object.spacecraft.is_spacecraft:
      self.report({'ERROR'}, message="No spacecraft selected")
      return {'CANCELLED'}

    bake, _metadata =  load_bake(spacecraft_object.spacecraft.stable_id)
    toggle_thruster_visualization(spacecraft_object, bake)

    return {'FINISHED'}


_CLASSES = (
  RCS_OT_check_craft,
  RCS_OT_bake_craft,
  RCS_OT_toggle_visualization,
)

def register():
  for cls in _CLASSES:
    bpy.utils.register_class(cls)


def unregister():
  for cls in reversed(_CLASSES):
    bpy.utils.unregister_class(cls)

