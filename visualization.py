import bpy
import gpu

from bisect import bisect_right
from mathutils import Vector
from gpu_extras.batch import batch_for_shader
from bpy.types import Object
from .utils import get_decendants


_draw_handler = None
_draw_state = None



def get_activation_at_frame(bake, frame, thruster_id):
    """Interpolate a thruster's activation at an arbitrary frame."""

    samples = bake.samples

    if not samples:
        return 0.0

    frames = [sample.motion.frame for sample in samples]

    if frame <= frames[0]:
        return samples[0].allocation.activations.get(thruster_id, 0.0)

    if frame >= frames[-1]:
        return samples[-1].allocation.activations.get(thruster_id, 0.0)

    index = bisect_right(frames, frame)

    previous = samples[index - 1]
    following = samples[index]

    start = previous.motion.frame
    end = following.motion.frame

    factor = (frame - start) / (end - start)

    a = previous.allocation.activations.get(thruster_id, 0.0)
    b = following.allocation.activations.get(thruster_id, 0.0)

    return a + (b - a) * factor


def activation_color(activation):
    """Blue at zero, green at half, red at maximum."""

    return (
        activation,
        1.0 - abs(2.0 * activation - 1.0),
        1.0 - activation,
        1.0,
    )


def draw_thrusters():
    """GPU viewport drawing callback."""

    if _draw_state is None:
        return

    bake = _draw_state["bake"]
    thrusters = _draw_state["thrusters"]
    line_length = _draw_state["line_length"]

    scene = bpy.context.scene
    frame = scene.frame_current + scene.frame_subframe

    depsgraph = bpy.context.evaluated_depsgraph_get()

    shader = gpu.shader.from_builtin('UNIFORM_COLOR')

    gpu.state.depth_test_set('LESS_EQUAL')
    gpu.state.line_width_set(3.0)

    try:
        for thruster_id, obj in thrusters.items():

            activation = get_activation_at_frame(
                bake,
                frame,
                thruster_id,
            )

            if activation <= 0.001:
                continue

            evaluated = obj.evaluated_get(depsgraph)
            matrix = evaluated.matrix_world

            origin = matrix.translation.copy()

            # Local Z is the exhaust direction.
            direction = (
                matrix.to_quaternion()
                @ Vector((0.0, 0.0, 1.0))
            ).normalized()

            endpoint = origin + direction * (
                line_length * activation
            )

            batch = batch_for_shader(
                shader,
                'LINES',
                {
                    "pos": [
                        origin,
                        endpoint,
                    ]
                },
            )

            shader.bind()
            shader.uniform_float(
                "color",
                activation_color(activation),
            )

            batch.draw(shader)
    except:
        return{'CANCELLED'}

    finally:
        gpu.state.line_width_set(1.0)
        gpu.state.depth_test_set('NONE')


def stop_thruster_visualization():
    """Remove the viewport drawing handler."""

    global _draw_handler, _draw_state

    if _draw_handler is not None:
        bpy.types.SpaceView3D.draw_handler_remove(
            _draw_handler,
            'WINDOW',
        )

    _draw_handler = None
    _draw_state = None

    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()


def toggle_thruster_visualization(
    spacecraft,
    bake,
    line_length=5.0,
):
    """
    Toggle the thruster overlay.

    Calling this again removes the existing overlay.
    """

    global _draw_handler, _draw_state

    # If already running, turn it off.
    if _draw_handler is not None:
        stop_thruster_visualization()
        return False

    thrusters = {}

    for obj in get_decendants(spacecraft):
        if not obj.rcs_thruster.is_thruster:
            continue

        if not obj.rcs_thruster.enabled:
            continue

        thruster_id = obj.rcs_thruster.stable_id

        if thruster_id in bake.samples[0].allocation.activations:
            thrusters[thruster_id] = obj

    if not thrusters:
        raise ValueError("No enabled thrusters found in bake")

    _draw_state = {
        "bake": bake,
        "thrusters": thrusters,
        "line_length": line_length,
    }

    _draw_handler = bpy.types.SpaceView3D.draw_handler_add(
        draw_thrusters,
        (),
        'WINDOW',
        'POST_VIEW',
    )

    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()

    return True

