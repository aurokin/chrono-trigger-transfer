"""Custom errors for conversion orchestration."""


class SaveconvError(Exception):
    """Base class for project-specific errors."""


class DecisionInputError(SaveconvError):
    """Raised when CLI or file-supplied decision data is malformed."""


class PlanResolutionError(SaveconvError):
    """Raised when a conversion plan cannot be resolved under the active policy."""


class RegistryError(SaveconvError):
    """Raised when a direction registry lookup or registration fails."""


class FixtureManifestError(SaveconvError):
    """Raised when fixture provenance data is malformed or mismatched."""
