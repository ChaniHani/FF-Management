"""Domain errors. The service raises them, and main.py maps them to HTTP status codes."""


class NotFoundError(Exception):
    """The flag (or tenant override) does not exist. Maps to 404."""


class ConflictError(Exception):
    """A flag with this key already exists. Maps to 409."""
