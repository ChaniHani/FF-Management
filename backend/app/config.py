"""Runtime settings, read from environment variables prefixed with ``FF_``."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="FF_")

    # Local development: any localhost port, because Vite moves to the next port when one is busy.
    cors_origin_regex: str = r"http://(localhost|127\.0\.0\.1):\d+"
    # Used for the audit log when a request has no X-User-Name header.
    default_actor: str = "demo-user"
    # The audit log is in memory, so it is capped to keep memory use bounded.
    audit_max_entries: int = 1000
    # Level for the app's own logs (the "app.*" loggers). DEBUG also logs every evaluation.
    log_level: str = "INFO"
