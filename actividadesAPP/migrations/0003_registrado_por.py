import django.db.models.deletion

from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("actividadesAPP", "0002_verificacion_tubo_y_evidencia"),
        ("seguridadAPP", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="registroactividad",
            name="registrado_por",
            field=models.ForeignKey(
                blank=True,
                editable=False,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="actividades_cargadas",
                to=settings.AUTH_USER_MODEL,
                verbose_name="Registrado por",
            ),
        ),
    ]