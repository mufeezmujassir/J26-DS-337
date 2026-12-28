"""Backward-compatible re-export shim for app.services.component2.routing_optimization.postgis_road_router."""
import importlib
import sys

sys.modules[__name__] = importlib.import_module("app.services.component2.routing_optimization.postgis_road_router")
