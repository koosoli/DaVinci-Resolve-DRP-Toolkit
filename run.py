import os
import sys

# Ensure requirements are verified and installed before starting
try:
    from drp_toolkit.requirements import check_and_install_dependencies
    check_and_install_dependencies()
except ImportError:
    print("[-] Fatal: Could not import dependency verification script.")
    sys.exit(1)

# Now start the application
try:
    from drp_toolkit.app import main
    main()
except ImportError as e:
    print(f"[-] Fatal error launching GUI application: {e}")
    sys.exit(1)
except Exception as e:
    import traceback
    print(f"[-] Unhandled exception during startup:")
    traceback.print_exc()
    sys.exit(1)
