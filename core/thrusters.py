import uuid
import bpy

from mathutils import Vector
from bpy.types import Object
from ..data.models import ThrusterData, CenterOfMassData, SpacecraftData
from .utils import get_decendants, get_parents, set_scene_time


def collect_spacecraft(spacecraft: Object, frame: float = 0.0) -> SpacecraftData:
    """Builds the SpacecraftData for a given frame, or 0.0 if not given"""

    errors = []

    if not spacecraft.rcs_spacecraft.is_spacecraft:
        raise SpacecraftConfigurationError(
            f"{spacecraft.name} is not an RCS spacecraft")

    spacecraft_id = spacecraft.rcs_spacecraft.stable_id
    mass_kg = spacecraft.rcs_spacecraft.mass_kg

    if not spacecraft_id:
        errors.append("Spacecraft missing ID")
    if not mass_kg:
        errors.append("Spacecraft missing mass")

    thrusters = {}
    center_of_mass = None
    depsgraph = bpy.context.evaluated_depsgraph_get()

    # check if we are the child of a spacecraft
    for obj in get_parents(spacecraft):
        if obj.rcs_spacecraft.is_spacecraft:
            errors.append("Spacecraft is inside another spacecraft")

    has_extra_com = False
    has_other_spacecraft = False

    scene: bpy.types.Scene = bpy.context.scene
    original_frame = scene.frame_current
    original_subframe = scene.frame_subframe

    try:
        set_scene_time(scene, frame)
        
        for obj in get_decendants(spacecraft):
            obj = obj.evaluated_get(depsgraph)
            # discover thruster
            # obj = obj.evaluated_get(depsgraph)
            if obj.rcs_thruster.is_thruster:
                props = obj.rcs_thruster
                thruster_id = props.stable_id

                if not thruster_id:
                    errors.append(f"Thruster {obj.name} is missing ID")
                    continue

                # duplicated thrusters share an ID, give them a new one if dupe is found
                if thruster_id in thrusters:
                    props.stable_id = str(uuid.uuid4())
                    thruster_id = props.stable_id

                position, exhaust_direction = _get_relative_transform(
                    spacecraft, obj)

                if props.thrust_newtons <= 0:
                    errors.append(
                        f"thruster '{obj.name}' has no positive thrust value")
                    continue

                thrusters[thruster_id] = ThrusterData(
                    id=thruster_id,
                    position=(position.x, position.y, position.z),
                    exhaust_direction=(
                        exhaust_direction.x, exhaust_direction.y, exhaust_direction.z),
                    thrust_newtons=props.thrust_newtons,
                    enabled=props.enabled,
                )

            # discover center of mass
            elif obj.rcs_com.is_com:
                if center_of_mass is not None and not has_extra_com:
                    errors.append("More than one center of mass")
                    has_extra_com = True
                    continue

                com_id = obj.rcs_com.stable_id
                position, _exhaust_direction = _get_relative_transform(
                    spacecraft, obj)
                center_of_mass = CenterOfMassData(
                    id=com_id,
                    position=(position.x, position.y, position.z)
                )

            # discover other spacecraft
            elif obj.rcs_spacecraft.is_spacecraft and not has_other_spacecraft:
                errors.append("Contains another spacecraft")
                has_other_spacecraft = True

    except Exception as exc:
        import traceback

        traceback.print_exc()

        errors.append(
            f"Unexpected error while processing spacecraft: "
            f"{type(exc).__name__}: {exc}"
        )
    
    finally:
        scene.frame_set(
            original_frame, subframe=original_subframe
        )

    if center_of_mass is None:
        errors.append("No center of mass found")

    if not thrusters:
        errors.append("No thrusters found")

    if errors:
        raise SpacecraftConfigurationError(
            " - ".join(errors)
        )

    data = SpacecraftData(
        id=spacecraft_id,
        mass_kg=mass_kg,
        inertia_diagonal=(
            spacecraft.rcs_spacecraft.inertia_x,
            spacecraft.rcs_spacecraft.inertia_y,
            spacecraft.rcs_spacecraft.inertia_z,
        ),
        center_of_mass=center_of_mass,
        thrusters=thrusters
    )

    return data


def _get_relative_transform(spacecraft: Object, obj: Object) -> tuple[Vector, Vector]:

    relative_matrix = spacecraft.matrix_world.inverted() @ obj.matrix_world

    position, rotation, _scale = relative_matrix.decompose()
    exhaust_direction = rotation @ Vector((0.0, 0.0, 1.0))
    exhaust_direction = exhaust_direction.normalized()

    return position, exhaust_direction


class SpacecraftConfigurationError(Exception):
    """Raised when a spacecraft hierarchy or settings are invalid."""
