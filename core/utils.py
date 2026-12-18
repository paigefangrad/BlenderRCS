from __future__ import annotations
import bpy

from bisect import bisect_right
from bpy.types import Context, Object
from typing import Generator, Literal, TYPE_CHECKING


if TYPE_CHECKING:
    from .baking import AnimationBake
    from ..solver.pipeline import PipelineSample


class SelectSpacecraft(bpy.types.Operator):
    bl_idname = 'rcs.select_spacecraft'
    bl_label = 'selects an object\'s spacecraft parent, if it has one.'
    bl_description = bl_label

    def execute(self, context: Context) -> set[Literal['RUNNING_MODAL'] | Literal['CANCELLED'] | Literal['FINISHED'] | Literal['PASS_THROUGH'] | Literal['INTERFACE']]:
        if context.active_object is None:
            return {'CANCELLED'}

        for parent in get_parents(context.active_object):
            if parent.rcs_spacecraft.is_spacecraft:
                bpy.ops.object.select_all(action='DESELECT')
                context.view_layer.objects.active = parent
                parent.select_set(True)
                return {'FINISHED'}

        self.report(
            {'ERROR'},
            message="This object has no spacecraft parent"
        )
        return {'CANCELLED'}


def get_decendants(obj: Object) -> Generator[Object, ..., None]:
    for child in obj.children:
        yield child
        yield from get_decendants(child)


def get_parents(obj: Object) -> Generator[Object, ..., None]:
    if obj.parent:
        yield obj.parent
        yield from get_parents(obj.parent)


def get_thruster_objs(spacecraft_obj: Object) -> dict[str, Object]:
    thrusters: dict[str, Object] = dict()

    for obj in get_decendants(spacecraft_obj):
        if obj.rcs_thruster.is_thruster:
            thrusters[obj.rcs_thruster.stable_id] = obj
    return thrusters


def get_activation_at_frame(thruster_id: str, frame: float, bake: AnimationBake) -> float:
    """gets the thruster's activation at a given frame, for a given bake"""
    samples = bake.samples

    if not samples:
        return 0.0

    frames = [sample.motion.frame for sample in samples]

    if frame <= frames[0] or frame >= frames[-1]:
        return 0.0

    index = bisect_right(frames, frame)

    prev_sample: PipelineSample = samples[index - 1]
    current_sample = samples[index] if len(samples) >= index else prev_sample

    start = prev_sample.motion.frame
    current = current_sample.motion.frame

    factor = (frame - start) / (current - start)
    a = prev_sample.allocation.activations.get(thruster_id, 0.0)
    b = current_sample.allocation.activations.get(thruster_id, 0.0)

    return a + (b - a) * factor


def set_scene_time(scene: bpy.types.Scene, frame: float) -> None:
    """set blender's frame, including fractional"""
    whole_frame = int(frame // 1)
    subframe = frame - whole_frame
    scene.frame_set(frame=whole_frame, subframe=subframe)


_CLASSES = (
    SelectSpacecraft,
)


def register():
    for cls in _CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
