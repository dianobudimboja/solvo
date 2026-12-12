"""Fotos de perfil e logótipos: o servidor nunca guarda o ficheiro tal como chega."""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from tests.conftest import TALATONA

GPS_TAG = 0x8825
ORIENTATION_TAG = 0x0112


def image_file(size=(1200, 800), fmt="JPEG", color="#2457F5", exif=None, name=None, mode="RGB"):
    buf = io.BytesIO()
    img = Image.new(mode, size, color)
    kwargs = {"exif": exif} if exif is not None else {}
    img.save(buf, format=fmt, **kwargs)
    ext = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}[fmt]
    return SimpleUploadedFile(name or f"foto.{ext}", buf.getvalue(), content_type=f"image/{ext}")


def saved_image(field_file) -> Image.Image:
    field_file.open("rb")
    try:
        img = Image.open(io.BytesIO(field_file.read()))
        img.load()
        return img
    finally:
        field_file.close()


def exif_with_gps_and_rotation():
    exif = Image.Exif()
    exif[ORIENTATION_TAG] = 6  # foto tirada com o telemóvel de lado
    exif[GPS_TAG] = {1: "S", 2: (8.0, 55.0, 0.0), 3: "E", 4: (13.0, 11.0, 0.0)}
    return exif


# --- Foto de perfil ---------------------------------------------------------


def test_avatar_upload_normaliza_e_remove_metadados(api, client_user):
    upload = image_file(size=(1200, 800), exif=exif_with_gps_and_rotation())
    r = api.put("/api/v1/me/avatar/", {"image": upload}, format="multipart")

    assert r.status_code == 200, r.data
    assert r.data["avatar"].startswith("http://testserver/media/avatars/")
    client_user.refresh_from_db()
    img = saved_image(client_user.avatar)
    assert img.format == "JPEG"
    assert img.size == (512, 512)
    exif = img.getexif()
    assert GPS_TAG not in exif and ORIENTATION_TAG not in exif


def test_avatar_respeita_orientacao_exif(api, client_user):
    # 1200×300 deitada + orientação 6 = foto em pé; o recorte central de uma
    # foto em pé fica com a cor de cima e de baixo, não com faixas laterais.
    buf = io.BytesIO()
    img = Image.new("RGB", (1200, 300), "#FF0000")
    img.paste(Image.new("RGB", (600, 300), "#0000FF"), (600, 0))
    exif = Image.Exif()
    exif[ORIENTATION_TAG] = 6
    img.save(buf, format="JPEG", exif=exif)
    upload = SimpleUploadedFile("rodada.jpg", buf.getvalue(), content_type="image/jpeg")

    assert api.put("/api/v1/me/avatar/", {"image": upload}, format="multipart").status_code == 200
    client_user.refresh_from_db()
    out = saved_image(client_user.avatar)
    top, bottom = out.getpixel((256, 10)), out.getpixel((256, 500))
    assert top[0] > 200 and top[2] < 60  # vermelho em cima
    assert bottom[2] > 200 and bottom[0] < 60  # azul em baixo


def test_trocar_avatar_apaga_o_ficheiro_antigo(api, client_user):
    api.put("/api/v1/me/avatar/", {"image": image_file()}, format="multipart")
    client_user.refresh_from_db()
    old_name = client_user.avatar.name
    storage = client_user.avatar.storage

    api.put("/api/v1/me/avatar/", {"image": image_file(color="#19C2A0")}, format="multipart")
    client_user.refresh_from_db()

    assert client_user.avatar.name != old_name
    assert not storage.exists(old_name)
    assert storage.exists(client_user.avatar.name)


def test_remover_avatar(api, client_user):
    api.put("/api/v1/me/avatar/", {"image": image_file()}, format="multipart")
    client_user.refresh_from_db()
    name, storage = client_user.avatar.name, client_user.avatar.storage

    r = api.delete("/api/v1/me/avatar/")

    assert r.status_code == 200 and r.data["avatar"] is None
    assert not storage.exists(name)


