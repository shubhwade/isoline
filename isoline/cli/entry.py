"""Keep version checks independent of pandas, Rich and providers."""
import sys


def main() -> None:
    if sys.argv[1:] in (["--version"], ["-V"]):
        from isoline import __version__

        print(f"isoline {__version__}")
        return
    from isoline.cli.app import app

    app()
