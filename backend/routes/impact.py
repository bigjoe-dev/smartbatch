from fastapi import APIRouter, Depends

from backend.dependencies import get_impact_service
from backend.models import ImpactMetrics, RedirectItem, WeeklyImpact
from backend.services.base import ImpactService

router = APIRouter(prefix="/impact", tags=["impact"])


@router.get("", response_model=ImpactMetrics)
def get_impact(svc: ImpactService = Depends(get_impact_service)):
    return svc.get_current_impact()


@router.get("/weekly", response_model=list[WeeklyImpact])
def get_weekly_impact(svc: ImpactService = Depends(get_impact_service)):
    return svc.get_weekly_impact()


@router.get("/redirects", response_model=list[RedirectItem])
def get_redirects(svc: ImpactService = Depends(get_impact_service)):
    return svc.get_redirect_items()
