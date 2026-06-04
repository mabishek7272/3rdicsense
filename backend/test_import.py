"""Import test — prints IMPORT OK or the first error."""
import sys, traceback

try:
    import main
    print('\n✅ IMPORT OK — all routers loaded successfully!')
except Exception as e:
    print(f'\n❌ IMPORT FAILED: {e}')
    traceback.print_exc()
    sys.exit(1)
