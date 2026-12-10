import bpy
import gpu

from mathutils import Vector
from bpy.types import Object
from .baking import AnimationBake
from bpy.types import Scene, Object
from dataclasses import dataclass
from gpu_extras.batch import batch_for_shader
from .utils import get_decendants, get_activation_at_frame


@dataclass(frozen=True)
class BakeToDraw:
    bake: AnimationBake
    thruster_objs: dict[str, Object]


_drawn_bakes: dict[str, BakeToDraw] = dict()
_draw_handler = None

LINE_LENGTH = 3.0


def add_or_update_craft(spacecraft_obj: Object, bake: AnimationBake) -> None:
    """
    adds or updates a craft on the list of crafts currently having their thrusters visualized.
    """
    spacecraft_id: str = spacecraft_obj.rcs_spacecraft.stable_id
    global _drawn_bakes
    _drawn_bakes[spacecraft_id] = _build_bake_to_draw(spacecraft_obj, bake)

    _enable_draw()


def remove_craft(spacecraft_obj: Object) -> None:
    """
    removes craft from the list of crafts currently having their thrusters visualized.
    """
    spacecraft_id: str = spacecraft_obj.rcs_spacecraft.stable_id

    global _drawn_bakes
    _drawn_bakes.pop(spacecraft_id, None)

    if not _drawn_bakes:
        _disable_draw()
    else:
        _redraw_viewports()


def is_drawing_craft_thrusters(spacecraft_obj: Object) -> bool:
    spacecraft_id: str = spacecraft_obj.rcs_spacecraft.stable_id
    global _drawn_bakes
    return spacecraft_id in _drawn_bakes


def _enable_draw() -> None:
    """
    enables viewport drawing. called internally
    """
    global _draw_handler

    if _draw_handler is not None:
        return

    _draw_handler = bpy.types.SpaceView3D.draw_handler_add(
        _draw_thrusters,
        (),
        'WINDOW',
        'POST_VIEW',
    )

    _redraw_viewports()


def _disable_draw() -> None:
    """disables viewport drawing. called internally"""

    global _draw_handler
    # handler = _draw_handler

    if _draw_handler is None:
        _redraw_viewports()
        return
    

    bpy.types.SpaceView3D.draw_handler_remove(
        _draw_handler,
        'WINDOW',
    )

    _draw_handler = None

    _redraw_viewports()


def _draw_thrusters() -> None:
    """GPU Viewport callback function"""
    if len(_drawn_bakes) == 0:
        return

    scene: Scene = bpy.context.scene

    frame = scene.frame_current + scene.frame_subframe

    # depsgraph = bpy.context.evaluated_depsgraph_get()

    shader = gpu.shader.from_builtin('UNIFORM_COLOR')

    gpu.state.depth_test_set('LESS_EQUAL')
    gpu.state.line_width_set(3.0)

    try:
        for bake_to_draw in _drawn_bakes.values():  # type: BakeToDraw
            for thruster_id, thruster_obj in bake_to_draw.thruster_objs.items():  # type: str, Object
                if thruster_obj is None or thruster_obj.as_pointer() == 0:
                    continue

                activation = get_activation_at_frame(
                    thruster_id, frame, bake_to_draw.bake)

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
                endpoint = origin + exhaust_direction * \
                    (LINE_LENGTH * activation)

                batch = batch_for_shader(
                    shader,
                    'LINES',
                    {
                        "pos": [
                            origin,
                            endpoint
                        ]
                    },  # type: ignore
                )

                shader.bind()
                shader.uniform_float("color", _activation_color(activation))
                batch.draw(shader)
    except Exception as e:
        print(f"Viewport drawing error: {e}")

    finally:
        gpu.state.line_width_set(1.0)
        gpu.state.depth_test_set('NONE')


def _activation_color(activation):
    """Blue at zero, green at half, red at maximum."""
    return (
        activation,
        1.0 - abs(2.0 * activation - 1.0),
        1.0 - activation,
        1.0,
    )


def _build_bake_to_draw(spacecraft_obj: Object, bake: AnimationBake) -> BakeToDraw:
    thrusters: dict[str, Object] = dict()

    for obj in get_decendants(spacecraft_obj):
        if obj.rcs_thruster.is_thruster:
            thrusters[obj.rcs_thruster.stable_id] = obj
    return BakeToDraw(bake, thrusters)


def _redraw_viewports() -> None:
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()
