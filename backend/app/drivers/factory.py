from __future__ import annotations

from app.config import Settings

from .base import RobotDriver


def create_driver(settings: Settings) -> RobotDriver:
    if settings.driver == "mock":
        from .mock import MockDriver

        return MockDriver(time_scale=settings.mock_time_scale)
    if settings.driver == "go2":
        import importlib.util

        if importlib.util.find_spec("unitree_sdk2py") is None:
            raise RuntimeError("DRIVER=go2 needs unitree_sdk2py installed (see docs/ROBOT_DAY.md)")
        from .go2_sdk import Go2SdkDriver

        return Go2SdkDriver(iface=settings.iface, domain_id=settings.dds_domain)
    raise ValueError(f"Unknown driver: {settings.driver}")
