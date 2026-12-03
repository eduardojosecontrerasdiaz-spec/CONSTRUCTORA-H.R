from datetime import datetime, timezone
import logging
from app.config.database import db
from app.models.auditoria import Auditoria

logger = logging.getLogger(__name__)


def registrar_auditoria(id_usuario, accion, entidad, id_entidad=None, descripcion=None):
    """
    Registra un evento transaccional en la bitácora de auditoría forense.
    Nunca propaga excepciones para no interrumpir el flujo del negocio.
    """
    try:
        if not id_usuario:
            return None
        nuevo_registro = Auditoria(
            id_usuario=id_usuario,
            accion=str(accion).upper().strip(),
            entidad=str(entidad).lower().strip(),
            id_entidad=id_entidad,
            descripcion=str(descripcion) if descripcion else None,
            fecha=datetime.now(timezone.utc)
        )
        db.session.add(nuevo_registro)
        db.session.commit()
        return nuevo_registro
    except Exception as exc:
        db.session.rollback()
        logger.warning("Fallo al registrar evento de auditoría: %s", exc)
        return None
