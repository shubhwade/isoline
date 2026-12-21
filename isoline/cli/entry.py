"""Keep version checks independent of pandas, Rich and providers."""
import io
import sys


def main() -> None:
    if sys.argv[1:] in (["--version"], ["-V"]):
        from isoline import __version__

        print(f"isoline {__version__}")
        return
    # Windows NUL reports isatty() even when it uses a legacy code page.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper) and (sys.platform == "win32" or not stream.isatty()):
            if stream.encoding.lower() not in ("utf-8", "utf8"):
                stream.reconfigure(encoding="utf-8", errors=stream.errors)

    from isoline.cli.app import app

    app()
