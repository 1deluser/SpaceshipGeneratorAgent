"""Static API guard for the addon - runs without Blender.

Usage:  python3 blender_addon/tools/check_api.py

It catches the three things that broke the addon on Blender 5.0 (and would
break it again silently on a later version):

1. ``links.new(A, B)`` where A is not an output or B is not an input.
   Blender 4.2 compared the *addresses* of the two direction fields by mistake,
   so an input->input link was accepted there, but 4.5+ raises
   "Error: Same input/output direction of sockets".
2. bare ``icon='SOME_ICON'`` literals in panels.py - icons are dropped between
   versions (IMAGE_REFRESH vanished in 5.0) and a missing one kills draw();
   always go through ``panels.icon()``.
3. direct ``action.fcurves`` access - removed in Blender 5.0 with slotted
   actions; use ``build.action_fcurves()``.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, "spaceship_generator")

problems = []


def sources():
    return sorted(glob.glob(os.path.join(PKG, "**", "*.py"), recursive=True))


def check_link_directions():
    pattern = re.compile(r"links\.new\(\s*([^,]+?)\s*,\s*([^)]*?)\s*\)", re.S)
    for path in sources():
        src = open(path, encoding="utf-8").read()
        for match in pattern.finditer(src):
            src_sock, dst_sock = match.group(1), match.group(2)
            line = src[:match.start()].count("\n") + 1
            if ".outputs" not in src_sock or ".inputs" not in dst_sock:
                problems.append(
                    "%s:%d links.new(%s, %s) - must be outputs -> inputs"
                    % (os.path.relpath(path, ROOT), line,
                       src_sock.strip(), dst_sock.strip()))


def check_icon_literals():
    path = os.path.join(PKG, "panels.py")
    src = open(path, encoding="utf-8").read()
    for match in re.finditer(r"icon\s*=\s*['\"]([A-Z0-9_]+)['\"]", src):
        line = src[:match.start()].count("\n") + 1
        problems.append("%s:%d icon=%r - use icon('%s') instead"
                        % (os.path.relpath(path, ROOT), line,
                           match.group(1), match.group(1)))


ALLOWED_FCURVE_OWNERS = {"bag"}  # channelbag.fcurves is the 5.0 replacement


def check_action_fcurves():
    # `for fc in act.fcurves:` style access - the flat collection is gone in 5.0
    pattern = re.compile(r"\b([a-z_]+)\.fcurves\b")
    for path in sources():
        src = open(path, encoding="utf-8").read()
        for match in pattern.finditer(src):
            owner = match.group(1)
            if owner in ALLOWED_FCURVE_OWNERS:
                continue
            line = src[:match.start()].count("\n") + 1
            context = src[max(0, match.start() - 40):match.start()]
            if "getattr" in context:
                continue  # the version-safe probe in action_fcurves()
            problems.append(
                "%s:%d %s.fcurves - removed in Blender 5.0, use action_fcurves()"
                % (os.path.relpath(path, ROOT), line, owner))


def main():
    check_link_directions()
    check_icon_literals()
    check_action_fcurves()
    if problems:
        print("FAILED:")
        for line in problems:
            print("  -", line)
        return 1
    print("OK - link directions, icon literals and action f-curves look sane")
    return 0


if __name__ == "__main__":
    sys.exit(main())
