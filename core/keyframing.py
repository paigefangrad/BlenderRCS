
from bpy.types import Object, ActionChannelbag
from .baking import AnimationBake
from .utils import get_activation_at_frame, get_decendants

DATA_PATH = '["rcs_activation"]'

def keyframe_bake(bake: AnimationBake, thrusters: dict[str, Object], keyframe_children: bool = False) -> None:
    """keyframe thrusters' rcs_activation property"""

    _remove_old_keyframes(thrusters, keyframe_children)
    _ensure_unique_animation_slot(thrusters)

    for sample in bake.samples:
        for thruster_id, thruster_obj in thrusters.items():

            activation = get_activation_at_frame(
                thruster_id=thruster_id, frame=sample.motion.frame, bake=bake)

            thruster_obj["rcs_activation"] = activation

            thruster_obj.keyframe_insert(
                data_path=DATA_PATH,
                frame=sample.motion.frame
            )

            if keyframe_children:
                for child in get_decendants(thruster_obj):
                    child["rcs_activation"] = activation

                    child.keyframe_insert(
                        data_path=DATA_PATH,
                        frame=sample.motion.frame
                    )


def _remove_old_keyframes(thrusters: dict[str, Object], keyframe_children: bool = False) -> None:
    for thruster in thrusters.values():

        _remove_anim_data(thruster)

        if keyframe_children:
           for child in get_decendants(thruster):
                _remove_anim_data(child)
        

def _remove_anim_data(obj: Object) -> None:
    if obj.animation_data and obj.animation_data.action:
        action = obj.animation_data.action
        for slot in action.slots:
            channelbag: ActionChannelbag = action.layers[0].strips[0].channelbag(slot) # type: ignore
             
            if channelbag is None:
                continue
            
            for fc in list(channelbag.fcurves):
                if fc.data_path == DATA_PATH:
                    channelbag.fcurves.remove(fc)


# fix for thrusters copied via alt-d sharing animation keyframes despite BlenderRCS treating them as individual thrusters
def _ensure_unique_animation_slot(thrusters: dict[str, Object]) -> None:
    for thruster in thrusters.values():
        anim_data = thruster.animation_data

        if anim_data is None or anim_data.action is None:
            return

        slot = anim_data.action_slot

        if slot is None:
            return

        if len(slot.users()) > 1:
            anim_data.action_slot = slot.duplicate()
