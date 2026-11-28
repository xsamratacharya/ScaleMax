"""Read ScaleMax settings with support for the upstream environment variable names."""
import os


def brand_env(name, default=None):
    if name in os.environ:
        return os.environ[name]
    return os.environ.get(name.replace("SCALEMAX_", "NEONCLIPPING_", 1), default)
