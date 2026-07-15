"""Application entrypoint."""

from __future__ import annotations

import argparse
import sys

from pyfetch2csv.logging_config import configure_logging


def main() -> None:
    parser = argparse.ArgumentParser(prog="pyfetch2csv", description="pyfetch2csv GUI")
    parser.add_argument(
        "-c",
        "--config",
        default=None,
        help="Path to a datasources YAML config file (defaults to the standard user config dir).",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose console logging.")
    args = parser.parse_args()

    configure_logging(verbose=args.verbose)

    try:
        import tkinter  # noqa: F401
    except ImportError:
        print(
            "pyfetch2csv needs Tkinter, Python's standard GUI toolkit, which isn't "
            "available in this Python installation.\n"
            "  - Windows/macOS: this is bundled by default; try reinstalling Python "
            "or running `uv sync` again.\n"
            "  - Linux (system Python): install your distro's Tk package, e.g. "
            "`sudo apt install python3-tk` on Debian/Ubuntu.",
            file=sys.stderr,
        )
        raise SystemExit(1) from None

    # Imported lazily so `--help` doesn't require a display/Tk to be available.
    from pyfetch2csv.gui.main_window import MainWindow

    window = MainWindow(config_path=args.config)
    window.mainloop()


if __name__ == "__main__":
    main()
