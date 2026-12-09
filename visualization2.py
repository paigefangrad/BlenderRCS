import bpy
import gpu

from mathutils import Vector
from bpy.types import Object
from bisect import bisect_right
from baking import AnimationBake
from bpy.types import Scene, Object
from dataclasses import dataclass
from gpu_extras.batch import batch_for_shader
from .solver.pipeline import PipelineSample

_drawn_bakes: dict[str, BakeToDraw]

LINE_LENGTH = 3.0


@dataclass(frozen=True)
class BakeToDraw:
  bake: AnimationBake
  thruster_objs: dict[str, Object]


def draw_thrusters():
  if len(_drawn_bakes) is 0:
    return

  """GPU Viewport callback function"""
  scene: Scene = bpy.context.scene

  frame = scene.frame_current + scene.frame_subframe

  # depsgraph = bpy.context.evaluated_depsgraph_get()

  shader = gpu.shader.from_builtin('UNIFORM_COLOR')

  gpu.state.depth_test_set('LESS_EQUAL')
  gpu.state.line_width_set(3.0)

  try:
    for bake_to_draw in _drawn_bakes.values(): #type: BakeToDraw
      for thruster_id, thruster_obj in bake_to_draw.thruster_objs.items(): #type: str, Object
        if thruster_obj is None:
          continue 

        activation = get_activation_at_frame(thruster_id, frame, bake_to_draw.bake)

        if activation < 0.001:
          continue

        matrix = thruster_obj.matrix_world
        origin = matrix.translation.copy()

        exhaust_direction: Vector = (
          matrix.to_quaternion() @ Vector((0.0, 0.0, 1.0))
        ).normalized()

        # endpoint: Vector = origin + exhaust_direction * (
        #   LINE_LENGTH * activation
        # )
        endpoint = origin + exhaust_direction * (
                LINE_LENGTH * activation
            )
        
        batch = batch_for_shader(
          shader,
          'LINES',
          {
            "pos": [
              origin,
              endpoint
            ]
          }, # type: ignore
        )

        shader.bind()
        shader.uniform_float("color", activation_color(activation))
        batch.draw(shader)

  finally:
    gpu.state.line_width_set(1.0)
    gpu.state.depth_test_set('NONE')



def get_activation_at_frame(thruster_id: str, frame: float, bake: AnimationBake) -> float:
  samples = bake.samples

  if not samples:
    return 0.0

  frames = [sample.motion.frame for sample in samples]

  if frame < frames[0] or frame > frames[-1]:
    return 0.0

  index = bisect_right(frames, frame)

  prev_sample: PipelineSample = samples[index - 1]
  current_sample = samples[index]

  start = prev_sample.motion.frame
  current = current_sample.motion.frame

  factor = (frame - start) / (current - start)
  a = prev_sample.allocation.activations.get(thruster_id, 0.0)
  b = current_sample.allocation.activations.get(thruster_id, 0.0)

  return a + (b - a) * factor


def activation_color(activation):
    """Blue at zero, green at half, red at maximum."""
    return (
        activation,
        1.0 - abs(2.0 * activation - 1.0),
        1.0 - activation,
        1.0,
    )

