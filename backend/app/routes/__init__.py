from fastapi import APIRouter

from . import (
    admin,
    billing,
    catalog,
    contact,
    content,
    diagnostic,
    gamification,
    goals,
    invite,
    me,
    orgs,
    roadmap,
)

api_router = APIRouter()
api_router.include_router(invite.router, tags=["invite"])
api_router.include_router(contact.router, tags=["contact"])
api_router.include_router(me.router, tags=["me"])
api_router.include_router(catalog.router, tags=["catalog"])
api_router.include_router(goals.router, tags=["goals"])
api_router.include_router(diagnostic.router, tags=["diagnostic"])
api_router.include_router(roadmap.router, tags=["roadmap"])
api_router.include_router(content.router, tags=["content"])
api_router.include_router(gamification.router, tags=["gamification"])
api_router.include_router(orgs.router, tags=["orgs"])
api_router.include_router(billing.router, tags=["billing"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
