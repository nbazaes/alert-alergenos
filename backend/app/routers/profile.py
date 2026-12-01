from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, UserRestriction
from ..pipeline.taxonomy_matcher import get_taxonomy_catalog, get_valid_allergen_codes
from ..schemas import AllergenCatalogItem, ProfileResponse, ProfileUpdateRequest, RestrictionItem
from ..security import get_current_user

router = APIRouter(prefix="/api/profile", tags=["Perfil de Alergias"])


@router.get("/allergens-catalog", response_model=list[AllergenCatalogItem])
def list_allergens_catalog():
    return get_taxonomy_catalog()


@router.get("", response_model=ProfileResponse)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.query(UserRestriction).filter(UserRestriction.user_id == current_user.id).all()
    return ProfileResponse(
        user_id=current_user.id,
        alias=current_user.alias,
        strict_traces=current_user.strict_traces,
        restrictions=[
            RestrictionItem(allergen_code=r.allergen_code, severity=r.severity)
            for r in rows
        ],
        created_at=current_user.created_at,
    )


@router.put("", response_model=ProfileResponse)
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    valid_codes = get_valid_allergen_codes()
    seen: set[str] = set()
    cleaned: list[RestrictionItem] = []

    for item in payload.restrictions:
        if item.allergen_code not in valid_codes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Código de alérgeno inválido: {item.allergen_code}",
            )
        if item.allergen_code not in seen:
            seen.add(item.allergen_code)
            cleaned.append(item)

    current_user.strict_traces = payload.strict_traces
    db.query(UserRestriction).filter(UserRestriction.user_id == current_user.id).delete()
    for item in cleaned:
        db.add(
            UserRestriction(
                user_id=current_user.id,
                allergen_code=item.allergen_code,
                severity=item.severity,
            )
        )
    db.commit()
    db.refresh(current_user)

    return ProfileResponse(
        user_id=current_user.id,
        alias=current_user.alias,
        strict_traces=current_user.strict_traces,
        restrictions=cleaned,
        created_at=current_user.created_at,
    )
