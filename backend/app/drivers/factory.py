from __future__ import annotations

from app.config import Settings

from .base import RobotDriver


def create_driver(settings: Settings) -> RobotDriver:
    if settings.driver == "mock":
        from .mock import MockDriver

        return MockDriver(time_scale=settings.mock_time_scale)
    if settings.driver == "go2":
        try:
            from .go2_sdk import Go2SdkDriver
        except ImportError as exc:  # SDK or driver module not installed
            raise RuntimeError(
                "DRIVER=go2 needs unitree_sdk2py installed (see docs/ROBOT_DAY.md)"
            ) from exc
        return Go2SdkDriver(iface=settings.iface)
    raise ValueError(f"Unknown driver: {settings.driver}")
