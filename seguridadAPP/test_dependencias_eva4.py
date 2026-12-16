"""
Pruebas de dependencias de la Evaluación 4 (OWASP A06: componentes vulnerables).

CP-E4-004  Django instalado es 5.2.20 o superior. La 5.2.19 tiene 7 CVE
           publicadas (entre ellas inyección SQL en los lookups range e in,
           y XSS en truncatechars_html) que se corrigen en la 5.2.20.
CP-E4-005  requirements.txt fija Django en una versión sin esas CVE, para que
           el servidor instale la versión corregida al desplegar.
"""
from pathlib import Path

import django
from django.conf import settings
from django.test import SimpleTestCase

VERSION_MINIMA = (5, 2, 20)


def _version_en_requirements():
    ruta = Path(settings.BASE_DIR) / "requirements.txt"
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if linea.lower().startswith("django=="):
            return tuple(int(p) for p in linea.split("==", 1)[1].split("."))
    return None


class DependenciasEva4Tests(SimpleTestCase):
    def test_cp_e4_004_django_instalado_sin_cve_conocidas(self):
        """CP-E4-004: Django instalado es 5.2.20 o superior."""
        self.assertGreaterEqual(django.VERSION[:3], VERSION_MINIMA)

    def test_cp_e4_005_requirements_fija_version_corregida(self):
        """CP-E4-005: requirements.txt fija Django 5.2.20 o superior."""
        version = _version_en_requirements()
        self.assertIsNotNone(version, "requirements.txt no fija Django")
        self.assertGreaterEqual(version, VERSION_MINIMA)
