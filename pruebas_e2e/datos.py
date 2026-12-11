"""
Datos mínimos para las pruebas de navegador.

Se crean en la base temporal de cada prueba (SQLite en memoria) y se
borran al terminarla. Las cuentas y su clave no existen en ningún
servidor.
"""

from datetime import timedelta
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.utils import timezone

from actividadesAPP.models import RegistroActividad
from comunidadAPP.models import Vecino
from delegacionesAPP.models import Delegacion
from seguridadAPP.models import PerfilUsuario, normalizar_rut
from seguridadAPP.perfiles import ADMINISTRADOR, ADMINISTRATIVO, SUPERVISOR
from seguridadAPP.roles import sincronizar_roles
from sgr_maestrosAPP.models import CatalogoActividad, Periodo

# Clave de las cuentas de prueba (solo existe en la base temporal).
CLAVE = "Navegador-SGR-2026"

# RUT válidos según Módulo 11, usados solo en estas pruebas.
RUT_ADMINISTRADOR = "11.111.111-1"
RUT_SUPERVISOR = "22.222.222-2"
RUT_ADMINISTRATIVO = "33.333.333-3"
RUT_VECINA_CENTRO = "12.345.678-5"
RUT_VECINO_PAMPA = "9.876.543-3"

CORREO_SUPERVISOR = "sergio.supervisor@laserena.cl"


def crear_delegacion(nombre, numero):
    return Delegacion.objects.create(
        nombre=nombre,
        direccion=f"Calle de prueba {numero}",
        encargado="Encargado de prueba",
        email=f"delegacion{numero}@laserena.cl",
        telefono=f"51200000{numero}",
        celular=f"91200000{numero}",
    )


def crear_usuario(perfil, rut, nombre, apellido, delegacion=None):
    rut = normalizar_rut(rut)
    usuario = get_user_model().objects.create_user(
        username=rut,
        email=f"{nombre.lower()}.{apellido.lower()}@laserena.cl",
        password=CLAVE,
        first_name=nombre,
        last_name=apellido,
    )
    PerfilUsuario.objects.create(usuario=usuario, rut=rut, delegacion=delegacion)
    usuario.groups.add(Group.objects.get(name=perfil))
    return usuario


def crear_equipo():
    """
    Roles del sistema, dos delegaciones y un usuario por perfil. El
    Supervisor y la Administrativa trabajan en la delegación Centro.
    """
    sincronizar_roles()
    centro = crear_delegacion("Delegación Centro", 1)
    pampa = crear_delegacion("Delegación Pampa", 2)
    return SimpleNamespace(
        centro=centro,
        pampa=pampa,
        administrador=crear_usuario(
            ADMINISTRADOR, RUT_ADMINISTRADOR, "Ana", "Administradora"
        ),
        supervisor=crear_usuario(
            SUPERVISOR, RUT_SUPERVISOR, "Sergio", "Supervisor", centro
        ),
        administrativo=crear_usuario(
            ADMINISTRATIVO, RUT_ADMINISTRATIVO, "Alicia", "Administrativa", centro
        ),
    )


def crear_operacion(equipo):
    """
    Período vigente, dos actividades del catálogo, un vecino en cada
    delegación y dos casos de la Administrativa en el tubo de seguimiento.
    """
    hoy = timezone.localdate()
    periodo = Periodo.objects.create(
        codigo="PER-E2E",
        nombre="Período de prueba",
        fecha_inicio=hoy - timedelta(days=30),
        fecha_fin=hoy + timedelta(days=30),
    )
    taller = CatalogoActividad.objects.create(
        codigo="TALLER-E2E", nombre="Taller comunitario"
    )
    visita = CatalogoActividad.objects.create(
        codigo="VISITA-E2E", nombre="Visita a terreno"
    )
    Vecino.objects.create(
        rut=normalizar_rut(RUT_VECINA_CENTRO),
        nombre="María Rojas",
        telefono="912345678",
        delegacion=equipo.centro,
    )
    Vecino.objects.create(
        rut=normalizar_rut(RUT_VECINO_PAMPA),
        nombre="Jorge Fuentes",
        telefono="987654321",
        delegacion=equipo.pampa,
    )
    for actividad, vecino, telefono in (
        (taller, "María Rojas", "912345678"),
        (visita, "Pedro Soto", "934567890"),
    ):
        RegistroActividad.objects.create(
            funcionario=equipo.administrativo.perfil,
            actividad=actividad,
            fecha_actividad=hoy,
            solicitante_tipo=RegistroActividad.TIPO_VECINO,
            nombre_usuario=vecino,
            telefono_usuario=telefono,
            detalle="Caso de prueba de navegador",
            ingresa_tubo=True,
        )
    return SimpleNamespace(periodo=periodo, taller=taller, visita=visita)
