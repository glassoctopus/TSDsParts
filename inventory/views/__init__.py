"""Views package: one module per feature (part.py, scan.py, auth.py, ...).

Intentionally empty of re-exports. Unlike models/ — which Django imports
as a unit for app-registry registration — nothing imports inventory.views
as a whole. Views are imported directly by urls.py from the specific
module they live in.
"""