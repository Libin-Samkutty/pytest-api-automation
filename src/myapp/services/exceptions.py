class AuthError(Exception):
    """Base class for authentication/authorization failures."""


class InvalidCredentialsError(AuthError):
    pass


class InvalidTokenError(AuthError):
    pass


class ExpiredTokenError(AuthError):
    pass


class RefreshTokenReuseError(AuthError):
    """Raised when an already-rotated (or revoked) refresh token is replayed.

    Signals that the whole token family has been revoked as a precaution -
    the caller should treat this as a possible token-theft event.
    """


class ForbiddenError(Exception):
    """Raised when a user attempts to mutate a resource they don't own
    (e.g. a non-author editing/deleting an article)."""
