from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Category


class CategoryChildSerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug", "icon"]


class CategorySerializer(serializers.ModelSerializer):
    children = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "icon", "children"]

    @extend_schema_field(CategoryChildSerializer(many=True))
    def get_children(self, obj):
        # Usa os filhos já pré-carregados pela view (sem consultas extra).
        return CategoryChildSerializer(obj.active_children, many=True).data
