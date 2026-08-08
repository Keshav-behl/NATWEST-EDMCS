from sqlalchemy.orm import Session

from app.services.validation.change import NodeChange
from app.services.validation.rules import CUSTOM_RULES
from app.services.validation.structural import validate_structure


def validate_change(db: Session, change: NodeChange) -> list[str]:
    errors = list(validate_structure(db, change))
    for rule in CUSTOM_RULES:
        errors.extend(rule.check(db, change))
    return errors
