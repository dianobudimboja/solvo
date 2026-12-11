from django.db import models


class Category(models.Model):
    """Árvore de dois níveis: vertical (pai) → serviço (filho)."""

    name = models.CharField("nome", max_length=80)
    slug = models.SlugField(unique=True)
    icon = models.CharField(
        "ícone", max_length=40, blank=True, help_text="Nome do ícone Lucide, ex.: 'scissors'."
    )
    parent = models.ForeignKey(
        "self", null=True, blank=True, related_name="children", on_delete=models.CASCADE
    )
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "categoria"
        verbose_name_plural = "categorias"

    def __str__(self) -> str:
        return f"{self.parent.name} › {self.name}" if self.parent_id else self.name

    @property
    def is_vertical(self) -> bool:
        return self.parent_id is None
