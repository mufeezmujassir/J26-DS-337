"""Backward-compatible re-export shim for app.services.component2.environmental_risk.environmental_risk_service."""
import importlib
import sys

sys.modules[__name__] = importlib.import_module("app.services.component2.environmental_risk.environmental_risk_service")
