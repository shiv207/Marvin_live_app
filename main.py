#!/usr/bin/env python3
"""Unified launcher for the Marvin companion app.

This dispatches to one of the existing entry points based on a flag -
it does not implement any app behavior itself. `sesame_companion.py`
and `sesame_gui.py` remain runnable directly and unchanged.
"""

import argparse
import sys


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="marvin",
        description="Marvin Companion App launcher",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--mac",
        action="store_true",
        help="launch the native macOS GUI",
    )
    mode.add_argument(
        "--gui",
        action="store_true",
        help="launch the cross-platform Tkinter GUI (default)",
    )
    mode.add_argument(
        "--cli",
        action="store_true",
        help="launch the terminal (CLI) interface",
    )
    args = parser.parse_args()

    if args.mac:
        if sys.platform != "darwin":
            print("[ERROR] --mac requires macOS.")
            sys.exit(1)
        import mac_gui

        mac_gui.main()
    elif args.cli:
        import sesame_companion

        sesame_companion.main()
    else:
        import sesame_gui

        sesame_gui.main()


if __name__ == "__main__":
    main()
