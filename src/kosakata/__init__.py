"""kosakata - CLI interaktif untuk latihan kosakata Jepang <-> Indonesia."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("kosakata")
except PackageNotFoundError:  # dijalankan langsung dari source tanpa install
    __version__ = "0.1.0"

__all__ = ["__version__"]
