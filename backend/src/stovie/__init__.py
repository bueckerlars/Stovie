from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("stovie")
except PackageNotFoundError:  # not installed
    __version__ = "0.0.0"
