# Loaded only by tools/blender_egpu/blender-egpu (via BLENDER_USER_SCRIPTS). Puts Cycles on the eGPU (HIP, no HIP-RT)
# for every file opened, so scripts and -f/-a renders need no changes. Device list is already pinned to the eGPU by env.
import bpy
from bpy.app.handlers import persistent

def _prefs():
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'HIP'; p.refresh_devices()
    if hasattr(p, 'use_hiprt'): p.use_hiprt = False
    for d in p.devices: d.use = (d.type == 'HIP')

@persistent
def _scenes(*_):
    _prefs()
    for s in bpy.data.scenes: s.cycles.device = 'GPU'

def register():
    bpy.app.handlers.load_post.append(_scenes)
    bpy.app.timers.register(lambda: (_scenes(), None)[1], first_interval=0.0)
