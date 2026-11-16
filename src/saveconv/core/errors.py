"""Custom errors for conversion orchestration."""


class SaveconvError(Exception):
    """Base class for project-specific errors."""


class PlanResolutionError(SaveconvError):
    """Raised when a conversion plan cannot be resolved under the active policy."""


class FixtureManifestError(SaveconvError):
    """Raised when fixture provenance data is malformed or mismatched."""
