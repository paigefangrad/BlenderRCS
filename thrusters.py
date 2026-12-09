import bpy
import uuid

from typing import Literal
from mathutils import Vector
from bpy.types import Context, Operator, Object
from .models import ThrusterData, CenterOfMassData, SpacecraftData
from .solver.allocation import build_allocation_matrix
from .baking import bake_animation
from .visualization import toggle_thruster_visualization
from .utils import get_decendants, get_parents


def collect_spacecraft(spacecraft: Object) -> SpacecraftData:

  errors = []

  if not spacecraft.spacecraft.is_spacecraft:
    raise SpacecraftConfigurationError(f"{spacecraft.name} is not an RCS spacecraft")

  spacecraft_id = spacecraft.spacecraft.stable_id
  mass_kg = spacecraft.spacecraft.mass_kg

  if not spacecraft_id:
    errors.append("Spacecraft missing ID")
  if not mass_kg:
    errors.append("Spacecraft missing mass")

  thrusters = {}
  center_of_mass = None

  # check if we are the child of a spacecraft
  for obj in get_parents(spacecraft):
    if obj.spacecraft.is_spacecraft:
      errors.append("Spacecraft is inside another spacecraft")

  has_extra_com = False
  has_other_spacecraft = False

  try:
    for obj in get_decendants(spacecraft):
      # discover thruster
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

        position, exhaust_direction = get_relative_transform(spacecraft, obj)

        if props.thrust_newtons <= 0:
          errors.append(f"thruster '{obj.name}' has no positive thrust value")
          continue

        thrusters[thruster_id] = ThrusterData(
          id=thruster_id,
          position=(position.x, position.y, position.z),
          exhaust_direction=(exhaust_direction.x, exhaust_direction.y, exhaust_direction.z),
          thrust_newtons=props.thrust_newtons,
          enabled=props.enabled,
        )

      # discover center of mass
      elif obj.com.is_com:
        if center_of_mass is not None and not has_extra_com:
          errors.append("More than one center of mass")
          has_extra_com = True
          continue

        com_id = obj.com.stable_id
        position, _exhaust_direction = get_relative_transform(spacecraft, obj)
        center_of_mass = CenterOfMassData(
          id=com_id,
          position=(position.x, position.y, position.z)
        )

      #discover other spacecraft
      elif obj.spacecraft.is_spacecraft and not has_other_spacecraft:
        errors.append("Contains another spacecraft")
        has_other_spacecraft = True

  except Exception as exc:
    import traceback

    traceback.print_exc()

    errors.append(
      f"Unexpected error while processing spacecraft: "
      f"{type(exc).__name__}: {exc}"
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
    mass_kg = mass_kg,
    inertia_diagonal=(
      spacecraft.spacecraft.inertia_x,
      spacecraft.spacecraft.inertia_y,
      spacecraft.spacecraft.inertia_z,
    ),
    center_of_mass=center_of_mass,
    thrusters=thrusters
  )

  return data


def get_relative_transform(spacecraft: Object, obj: Object) -> tuple[Vector, Vector]:

  relative_matrix = spacecraft.matrix_world.inverted() @ obj.matrix_world

  position, rotation, _scale = relative_matrix.decompose()
  # exhaust_direction = (rotation @ Vector((0.0, 0.0, -1.0))).normalized()
  exhaust_direction = rotation @ Vector((0.0, 0.0, 1.0))
  exhaust_direction = exhaust_direction.normalized()

  return position, exhaust_direction

# def get_relative_transform(spacecraft, obj):
  depsgraph = bpy.context.evaluated_depsgraph_get()

  spacecraft_eval = spacecraft.evaluated_get(depsgraph)
  obj_eval = obj.evaluated_get(depsgraph)

  relative_matrix = (
    spacecraft_eval.matrix_world.inverted_safe()
    @ obj_eval.matrix_world
  )

  position, rotation, _scale = relative_matrix.decompose()

  return position, rotation

class SpacecraftConfigurationError(Exception):
  """Raised when a spacecraft hierarchy or settings are invalid."""


_CLASSES = (
)

def register():
  for cls in _CLASSES:
    bpy.utils.register_class(cls)


def unregister():
  for cls in reversed(_CLASSES):
    bpy.utils.unregister_class(cls)
