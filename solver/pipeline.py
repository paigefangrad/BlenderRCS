from dataclasses import dataclass

from bpy.types import Object, Scene
from ..data.models import SpacecraftData
from ..core.sampling import MotionSample, sample_motion
from .allocation import AllocationMatrix, build_allocation_matrix
from .dynamics import DynamicsResult, calculate_required_wrench
from .solver import AllocationResult, solve_allocation


@dataclass(frozen=True)
class PipelineSample:
    motion: MotionSample
    dynamics: DynamicsResult
    allocation: AllocationResult


def evaluate_sample(
    spacecraft: Object,
    scene: Scene,
    spacecraft_data: SpacecraftData,
    allocation_matrix: AllocationMatrix,
    frame: float,
    external_force: tuple[float, float, float],
    previous_activations: dict[str, float] | None = None,
    step_frames: float = 0.5,
):
    motion = sample_motion(
        spacecraft,
        scene,
        frame,
        spacecraft_data.center_of_mass.position,
        step_frames=step_frames
    )

    dynamics = calculate_required_wrench(
        spacecraft_data,
        motion,
        external_force=external_force,
    )

    allocation = solve_allocation(
        allocation_matrix,
        dynamics.desired_wrench,
        previous_activations=previous_activations,
    )

    return PipelineSample(
        motion=motion,
        dynamics=dynamics,
        allocation=allocation,
    )
