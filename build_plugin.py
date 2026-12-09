#!/usr/bin/env python3
"""
Fast standalone build: creates DeDRM_plugin.zip directly in the repo root.
Usage: python3 build_plugin.py
Then:  python3 DeDRM_plugin.zip remove_drm <file> -o <output>
"""

import os, re, shutil, zipfile

_HERE    = os.path.dirname(os.path.abspath(__file__))
SRC_DIR  = os.path.join(_HERE, 'DeDRM_plugin')
OUT_ZIP  = os.path.join(_HERE, 'DeDRM_plugin.zip')
TMP_DIR  = os.path.join(_HERE, 'DeDRM_plugin_build_tmp')

_TOP_REL_IMPORT_RE = re.compile(rb'^from \.([A-Za-z_][A-Za-z0-9_]*) import (.+?)(\r?\n)?$')


def read_compat_code():
    with open(os.path.join(SRC_DIR, '__calibre_compat_code.py'), 'rb') as f:
        return f.read()


def patch(src_bytes, compat_code, is_root_module=False):
    out = []
    for line in src_bytes.splitlines(keepends=True):
        if line.strip().startswith(b'#@@CALIBRE_COMPAT_CODE@@'):
            out.append(compat_code)
            continue
        if is_root_module:
            m = _TOP_REL_IMPORT_RE.match(line)
            if m:
                mod, rest, nl = m.group(1), m.group(2), m.group(3) or b'\n'
                out.append(
                    b'try:' + nl +
                    b'    from .' + mod + b' import ' + rest + nl +
                    b'except ImportError:' + nl +
                    b'    from ' + mod + b' import ' + rest + nl
                )
                continue
        out.append(line)
    return b''.join(out)


def build():
    shutil.rmtree(TMP_DIR, ignore_errors=True)
    shutil.copytree(SRC_DIR, TMP_DIR)

    compat_code = read_compat_code()

    for root, dirs, files in os.walk(TMP_DIR):
        dirs[:] = [d for d in dirs if d != '__pycache__']
        is_root = (os.path.abspath(root) == os.path.abspath(TMP_DIR))
        for name in files:
            if name.endswith('.py'):
                path = os.path.join(root, name)
                with open(path, 'rb') as f:
                    data = f.read()
                patched = patch(data, compat_code, is_root_module=is_root)
                with open(path, 'wb') as f:
                    f.write(patched)

    if os.path.exists(OUT_ZIP):
        os.remove(OUT_ZIP)
    with zipfile.ZipFile(OUT_ZIP, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(TMP_DIR):
            dirs[:] = [d for d in dirs if d != '__pycache__']
            for name in files:
                full = os.path.join(root, name)
                arcname = os.path.relpath(full, TMP_DIR)
                zf.write(full, arcname)

    shutil.rmtree(TMP_DIR, ignore_errors=True)
    print(f'Built: {OUT_ZIP}')


if __name__ == '__main__':
    build()
