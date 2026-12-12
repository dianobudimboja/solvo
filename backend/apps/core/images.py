"""Tratamento de fotos de perfil e logótipos.

Tudo o que é enviado é re-codificado aqui, nunca guardado tal como chegou:

- Valida que é mesmo uma imagem (abre e descodifica com Pillow), não confia
  na extensão nem no Content-Type enviados pelo cliente.
- Endireita a foto segundo a orientação EXIF e depois descarta todos os
  metadados — as fotos de telemóvel podem trazer coordenadas GPS de casa.
- Normaliza para um quadrado de 512 px em JPEG: ficheiros pequenos (rede
  móvel em Angola) e o mesmo formato em todo o lado.
- Foto de pessoa: recorte ao centro (preenche o círculo).
  Logótipo: encaixa sem cortar, com margem, sobre branco (um logo cortado
  deixa de ser o logo da empresa).
- Nome aleatório: cada envio tem URL nova, por isso nenhuma cache mostra a
  imagem antiga.
"""

import io
import uuid

from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError
from rest_framework.exceptions import ValidationError

MAX_UPLOAD_BYTES = 8 * 1024 * 1024
SIZE = 512
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP", "MPO"}  # MPO: JPEG de algumas câmaras
# Protege contra "bombas de descompressão" (imagens minúsculas em bytes mas
# com dimensões gigantes).
Image.MAX_IMAGE_PIXELS = 40_000_000


def process_profile_image(upload, *, mode: str) -> ContentFile:
    """Devolve um JPEG 512×512 limpo. `mode`: "avatar" (recorta) ou "logo" (encaixa)."""
    if upload is None:
        raise ValidationError({"image": "Escolhe uma imagem."})
    if upload.size > MAX_UPLOAD_BYTES:
        raise ValidationError({"image": "A imagem é demasiado grande (máximo 8 MB)."})

    try:
        image = Image.open(upload)
        image.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValidationError({"image": "O ficheiro não é uma imagem válida."}) from exc
    if image.format not in ALLOWED_FORMATS:
        raise ValidationError({"image": "Usa uma imagem JPEG, PNG ou WebP."})

    image = ImageOps.exif_transpose(image)

    if mode == "avatar":
        image = ImageOps.fit(image.convert("RGB"), (SIZE, SIZE), Image.Resampling.LANCZOS)
    elif mode == "logo":
        rgba = image.convert("RGBA")
        inner = int(SIZE * 0.84)  # margem de 8% de cada lado
        rgba.thumbnail((inner, inner), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (SIZE, SIZE), "#FFFFFF")
        canvas.paste(rgba, ((SIZE - rgba.width) // 2, (SIZE - rgba.height) // 2), rgba)
        image = canvas
    else:  # pragma: no cover - erro de programação
        raise ValueError(mode)

    out = io.BytesIO()
    # Sem argumento exif=: o JPEG sai sem metadados nenhuns.
    image.save(out, format="JPEG", quality=85, optimize=True, progressive=True)
    return ContentFile(out.getvalue(), name=f"{uuid.uuid4().hex}.jpg")


def replace_image(instance, field: str, new_file: ContentFile | None) -> None:
    """Troca (ou remove, com None) a imagem de `field` e apaga o ficheiro antigo."""
    file = getattr(instance, field)
    old_name = file.name or None
    storage = file.storage
    if new_file is None:
        setattr(instance, field, "")
    else:
        file.save(new_file.name, new_file, save=False)
    instance.save(update_fields=[field])
    if old_name and old_name != getattr(instance, field).name:
        storage.delete(old_name)


def absolute_url(request, file) -> str | None:
    """URL absoluto de um ficheiro (a app precisa do host, não de /media/...)."""
    if not file:
        return None
    url = file.url
    return request.build_absolute_uri(url) if request is not None else url
