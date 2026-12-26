"""XPS Bone Names, a Blender add-on for preparing static export copies."""

bl_info = {
    "name": "MMD → XPS | Bone Names",
    "author": "OpenAI",
    "version": (0, 3, 7),
    "blender": (2, 80, 0),
    "location": "3D View > N > XPS Names",
    "description": "Rename bones and vertex groups in an independent export scene.",
    "category": "Rigging",
}


LANGUAGE = "zh_CN"


# Keep Blender imports local so the naming rules also run in ordinary Python.
def register() -> None:
    """Enable the Blender panel and its operators."""
    from xps_bone_names import ui

    ui.register()


def unregister() -> None:
    """Disable the Blender panel and its operators."""
    from xps_bone_names import ui

    ui.unregister()
