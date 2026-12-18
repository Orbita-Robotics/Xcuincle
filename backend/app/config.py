from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    driver: Literal["mock", "go2"] = "mock"
    iface: str = "enp3s0"
    dds_domain: int = 0  # 0 on the real robot; the fake server uses 1 on lo
    mock_time_scale: float = 1.0  # >1 runs the mock faster than real time (tests)
    state_hz: float = 20.0
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # Safety limits
    max_vx: float = 0.5  # m/s
    max_vy: float = 0.5  # m/s
    max_vyaw: float = 1.0  # rad/s
    max_step_s: float = 5.0
    max_program_s: float = 60.0
    max_repeat: int = 5
    max_depth: int = 3
    heartbeat_timeout_s: float = 1.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
