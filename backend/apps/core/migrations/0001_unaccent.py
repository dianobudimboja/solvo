from django.contrib.postgres.operations import UnaccentExtension
from django.db import migrations


class Migration(migrations.Migration):
    """Pesquisa sem acentos: "reparacao" encontra "Reparação"."""

    initial = True
    dependencies = []
    operations = [UnaccentExtension()]
