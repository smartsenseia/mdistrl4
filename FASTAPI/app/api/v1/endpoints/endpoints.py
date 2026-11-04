import os
import time
import cv2

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from sqlalchemy.orm import Session
from datetime import datetime, timezone
from typing import List, Dict, Any

from app.db import models
from app.db.session import get_db

# Ajuste este import conforme a estrutura do projeto
from ALGORITHMS_AND_DATA.CameraRTSP import CameraRTSP


router = APIRouter()


# ==========================================================
# Câmera
# ==========================================================

CAMERA_URL = os.environ.get(
    "CAMERA_URL",
    "rtsp://admin:paoli13061991@192.168.1.64:554/Streaming/Channels/101"
)

camera = CameraRTSP(CAMERA_URL)

# Inicia a thread que captura os frames
camera.start()


def gerar_frames():
    """
    Obtém sempre o frame mais recente da câmera,
    converte para JPEG e envia como stream MJPEG.
    """

    while True:

        frame = camera.get_frame()

        # A câmera ainda pode estar conectando
        if frame is None:
            time.sleep(0.05)
            continue

        # Converte o frame OpenCV para JPEG
        sucesso, buffer = cv2.imencode(
            ".jpg",
            frame,
            [cv2.IMWRITE_JPEG_QUALITY, 80]
        )

        if not sucesso:
            continue

        frame_bytes = buffer.tobytes()

        # Formato MJPEG
        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n"
            + frame_bytes
            + b"\r\n"
        )


@router.get("/camera/video")
def video_camera():
    """
    Stream em tempo real da câmera.
    """

    return StreamingResponse(
        gerar_frames(),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )


# ==========================================================
# Medições
# ==========================================================

def orm_to_dict(obj: Any) -> Dict[str, Any]:
    """
    Converte um objeto SQLAlchemy (ORM) em dict usando as colunas reais da tabela.
    """
    return {c.name: getattr(obj, c.name) for c in obj.__table__.columns}


# 1) Listar Medições (GET)
@router.get("/", response_model=List[dict])
def read_measurements(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    rows = (
        db.query(models.Measurement)
        .order_by(models.Measurement.timestamp.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return [orm_to_dict(r) for r in rows]


# 2) Buscar por ID (GET)
@router.get("/{measurement_id}", response_model=dict)
def read_measurement(
    measurement_id: int,
    db: Session = Depends(get_db)
):
    measurement = (
        db.query(models.Measurement)
        .filter(models.Measurement.id == measurement_id)
        .first()
    )

    if not measurement:
        raise HTTPException(
            status_code=404,
            detail="Medição não encontrada."
        )

    return orm_to_dict(measurement)


# 3) Criar Medição (POST)
@router.post("/post", response_model=dict)
def create_measurement(
    measurement: dict,
    db: Session = Depends(get_db)
):
    # --- Passo A: Normalização do Timestamp ---
    ts = measurement.get("timestamp")

    if isinstance(ts, str):
        try:
            ts_norm = ts.replace("Z", "+00:00")
            dt = datetime.fromisoformat(ts_norm)

            if dt.tzinfo is not None:
                dt = (
                    dt.astimezone(timezone.utc)
                    .replace(tzinfo=None)
                )

            measurement["timestamp"] = dt

        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Formato de timestamp inválido. Use ISO 8601."
            )

    elif ts is not None and not isinstance(ts, datetime):
        raise HTTPException(
            status_code=400,
            detail="O campo timestamp deve ser uma string ISO ou datetime."
        )

    # --- Passo B: Sanitização ---
    allowed_columns = {
        c.name
        for c in models.Measurement.__table__.columns
    }

    cleaned_data = {
        k: v
        for k, v in measurement.items()
        if k in allowed_columns
    }

    # --- Passo C: Persistência ---
    try:
        new_measurement = models.Measurement(**cleaned_data)

        db.add(new_measurement)
        db.commit()
        db.refresh(new_measurement)

        return orm_to_dict(new_measurement)

    except TypeError as e:
        raise HTTPException(
            status_code=400,
            detail=f"Erro na estrutura dos dados: {e}"
        )


# 4) Atualizar Medição (PUT)
@router.put("/{measurement_id}", response_model=dict)
def update_measurement(
    measurement_id: int,
    measurement: dict,
    db: Session = Depends(get_db)
):
    db_measurement = (
        db.query(models.Measurement)
        .filter(models.Measurement.id == measurement_id)
        .first()
    )

    if not db_measurement:
        raise HTTPException(
            status_code=404,
            detail="Medição não encontrada para atualização."
        )

    allowed_columns = {
        c.name
        for c in models.Measurement.__table__.columns
    }

    for key, value in measurement.items():
        if key in allowed_columns and key != "id":
            setattr(db_measurement, key, value)

    db.commit()
    db.refresh(db_measurement)

    return orm_to_dict(db_measurement)


# 5) Deletar Medição (DELETE)
@router.delete("/{measurement_id}", response_model=dict)
def delete_measurement(
    measurement_id: int,
    db: Session = Depends(get_db)
):
    db_measurement = (
        db.query(models.Measurement)
        .filter(models.Measurement.id == measurement_id)
        .first()
    )

    if not db_measurement:
        raise HTTPException(
            status_code=404,
            detail="Medição não encontrada para exclusão."
        )

    db.delete(db_measurement)
    db.commit()

    return {
        "detail": "Medição excluída com sucesso."
    }