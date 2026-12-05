"""Musical Chairs API service."""

import os

#: The product version (docs/0063). Compose sets MUSICAL_CHAIRS_VERSION from the installation's .env when the API
#: starts; no image holds it, so a release candidate's image can be promoted unchanged (docs/0161).
__version__ = os.environ.get("MUSICAL_CHAIRS_VERSION") or "0.0.0-dev"
