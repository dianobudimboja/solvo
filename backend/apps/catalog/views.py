from django.db.models import Prefetch
from rest_framework import generics
from rest_framework.permissions import AllowAny

from .models import Category
from .serializers import CategorySerializer


class CategoryTreeView(generics.ListAPIView):
    """Verticais com os seus serviços. Público e sem paginação (lista curta)."""

    permission_classes = [AllowAny]
    serializer_class = CategorySerializer
    pagination_class = None

    def get_queryset(self):
        children = Category.objects.filter(is_active=True)
        return Category.objects.filter(parent__isnull=True, is_active=True).prefetch_related(
            Prefetch("children", queryset=children, to_attr="active_children")
        )
