"""Live rebuild: a slider change regenerates the ship without pressing Generate.

Blender property ``update`` callbacks run inside the RNA setter, so building
geometry there would be unsafe (and would fire once per mouse-move during a
drag).  Instead every change pokes a debounced ``bpy.app.timers`` callback:
the ship is rebuilt ~0.2 s after the last change, on the main thread.
"""

import time
import traceback

import bpy

_DEBOUNCE = 0.22          # seconds after the last change
_DELAY = 0.15             # poll step while the user is still dragging

_pending = False          # a timer is registered
_busy = False             # create_ship() is running
_last_change = 0.0


def request():
    """Called from every property update callback."""
    global _pending, _last_change
    _last_change = time.monotonic()
    if _pending or _busy:
        return
    _pending = True
    try:
        bpy.app.timers.register(_tick, first_interval=_DEBOUNCE, persistent=False)
    except Exception:
        _pending = False


def cancel():
    """Drop a pending rebuild (used on unregister)."""
    global _pending
    _pending = False
    try:
        if bpy.app.timers.is_registered(_tick):
            bpy.app.timers.unregister(_tick)
    except Exception:
        pass


def _generated_ship():
    for ob in bpy.data.objects:
        if ob.get("sg_generated") and not ob.parent:
            return ob
    return None


def _tick():
    """Runs on the main thread; returns None to stop or a delay to run again."""
    global _pending, _busy
    if _busy:
        return _DELAY
    if _generated_ship() is None:
        _pending = False
        return None
    if time.monotonic() - _last_change < _DEBOUNCE:
        return _DELAY                     # still dragging - check again shortly
    scene = getattr(bpy.context, "scene", None)
    params = getattr(scene, "spaceship", None) if scene is not None else None
    if params is None or not getattr(params, "live_update", False):
        _pending = False
        return None
    _pending = False
    _busy = True
    try:
        from .generator.build import create_ship
        create_ship(params, bpy.context)
    except Exception:                      # never break the UI from a timer
        traceback.print_exc()
    finally:
        _busy = False
    return None
