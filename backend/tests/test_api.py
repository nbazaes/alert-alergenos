import uuid
import cv2
import numpy as np
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app


def _sharp_jpeg() -> bytes:
    img = np.full((600, 800, 3), 220, dtype=np.uint8)
    cv2.putText(img, "INGREDIENTES: Harina de trigo, caseinato de sodio", (20, 200), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (20, 20, 20), 2)
    cv2.putText(img, "Puede contener trazas de mani. Libre de huevo.", (20, 320), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (20, 20, 20), 2)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return buf.tobytes()


def test_full_api_flow(monkeypatch, tmp_path):
    monkeypatch.setenv("AI_ENGINE_MODE", "demo")
    get_settings.cache_clear()

    with TestClient(app) as client:
        # 1) Healthcheck
        r_health = client.get("/api/health")
        assert r_health.status_code == 200
        assert r_health.json()["status"] == "ok"

        # 2) Registro seudonimizado
        alias = f"tester_{uuid.uuid4().hex[:8]}"
        r_reg = client.post("/api/auth/register", json={"alias": alias, "password": "secretpassword"})
        assert r_reg.status_code == 201
        token = r_reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 3) Catálogo de los 14 alérgenos MINSAL
        r_cat = client.get("/api/profile/allergens-catalog")
        assert r_cat.status_code == 200
        assert len(r_cat.json()) == 14

        # 4) Guardar perfil de alergias
        r_prof = client.put(
            "/api/profile",
            headers=headers,
            json={
                "strict_traces": False,
                "restrictions": [{"allergen_code": "leche", "severity": "alergia"}],
            },
        )
        assert r_prof.status_code == 200
        assert len(r_prof.json()["restrictions"]) == 1

        # 5) Analizar etiqueta nítida (modo demo)
        r_scan = client.post(
            "/api/scans/analyze",
            headers=headers,
            data={"product_label": "Galleta de prueba"},
            files={"image": ("galleta.jpg", _sharp_jpeg(), "image/jpeg")},
        )
        assert r_scan.status_code == 200
        scan_data = r_scan.json()
        assert scan_data["verdict"] == "NO_APTO"
        scan_id = scan_data["scan_id"]

        # 6) Reportar error de lectura (feedback MLOps)
        r_fb = client.post(
            f"/api/scans/{scan_id}/feedback",
            headers=headers,
            json={
                "error_type": "otro",
                "expected_verdict": "NO_APTO",
                "comment": "Prueba de flujo de reporte",
            },
        )
        assert r_fb.status_code == 201

        # 7) Historial y resumen de evaluación/monitoreo
        r_hist = client.get("/api/scans/history", headers=headers)
        assert r_hist.status_code == 200
        assert len(r_hist.json()) >= 1

        r_eval = client.get("/api/evaluation/summary", headers=headers)
        assert r_eval.status_code == 200
        assert r_eval.json()["operational_monitoring"]["total_scans"] >= 1
        assert r_eval.json()["golden_dataset_report"] is not None

    get_settings.cache_clear()
