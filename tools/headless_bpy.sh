#!/usr/bin/env bash
# Headless Blender (bpy) harness for QA on machines without X/GL.
# Creates a venv with bpy==5.0.1 and a set of empty stub libX*/libGL libraries so
# Blender's renderer modules can be dlopen'ed.  Usage:
#   tools/headless_bpy.sh              # one-time setup
#   LD_LIBRARY_PATH=/tmp/xstub /tmp/bpyenv/bin/python your_script.py
set -euo pipefail
VENV=${VENV:-/tmp/bpyenv}
STUB=${STUB:-/tmp/xstub}
mkdir -p "$STUB"
[ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
"$VENV/bin/pip" -q install --upgrade pip
"$VENV/bin/pip" -q install bpy==5.0.1 pillow
LIBS="libXrender.so.1 libGL.so.1 libXi.so.6 libSM.so.6 libICE.so.6 libxkbcommon.so.0
libXfixes.so.3 libX11.so.6 libXext.so.6 libGLU.so.1 libXxf86vm.so.1 libXrandr.so.2
libXinerama.so.1 libXcursor.so.1 libEGL.so.1"
make_stub() { # $1 = lib name, $2... = extra symbols
  local lib=$1; shift
  local src="$STUB/src_$(echo "$lib" | tr '.-' '__').c"
  { echo 'void sg_stub(void){}'; for s in "$@"; do echo "void $s(void){}"; done; } > "$src"
  gcc -shared -fPIC -o "$STUB/$lib" "$src" -Wl,-soname,"$lib"
}
for l in $LIBS; do make_stub "$l"; done
for i in $(seq 1 400); do
  if LD_LIBRARY_PATH="$STUB" "$VENV/bin/python" -c "import bpy" 2>/tmp/bpy_err.txt; then
    LD_LIBRARY_PATH="$STUB" "$VENV/bin/python" -c "import bpy; print('BPY_OK', bpy.app.version_string)"
    exit 0
  fi
  sym=$(grep -o 'undefined symbol: [A-Za-z0-9_]*' /tmp/bpy_err.txt | head -1 | awk '{print $3}')
  [ -n "${sym:-}" ] || { cat /tmp/bpy_err.txt; exit 1; }
  for l in $LIBS; do
    src="$STUB/src_$(echo "$l" | tr '.-' '__').c"
    grep -q "void $sym(void)" "$src" 2>/dev/null || echo "void $sym(void){}" >> "$src"
    gcc -shared -fPIC -o "$STUB/$l" "$src" -Wl,-soname,"$l"
  done
done
echo "stub generation did not converge" >&2; exit 1
