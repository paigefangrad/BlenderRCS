from dataclasses import dataclass
from math import ceil, isfinite
from bpy.types import Object, Scene

from ..data.models import SpacecraftData
from ..solver.allocation import AllocationMatrix, build_allocation_matrix
from ..solver.pipeline import PipelineSample, evaluate_sample
from .thrusters import SpacecraftConfigurationError, collect_spacecraft


@dataclass(frozen=True)
class AnimationBake:
    start_frame: float
    end_frame: float
    sample_interval: float
    samples: tuple[PipelineSample, ...]


def bake_animation(
    spacecraft_object: Object,
    scene: Scene,
    spacecraft_data: SpacecraftData,
    allocation_matrix: AllocationMatrix,
    external_force: tuple[float, float, float],
    start_frame: float | None = None,
    end_frame: float | None = None,
    sample_interval_frames: float = 0.5,
    derivative_step_frames: float = 0.5,
) -> AnimationBake:
    """
    Bake the spacecraft's motion into continuous thruster activations 
    sample_interval_frames: spaces between stored animation samples
    derivative_step_frames: spacing used by the kinematics' finite-difference calcs, independent of bake interval
    """
    if start_frame is None:
        start_frame = float(scene.frame_start)

    if end_frame is None:
        end_frame = float(scene.frame_end)

    if not all(isfinite(v) for v in (
        start_frame,
        end_frame,
        sample_interval_frames,
        derivative_step_frames
    )):
        raise ValueError("Frame settings must be finite numbers")

    if end_frame < start_frame:
        raise ValueError("End frame must not precede start frame")

    if sample_interval_frames <= 0:
        raise ValueError("sample interval must be positive")

    if derivative_step_frames <= 0:
        raise ValueError("derivative step must be positive")

    # find evenly spaced frame sequence
    duration = end_frame - start_frame

    if duration == 0:
        frames = [start_frame]
        actual_interval = 0.0
    else:
        interval_count = max(
            1,
            ceil(duration / sample_interval_frames)
        )

        actual_interval = duration / interval_count

        frames = [
            start_frame + i * actual_interval
            for i in range(interval_count + 1)
        ]

    samples = []
    previous_activations = {}

    allocation = allocation_matrix
    craft_data = spacecraft_data 

    for frame in frames:
        if spacecraft_object.rcs_spacecraft.rebuild_spacecraft_each_frame:
            try:
                craft_data: SpacecraftData = collect_spacecraft(spacecraft_object, frame)
                allocation = build_allocation_matrix(craft_data)

            except SpacecraftConfigurationError as err:
                raise BakeError(frame) from err

        result = evaluate_sample(
            spacecraft=spacecraft_object,
            scene=scene,
            spacecraft_data=craft_data,
            allocation_matrix=allocation,
            external_force=external_force,
            frame=frame,
            previous_activations=previous_activations,
            step_frames=derivative_step_frames,
        )

        samples.append(result)

        previous_activations = result.allocation.activations

    return AnimationBake(
        start_frame=start_frame,
        end_frame=end_frame,
        sample_interval=actual_interval,
        samples=tuple(samples),
    )

class BakeError(Exception):
    """Raised when something goes wrong during baking"""

    def __init__(self, frame: float) -> None:
        super().__init__(f"Bake failed on frame {frame}")
        self.frame = frame