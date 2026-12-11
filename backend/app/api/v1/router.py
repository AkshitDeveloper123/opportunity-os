from fastapi import APIRouter

from app.api.v1 import (
    admin,
    applications,
    assistant,
    auth,
    calendar,
    dashboard_notifications,
    inbox,
    learning,
    opportunities,
    profiles,
    sources,
    tasks,
    teams_achievements,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(profiles.router)
api_router.include_router(opportunities.router)
api_router.include_router(sources.router)
api_router.include_router(applications.router)
api_router.include_router(tasks.router)
api_router.include_router(calendar.router)
api_router.include_router(inbox.router)
api_router.include_router(learning.router)
api_router.include_router(teams_achievements.router)
api_router.include_router(dashboard_notifications.router)
api_router.include_router(assistant.router)
api_router.include_router(admin.router)
