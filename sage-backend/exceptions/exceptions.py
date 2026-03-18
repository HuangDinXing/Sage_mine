class AppError(Exception):
    """Base exception for all business logic errors."""

    def __init__(self, message: str = "An unexpected error occurred"):
        self.message = message
        super().__init__(self.message)


class NotFoundError(AppError):
    """Raised when a requested resource does not exist."""

    def __init__(self, resource: str = "Resource"):
        super().__init__(f"{resource} not found")


class PermissionDeniedError(AppError):
    """Raised when a user lacks permission to access a resource."""

    def __init__(self, message: str = "Permission denied"):
        super().__init__(message)


class ConflictError(AppError):
    """Raised when an operation conflicts with current state."""

    def __init__(self, message: str = "Resource conflict"):
        super().__init__(message)


class ValidationError(AppError):
    """Raised when business-level validation fails."""

    def __init__(self, message: str = "Validation failed"):
        super().__init__(message)


class DocumentNotFoundError(NotFoundError):
    def __init__(self) -> None:
        super().__init__("Document")


class DocumentUploadError(AppError):
    def __init__(self, message: str = "Document upload failed"):
        super().__init__(message)


class InvalidAPIKeyError(AppError):
    def __init__(self, message: str = "Invalid API key"):
        super().__init__(message)


class APIKeyNotFoundError(NotFoundError):
    def __init__(self) -> None:
        super().__init__("API key")


class TaskNotFoundError(NotFoundError):
    def __init__(self, message: str | None = None) -> None:
        if message:
            AppError.__init__(self, message)
        else:
            super().__init__("Task")


class DatabaseMigrationError(AppError):
    """Raised when database migration fails during application startup."""

    def __init__(self, message: str = "Database migration failed"):
        super().__init__(message)