@pytest.mark.parametrize(
    "upload, message",
    [
        (
            SimpleUploadedFile("x.jpg", b"isto nao e uma imagem", content_type="image/jpeg"),
            "não é uma imagem",
        ),
        (
            SimpleUploadedFile(
                "x.gif", b"GIF89a\x01\x00\x01\x00\x00\x00\x00;", content_type="image/gif"
            ),
            "",
        ),
    ],
)
def test_avatar_rejeita_ficheiros_invalidos(api, upload, message):
    r = api.put("/api/v1/me/avatar/", {"image": upload}, format="multipart")
    assert r.status_code == 400
    assert message in str(r.data["image"])


def test_avatar_rejeita_ficheiros_demasiado_grandes(api, monkeypatch):
    monkeypatch.setattr("apps.core.images.MAX_UPLOAD_BYTES", 1000)
    r = api.put("/api/v1/me/avatar/", {"image": image_file()}, format="multipart")
    assert r.status_code == 400 and "grande" in str(r.data["image"])


def test_avatar_nao_muda_por_patch_em_me(api, client_user):
    """Sem atalho: um PATCH em /me/ não pode gravar ficheiros sem passar pela limpeza."""
    r = api.patch("/api/v1/me/", {"name": "Diano", "avatar": image_file()}, format="multipart")
    assert r.status_code == 200
    client_user.refresh_from_db()
    assert not client_user.avatar


def test_avatar_exige_sessao(anon):
    assert (
        anon.put("/api/v1/me/avatar/", {"image": image_file()}, format="multipart").status_code
        == 401
    )


# --- Logótipo da empresa ----------------------------------------------------


def test_logo_encaixa_sem_cortar_e_aparece_na_pesquisa(as_user, make_provider, anon):
    company = make_provider("Ngola Digital", kind="company", slugs=("manicure-pedicure",))
    client = as_user(company.user)
    # Logo muito largo e transparente: deve caber inteiro, sobre branco.
    upload = image_file(size=(1000, 200), fmt="PNG", color=(36, 87, 245, 255), mode="RGBA")

    r = client.put("/api/v1/providers/me/logo/", {"image": upload}, format="multipart")

    assert r.status_code == 200, r.data
    company.refresh_from_db()
    img = saved_image(company.logo)
    assert img.size == (512, 512)
    assert img.getpixel((5, 5)) == (255, 255, 255)  # margem branca
    assert img.getpixel((256, 256))[2] > 200  # o logo está no centro
    assert img.getpixel((60, 256))[2] > 200  # largura quase toda: não foi cortado

    lat, lng = TALATONA
    results = anon.get("/api/v1/providers/", {"lat": lat, "lng": lng}).data["results"]
    card = next(p for p in results if p["display_name"] == "Ngola Digital")
    assert card["avatar"].startswith("http://testserver/media/logos/")


def test_prestador_individual_mostra_a_foto_de_perfil(as_user, make_provider, anon):
    joana = make_provider("Joana Nails")
    as_user(joana.user).put("/api/v1/me/avatar/", {"image": image_file()}, format="multipart")

    detail = anon.get(f"/api/v1/providers/{joana.pk}/").data
    assert detail["avatar"].startswith("http://testserver/media/avatars/")


def test_logo_so_para_empresas(as_user, make_provider):
    joana = make_provider("Joana Nails", kind="individual")
    r = as_user(joana.user).put(
        "/api/v1/providers/me/logo/", {"image": image_file()}, format="multipart"
    )
    assert r.status_code == 400 and "empresas" in str(r.data["image"])


def test_logo_exige_perfil_de_prestador(api):
    assert (
        api.put(
            "/api/v1/providers/me/logo/", {"image": image_file()}, format="multipart"
        ).status_code
        == 403
    )


def test_remover_logo_volta_a_foto_da_pessoa(as_user, make_provider, anon):
    company = make_provider("Frio Total", kind="company")
    client = as_user(company.user)
    client.put("/api/v1/me/avatar/", {"image": image_file()}, format="multipart")
    client.put("/api/v1/providers/me/logo/", {"image": image_file()}, format="multipart")
    assert "/logos/" in anon.get(f"/api/v1/providers/{company.pk}/").data["avatar"]

    assert client.delete("/api/v1/providers/me/logo/").status_code == 200
    assert "/avatars/" in anon.get(f"/api/v1/providers/{company.pk}/").data["avatar"]
