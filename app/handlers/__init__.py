from __future__ import annotations

from aiogram import Router

from app.handlers import admin, group, lottery, points


def setup_routers() -> Router:
    router = Router()
    router.include_router(admin.router)
    router.include_router(points.router)
    router.include_router(lottery.router)
    router.include_router(group.router)
    return router

