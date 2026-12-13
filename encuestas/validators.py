import os

from django.core.exceptions import ValidationError

MAX_PDF_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB


def validar_archivo_pdf(archivo):
    """Valida extensión .pdf, tamaño máximo y firma mágica %PDF-."""
    if not archivo:
        return

    nombre = getattr(archivo, "name", "") or ""
    ext = os.path.splitext(nombre)[1].lower()
    if ext != ".pdf":
        raise ValidationError("Solo se permiten archivos en formato PDF (.pdf).")

    size = getattr(archivo, "size", None)
    if size is not None and size > MAX_PDF_SIZE_BYTES:
        raise ValidationError("El archivo PDF no puede superar los 10 MB.")

    # Comprobar magic bytes del archivo para evitar archivos renombrados
    file_obj = getattr(archivo, "file", archivo)
    if hasattr(file_obj, "read"):
        pos = None
        if hasattr(file_obj, "tell"):
            try:
                pos = file_obj.tell()
            except (OSError, ValueError):
                pos = None
        try:
            if hasattr(file_obj, "seek"):
                file_obj.seek(0)
            cabecera = file_obj.read(5)
        finally:
            if hasattr(file_obj, "seek"):
                try:
                    file_obj.seek(pos if pos is not None else 0)
                except (OSError, ValueError):
                    pass

        if cabecera != b"%PDF-":
            raise ValidationError(
                "El archivo subido no parece un documento PDF válido."
            )
