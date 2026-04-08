"""Custom errors for conversion orchestration."""


class SaveconvError(Exception):
    """Base class for project-specific errors."""


class RegistryError(SaveconvError):
    """Raised when a direction registry lookup or registration fails."""
