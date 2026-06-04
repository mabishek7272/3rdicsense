"""Syntax-check all routers and services."""
import os, subprocess, sys

check_files = [
    'main.py',
    'services/shared.py',
    'routers/auth.py',
    'routers/users.py',
    'routers/cameras.py',
    'routers/notifications.py',
    'routers/management.py',
    'routers/detection.py',
    'routers/edge.py',
    'routers/parking.py',
    'routers/misc.py',
]

all_ok = True
for f in check_files:
    result = subprocess.run(
        [sys.executable, '-m', 'py_compile', f],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        print(f'❌ {f}: {result.stderr.strip()}')
        all_ok = False
    else:
        print(f'✅ {f}')

print()
print('ALL SYNTAX OK' if all_ok else 'SOME FILES HAVE ERRORS')
