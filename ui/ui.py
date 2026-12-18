import bpy


from ..operators import spacecraft_operators

from bpy.types import Context, Panel

class RCSPanel:
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "RCS"


class VIEW3D_PT_spacecraft_panel(Panel, RCSPanel):
    bl_label = "BlenderRCS Settings"
    bl_idname = "VIEW3D_PT_spacecraft_panel"

    @classmethod
    def poll(cls, context: Context) -> bool:
        obj = context.object

        return (
            obj is not None and (hasattr(obj, "rcs_spacecraft") and obj.rcs_spacecraft.is_spacecraft)
        )

    def draw(self, context: Context) -> None:
        layout: bpy.types.UILayout | None
        layout = self.layout
        obj = context.object
        props = obj.rcs_spacecraft

        if layout is None or obj is None:
            return

        layout.label(
            text=obj.name,
            icon='RESTRICT_SELECT_OFF'
        )

        layout.prop(props, "mass_kg")


class VIEW3D_PT_rcs_accessory_panel(Panel, RCSPanel):
    bl_label = "BlenderRCS Settings"
    bl_idname = "VIEW3D_PT_rcs_accessory_panel"

    @classmethod
    def poll(cls, context: Context) -> bool:
        obj = context.object
        return obj is not None and (
            (hasattr(obj, "rcs_thruster") and obj.rcs_thruster.is_thruster)
            or
            (hasattr(obj, "rcs_com") and obj.rcs_com.is_com)
        )

    def draw(self, context: Context) -> None:
        layout: bpy.types.UILayout | None
        layout = self.layout

        obj = context.object

        if layout is None or obj is None:
            return

        obj = context.object
        is_thruster: bool = (hasattr(obj, "rcs_thruster") and obj.rcs_thruster.is_thruster)
        if is_thruster:
            props = obj.rcs_thruster
            layout.label(
                text=obj.name,
                icon='CON_CAMERASOLVER'
            )

            layout.prop(props, "enabled")
            layout.prop(props, "thrust_newtons")

            layout.separator()
        else:
            layout.label(
                text=obj.name,
                icon="MATERIAL"
            )


        layout.operator(
            text="select spacecraft",
            operator='rcs.select_spacecraft',
            icon='ACTION'
        )


class VIEW3D_PT_inertia_panel(Panel, RCSPanel):
    bl_label = "Inertia Moments"
    bl_parent_id = "VIEW3D_PT_spacecraft_panel"
    bl_options = {'DEFAULT_CLOSED'}
    
    def draw(self, context):
        props = context.object.rcs_spacecraft

        layout: bpy.types.UILayout | None = self.layout
        if not layout:
            return

        layout.use_property_split = True
        layout.use_property_decorate = False

        layout.prop(props, "inertia_x", text="X (kg·m²)")
        layout.prop(props, "inertia_y", text="Y (kg·m²)")
        layout.prop(props, "inertia_z", text="Z (kg·m²)")


class VIEW3D_PT_bake_panel(Panel, RCSPanel):
    bl_label = "Bake"
    bl_parent_id = "VIEW3D_PT_spacecraft_panel"
    bl_options = {'HEADER_LAYOUT_EXPAND'}

    def draw(self, context):
        props = context.object.rcs_spacecraft

        layout: bpy.types.UILayout | None = self.layout
        if not layout:
            return
        
        settings_header, settings_panel = layout.panel(
            "settings", default_closed=True)
        settings_header.label(text="settings")

        if settings_panel is not None:
            settings = context.scene.rcs_settings

            settings_panel.prop(props, "use_scene_gravity")
            settings_panel.prop(props, "keyframe_thruster_children")
            settings_panel.prop(props, "rebuild_spacecraft_each_frame")

            row = settings_panel.row(align=True)
            row.operator(spacecraft_operators.RCS_OT_set_thruster_strength.bl_idname, text="Set Thrusters")
            row.prop(settings, "thrust_set_field", text="")

        col = layout.column()
        col.use_property_split = True
        col.use_property_decorate = False
        col.prop(props, "bake_frame_start", text="Bake Start")
        col.prop(props, "bake_frame_end", text="End")

        layout.separator()

        layout.operator(
            spacecraft_operators.RCS_OT_check_craft.bl_idname,
            text="Check Craft"
        )

        layout.operator(
            spacecraft_operators.RCS_OT_toggle_visualization.bl_idname,
            text="Toggle Visualization"
        )

        layout.operator(
            spacecraft_operators.RCS_OT_bake_craft.bl_idname,
            text="Bake Craft",
        )


_CLASSES = (
    VIEW3D_PT_spacecraft_panel,
    VIEW3D_PT_rcs_accessory_panel,
    VIEW3D_PT_inertia_panel,
    VIEW3D_PT_bake_panel,
)


def register():
    for cls in _CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
