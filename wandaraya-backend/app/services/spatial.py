"""Backward-compatible re-export shim for app.services.component2.geocoding_spatial.spatial."""
import importlib
import sys

sys.modules[__name__] = importlib.import_module("app.services.component2.geocoding_spatial.spatial")
