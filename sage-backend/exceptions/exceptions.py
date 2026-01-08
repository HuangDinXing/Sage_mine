class DocumentNotFoundError(Exception):
    pass


class DocumentUploadError(Exception):
    pass


class InvalidAPIKeyError(Exception):
    pass


class APIKeyNotFoundError(Exception):
    pass


class TaskNotFoundError(Exception):
    pass


class DatabaseMigrationError(Exception):
    """Raised when database migration fails during application startup."""
