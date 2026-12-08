from datetime import datetime, timezone as dt_timezone

from django.conf import settings
from django.contrib.auth import SESSION_KEY, get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken


class SesionWebMovilTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="movil_sesion_test", password="TemporalPrueba456!")
        grupo, _ = Group.objects.get_or_create(name="Administrativo")
        self.user.groups.add(grupo)
        self.url = reverse("api_sesion_web")
        self.client = APIClient(enforce_csrf_checks=True)

    def token(self):
        return AccessToken.for_user(self.user)

    def post_token(self, token):
        return self.client.post(self.url, HTTP_AUTHORIZATION=f"Bearer {token}", secure=True)

    def test_jwt_abre_sesion_del_mismo_usuario(self):
        token = self.token()
        r = self.post_token(token)
        self.assertEqual(r.status_code, 204)
        self.assertIn(settings.SESSION_COOKIE_NAME, r.cookies)
        self.assertTrue(r.cookies[settings.SESSION_COOKIE_NAME]["httponly"])
        self.assertIn("no-store", r["Cache-Control"])
        self.assertEqual(self.client.session[SESSION_KEY], str(self.user.pk))
        limite = datetime.fromtimestamp(int(token["exp"]), tz=dt_timezone.utc)
        self.assertLessEqual(self.client.session.get_expiry_date(), limite)
        # Sin cabecera JWT: la cookie obtenida permite consultar su identidad.
        r = self.client.get(reverse("api_usuario_actual"), secure=True)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["id"], self.user.pk)

    def test_sin_token_no_crea_sesion(self):
        self.assertEqual(self.client.post(self.url, secure=True).status_code, 401)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_cookie_sola_no_autoriza_puente(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(self.url, secure=True).status_code, 401)

    def test_refresh_no_autoriza_puente(self):
        self.assertEqual(self.post_token(RefreshToken.for_user(self.user)).status_code, 401)

    def test_token_invalido(self):
        self.assertEqual(self.post_token("invalido").status_code, 401)

    def test_token_expirado(self):
        token = self.token()
        token["exp"] = 1
        self.assertEqual(self.post_token(token).status_code, 401)

    def test_cuenta_inactiva(self):
        token = self.token()
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        self.assertEqual(self.post_token(token).status_code, 401)

    def test_sin_perfil(self):
        self.user.groups.clear()
        self.assertEqual(self.post_token(self.token()).status_code, 403)

    def test_password_cambiada_invalida_token(self):
        token = self.token()
        self.user.set_password("NuevaPrueba456!")
        self.user.save(update_fields=["password"])
        self.assertEqual(self.post_token(token).status_code, 401)
