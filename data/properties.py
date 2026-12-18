import bpy

from bpy.props import (
    BoolProperty,
    FloatProperty,
    StringProperty,
    PointerProperty,
)


class RCSSpacecraftProperties(bpy.types.PropertyGroup):
    is_spacecraft: BoolProperty(
        name="Is Spacecraft",
        description="Identifies this object as a spacecraft",
        default=False,
        options={'HIDDEN'},
    )

    stable_id: StringProperty(
        name="Stable ID",
        description="Internal ID independent of object name",
        default="",
        options={'HIDDEN'}
    )

    mass_kg: FloatProperty(
        name="Mass",
        description="Mass of the craft in kg",
        default=300.0,
        min=0.1,
        soft_max=1000000.0,
        precision=2,
        unit='MASS',
    )

    inertia_x: FloatProperty(
        name="Inertia X",
        description="Moment of inertia around the spacecraft's local X axis (kg·m²)",
        default=200.0,
        min=0.001,
        precision=2,
        step=1000,
    )

    inertia_y: FloatProperty(
        name="Inertia Y",
        description="Moment of inertia around the spacecraft's local Y axis (kg·m²)",
        default=200.0,
        min=0.001,
        precision=2,
        step=1000,
    )

    inertia_z: FloatProperty(
        name="Inertia Z",
        description="Moment of inertia around the spacecraft's local Z axis (kg·m²)",
        default=200.0,
        min=0.001,
        precision=2,
        step=1000,
    )

    use_scene_gravity: BoolProperty(
        name="Use Scene Gravity",
        description="Use the scene's gravity settings in physics calculations for this craft",
        default=False,
    )

    keyframe_thruster_children: BoolProperty(
        name="Keyframe Thruster Children",
        description="Adds the keyframed rcs_activation property to thrusters' children as well. Useful for additional features that function when the thruster does.",
        default=False,
    )

    bake_frame_start: FloatProperty(
        name="Bake Frame Start",
        description="Starting frame for this craft's bake",
        default=0,
        min=0.0,
        step=10,
        precision=0,
    )
    
    bake_frame_end: FloatProperty(
        name="Bake Frame End",
        description="Ending frame for this craft's bake",
        default=250,
        min=0.0,
        step=50,
        precision=0,
    )

    rebuild_spacecraft_each_frame: BoolProperty(
        name="Rebuild Spacecraft Each Frame",
        description="Rebuilds spacecraft data every frame instead of once. More expensive, but allows for keyframed spacecraft properties or thrusters that move and rotate.",
        default=False,
    )


class RCSThrusterProperties(bpy.types.PropertyGroup):
    is_thruster: BoolProperty(
        name="Is RCS Thruster",
        description="Identifies this obect as an RCS thruster",
        default=False,
        options={'HIDDEN'},
    )

    enabled: BoolProperty(
        name="Enabled",
        description="Allows the solver to use this thruster",
        default=True
    )

    thrust_newtons: FloatProperty(
        name="Thrust Newtons",
        description="Maximum thrust produced in newtons",
        default=300.0,
        min=0.0,
        soft_max=100000.0,
        precision=2,
    )

    stable_id: StringProperty(
        name="Stable ID",
        description="Internal ID independent of object name",
        default="",
        options={'HIDDEN'}
    )


class RCSCOMProperties(bpy.types.PropertyGroup):
    is_com: BoolProperty(
        name="is CoM",
        description="is Center of Mass",
        default=False,
        options={'HIDDEN'}
    )

    stable_id: StringProperty(
        name="Stable ID",
        description="Internal ID independent of object name",
        default="",
        options={'HIDDEN'}
    )


class RCSSettings(bpy.types.PropertyGroup):
    thrust_set_field: FloatProperty(
        name="Thrust Newtons",
        description="Thrust value to be assigned to all thrusters",
        default=300.0,
        min=0.0,
        soft_max=100000.0,
        precision=2,
    )


_CLASSES = (
    RCSThrusterProperties,
    RCSSpacecraftProperties,
    RCSCOMProperties,
    RCSSettings,
)


def register():
    for cls in _CLASSES:
        bpy.utils.register_class(cls)

    bpy.types.Object.rcs_thruster = PointerProperty(
        type=RCSThrusterProperties
    )
    bpy.types.Object.rcs_spacecraft = PointerProperty(
        type=RCSSpacecraftProperties
    )
    bpy.types.Object.rcs_com = PointerProperty(
        type=RCSCOMProperties
    )
    bpy.types.Scene.rcs_settings = PointerProperty(
        type=RCSSettings
    )


def unregister():
    del bpy.types.Object.rcs_thruster  # type: ignore[attr-defined]
    del bpy.types.Object.rcs_spacecraft  # type: ignore[attr-defined]
    del bpy.types.Object.rcs_com  # type: ignore[attr-defined]
    del bpy.types.Scene.rcs_settings # type: ignore[attr-defined]

    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
