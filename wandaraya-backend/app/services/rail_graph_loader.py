"""Backward-compatible re-export shim for app.services.component2.transit_timetables.rail_graph_loader."""
import importlib
import sys

sys.modules[__name__] = importlib.import_module("app.services.component2.transit_timetables.rail_graph_loader")
