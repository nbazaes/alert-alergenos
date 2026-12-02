from dataclasses import dataclass
import shutil
import subprocess
import tempfile
from pathlib import Path

from ..config import ROOT_DIR


@dataclass
class LocalOCRResult:
    available: bool
    text: str
    confidence: float
    word_count: int
    reason: str | None = None


def extract_text_local_ocr(image_bytes: bytes) -> LocalOCRResult:
    """
    OCR 100% local usando el binario `tesseract` con salida TSV para medir confianza real.
    Usa `ml/tessdata/spa.traineddata` si existe en el proyecto, o el `spa` del sistema.
    Si falla o no está instalado el idioma español, devuelve confidence=0.0 para que la
    cascada escale a Gemini sin romper el flujo.
    """
    tesseract_bin = shutil.which("tesseract")
    if not tesseract_bin:
        return LocalOCRResult(False, "", 0.0, 0, "Binario tesseract no encontrado en el sistema.")

    local_tessdata = ROOT_DIR / "ml" / "tessdata"
    cmd = [tesseract_bin, "stdin", "stdout", "--psm", "6", "tsv"]

    if (local_tessdata / "spa.traineddata").exists():
        cmd = [
            tesseract_bin,
            "stdin",
            "stdout",
            "--tessdata-dir",
            str(local_tessdata),
            "-l",
            "spa",
            "--psm",
            "6",
            "tsv",
        ]
    else:
        # Verificar si `spa` está instalado en el sistema
        langs = subprocess.run(
            [tesseract_bin, "--list-langs"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if "spa" in (langs.stdout + langs.stderr).splitlines():
            cmd = [tesseract_bin, "stdin", "stdout", "-l", "spa", "--psm", "6", "tsv"]
        else:
            return LocalOCRResult(
                False,
                "",
                0.0,
                0,
                "Falta paquete de idioma español (spa.traineddata) para Tesseract local.",
            )

    try:
        with tempfile.NamedTemporaryFile(suffix=".jpg") as tmp:
            tmp.write(image_bytes)
            tmp.flush()
            run_cmd = [tmp.name if part == "stdin" else part for part in cmd]
            proc = subprocess.run(
                run_cmd,
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
    except Exception as exc:
        return LocalOCRResult(False, "", 0.0, 0, f"Error ejecutando Tesseract: {exc}")

    if proc.returncode != 0:
        return LocalOCRResult(False, "", 0.0, 0, proc.stderr.strip() or "Tesseract falló.")

    words: list[str] = []
    confs: list[float] = []
    for line in proc.stdout.splitlines()[1:]:
        parts = line.split("\t")
        if len(parts) < 12:
            continue
        conf_str = parts[10].strip()
        word = parts[11].strip()
        if not word:
            continue
        try:
            conf_val = float(conf_str)
        except ValueError:
            continue
        if conf_val >= 0:
            words.append(word)
            # Ignorar basura de 1 carácter en bordes al calcular la confianza media
            if len(word) >= 2:
                confs.append(conf_val / 100.0)

    if not words:
        return LocalOCRResult(True, "", 0.0, 0, "No se detectaron palabras legibles con OCR local.")

    avg_conf = (sum(confs) / len(confs)) if confs else 0.0
    return LocalOCRResult(
        available=True,
        text=" ".join(words),
        confidence=round(avg_conf, 3),
        word_count=len(words),
        reason=None,
    )
