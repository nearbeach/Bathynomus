"""
Check that an installed copy of Bathynomus has every file the source has, apart from the tests

The frontend has to be built first, with "npm run build"

Usage: python scripts/check_package.py <path to the virtual environment it is installed in>
"""

import sys
from pathlib import Path


def get_files(package: Path) -> set[str]:
    """Get every file in the package that should be shipped"""
    return {
        path.relative_to(package).as_posix()
        for path in package.rglob("*")
        if path.is_file()
        and "__pycache__" not in path.parts
        and path.relative_to(package).parts[0] != "tests"
    }


def main() -> int:
    source = Path(__file__).resolve().parent.parent / "Bathynomus"
    if not (source / "static/Bathynomus/manifest.json").is_file():
        print("The frontend has not been built")
        return 1

    installed = next(Path(sys.argv[1]).glob("lib/python*/site-packages/Bathynomus"), None)
    if installed is None:
        print("Bathynomus is not installed")
        return 1

    missing = get_files(source) - get_files(installed)
    for path in sorted(missing):
        print(f"Missing from the package: {path}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
