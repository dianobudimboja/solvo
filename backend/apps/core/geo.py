"""Utilitários geográficos.

Guardamos pontos em SRID 4326 (lat/lng do GPS) com ``geography=True``:
as distâncias calculadas pelo PostGIS vêm em metros reais, sem projecções.
"""

from django.contrib.gis.geos import Point
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

SRID = 4326

# Caixa larga à volta de Angola, para rejeitar coordenadas trocadas (lat↔lng).
ANGOLA_BBOX = {"lat": (-18.5, -4.0), "lng": (11.0, 24.5)}


def make_point(lat: float, lng: float) -> Point:
    # Atenção: o GEOS usa (x=lng, y=lat).
    return Point(float(lng), float(lat), srid=SRID)


def validate_angola(lat: float, lng: float) -> None:
    lat_ok = ANGOLA_BBOX["lat"][0] <= lat <= ANGOLA_BBOX["lat"][1]
    lng_ok = ANGOLA_BBOX["lng"][0] <= lng <= ANGOLA_BBOX["lng"][1]
    if not (lat_ok and lng_ok):
        raise serializers.ValidationError(
            "Localização fora de Angola. Confirma a latitude e a longitude."
        )


@extend_schema_field(
    {
        "type": "object",
        "properties": {"lat": {"type": "number"}, "lng": {"type": "number"}},
        "required": ["lat", "lng"],
    }
)
class LocationField(serializers.Field):
    """Lê e escreve ``{"lat": -8.9, "lng": 13.2}`` em vez de WKT/GeoJSON."""

    default_error_messages = {"invalid": "Usa o formato {'lat': número, 'lng': número}."}

    def to_representation(self, value):
        if value is None:
            return None
        return {"lat": round(value.y, 6), "lng": round(value.x, 6)}

    def to_internal_value(self, data):
        try:
            lat, lng = float(data["lat"]), float(data["lng"])
        except (TypeError, KeyError, ValueError):
            self.fail("invalid")
        validate_angola(lat, lng)
        return make_point(lat, lng)
