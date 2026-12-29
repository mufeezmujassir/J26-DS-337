"""Backward-compatible re-export shim for app.services.component2.environmental_risk.landslide_service."""
import importlib
import sys

sys.modules[__name__] = importlib.import_module("app.services.component2.environmental_risk.landslide_service")
