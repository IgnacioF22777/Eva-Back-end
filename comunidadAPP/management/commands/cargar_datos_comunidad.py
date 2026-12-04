"""
Carga datos de demostración de los módulos de comunidad, metas individuales
y regalos (Evaluación 3).

    python manage.py cargar_datos_comunidad

Completa lo que el comando cargar_datos_demo no llena y que la pauta pide
demostrar con datos representativos:

- territorios de la Delegación Centro y de la Delegación Las Compañías;
- vecinos y vecinas con RUT y teléfono válidos (ficticios);
- socios y directiva de una junta de vecinos de cada delegación;
- hitos de la gestión territorial con funcionario responsable;
- asignación de metas por funcionario y trimestre (metas individuales);
- campaña de regalos de Navidad con niños inscritos en ambas delegaciones.

Requiere que antes se hayan ejecutado import_data, importar_organizaciones,
cargar_cargos_metas y cargar_datos_demo (usa sus delegaciones, juntas de
vecinos y funcionarios demo). Todos los datos son ficticios.

Es idempotente: cada registro se busca por su clave natural, así que
ejecutarlo varias veces no duplica nada.
"""

from datetime import date, timedelta
from decimal import ROUND_CEILING, Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from beneficiosAPP.models import CampanaRegalo, NinoInscrito
from delegacionesAPP.models import Delegacion
from organizacionesAPP.models import OrganizacionComunitaria
from seguridadAPP.models import PerfilUsuario, normalizar_rut
from sgr_maestrosAPP.models import AsignacionMeta, Meta, Periodo

from comunidadAPP.models import Hito, MembresiaJunta, Territorio, Vecino

User = get_user_model()

CENTRO = "Delegación Centro"
COMPANIAS = "Delegación Las Compañías"
PERIODO = "2026-T4"

# Metas que el sistema calcula solo (no se ajustan por funcionario).
CODIGOS_AUTOMATICOS = {"SGR-SOLUCIONES-TUBO", "SGR-EMERGENCIA"}

TERRITORIOS = {
    CENTRO: [
        ("Barrio Inglés", "Entre Av. Francisco de Aguirre, Cienfuegos, Amunátegui y Colón."),
        ("Población Arauco", "Sector oriente del centro, alrededor de la plaza Arauco."),
        ("Villa Alameda", "Entre Av. Balmaceda y la ribera sur del río Elqui."),
    ],
    COMPANIAS: [
        ("Villa El Indio", "Sector norte de Las Compañías, entorno de la plaza El Indio."),
        ("Población Gabriela Mistral", "Entre Av. Islón y calle Esmeralda."),
        ("Villa Las Compañías", "Sector central de la delegación, entorno de la sede vecinal."),
    ],
}

# (número base del RUT, nombre, teléfono, territorio)
VECINOS = {
    CENTRO: [
        (12400101, "Margarita Inés Alfaro Rojas", "922935591", "Barrio Inglés"),
        (12400102, "Raúl Antonio Pastén Díaz", "933104276", "Barrio Inglés"),
        (12400103, "Elena Margarita Tapia Muñoz", "989425804", "Población Arauco"),
        (12400104, "Héctor Manuel Cortés Vega", "944718302", "Población Arauco"),
        (12400105, "Patricia Alejandra Rivera Soto", "956203917", "Villa Alameda"),
        (12400106, "Luis Alberto Godoy Pizarro", "967341025", "Villa Alameda"),
    ],
    COMPANIAS: [
        (12400201, "Rosa Elena Araya Castillo", "978452136", "Villa El Indio"),
        (12400202, "Pedro Pablo Cortés Leiva", "981236547", "Villa El Indio"),
        (12400203, "Carmen Gloria Torres Vega", "992347658", "Población Gabriela Mistral"),
        (12400204, "Juan Carlos Álvarez Rojas", "913458769", "Población Gabriela Mistral"),
        (12400205, "Verónica Paz Ahumada Tapia", "924569870", "Villa Las Compañías"),
        (12400206, "Óscar Iván Carvajal Muñoz", "935670981", "Villa Las Compañías"),
    ],
}

# Cargos de la directiva, en el orden de la lista de vecinos de cada delegación.
DIRECTIVA = [
    MembresiaJunta.PRESIDENTE,
    MembresiaJunta.SECRETARIO,
    MembresiaJunta.TESORERO,
]

# (delegación, nombre, descripción, días desde hoy, estado, territorio)
HITOS = [
    (CENTRO, "Operativo de limpieza en Barrio Inglés",
     "Operativo con la junta de vecinos y cuadrilla municipal.", -20, Hito.CUMPLIDO, "Barrio Inglés"),
    (CENTRO, "Reunión con la directiva de Población Arauco",
     "Revisión de solicitudes de iluminación y seguridad.", -3, Hito.EN_CURSO, "Población Arauco"),
    (CENTRO, "Entrega de regalos de Navidad en Villa Alameda",
     "Entrega a los niños inscritos en la campaña de Navidad.", 16, Hito.PENDIENTE, "Villa Alameda"),
    (COMPANIAS, "Inauguración de plaza activa en Villa El Indio",
     "Ceremonia con vecinos y Departamento de Deportes.", -12, Hito.CUMPLIDO, "Villa El Indio"),
    (COMPANIAS, "Mesa territorial de seguridad",
     "Coordinación con Seguridad Ciudadana y la junta de vecinos.", 7, Hito.PENDIENTE,
     "Población Gabriela Mistral"),
]

# (delegación, número base del RUT, nombre, apellido, sexo, años)
NINOS = [
    (CENTRO, 25100301, "Sofía", "Alfaro Pastén", NinoInscrito.FEMENINO, 4),
    (CENTRO, 25100302, "Benjamín", "Tapia Cortés", NinoInscrito.MASCULINO, 7),
    (CENTRO, 25100303, "Isidora", "Rivera Godoy", NinoInscrito.FEMENINO, 10),
    (COMPANIAS, 25100304, "Agustín", "Araya Torres", NinoInscrito.MASCULINO, 3),
    (COMPANIAS, 25100305, "Florencia", "Álvarez Ahumada", NinoInscrito.FEMENINO, 8),
]

# Funcionaria con metas individuales (recién contratada: 75 % de la meta del cargo).
FUNCIONARIA_ASIGNADA = "javiera.olivares"
PROPORCION_ASIGNADA = Decimal("0.75")


def con_dv(numero):
    suma, factor = 0, 2
    for digito in reversed(str(numero)):
        suma += int(digito) * factor
        factor = 2 if factor == 7 else factor + 1
    resto = 11 - suma % 11
    digito = {11: "0", 10: "K"}.get(resto, str(resto))
    # Mismo formato en que el modelo guarda el RUT, para buscarlo sin duplicar.
    return normalizar_rut(f"{numero}-{digito}")


class Command(BaseCommand):
    help = (
        "Carga datos de demostración de territorios, vecinos, juntas de vecinos, "
        "hitos, metas por funcionario y regalos. Se puede ejecutar varias veces."
    )

    def handle(self, *args, **opciones):
        self.hoy = timezone.localdate()
        self.conteo = {}
        delegaciones = self.delegaciones()

        with transaction.atomic():
            territorios = self.cargar_territorios(delegaciones)
            vecinos = self.cargar_vecinos(delegaciones, territorios)
            self.cargar_juntas(delegaciones, vecinos)
            self.cargar_hitos(delegaciones, territorios)
            self.cargar_asignaciones()
            self.cargar_regalos(delegaciones)

        resumen = ", ".join(f"{nombre}: {total}" for nombre, total in self.conteo.items())
        self.stdout.write(self.style.SUCCESS(f"Datos de comunidad listos ({resumen})."))

    def contar(self, nombre, creado):
        self.conteo.setdefault(nombre, 0)
        if creado:
            self.conteo[nombre] += 1

    def guardar(self, objeto):
        """Valida con las reglas del modelo antes de guardar."""
        objeto.full_clean()
        objeto.save()
        return objeto

    # ------------------------------------------------------------
    def delegaciones(self):
        encontradas = {d.nombre: d for d in Delegacion.objects.filter(nombre__in=TERRITORIOS)}
        faltantes = sorted(set(TERRITORIOS) - set(encontradas))
        if faltantes:
            raise CommandError(
                f"Faltan las delegaciones {', '.join(faltantes)}. Ejecute primero: python manage.py import_data"
            )
        return encontradas

    def funcionario(self, delegacion, username=None):
        perfiles = PerfilUsuario.objects.filter(
            delegacion=delegacion, usuario__is_active=True
        ).select_related("usuario")
        perfil = None
        if username:
            perfil = perfiles.filter(usuario__username=username).first()
        if perfil is None:
            perfil = (
                perfiles.filter(cargo__nombre__startswith="Territorial").first()
                or perfiles.first()
            )
        if perfil is None:
            raise CommandError(
                f"La {delegacion.nombre} no tiene funcionarios. Ejecute primero: "
                "python manage.py cargar_datos_demo --clave \"<clave>\""
            )
        return perfil.usuario

    # ------------------------------------------------------------
    def cargar_territorios(self, delegaciones):
        territorios = {}
        for nombre_delegacion, lista in TERRITORIOS.items():
            delegacion = delegaciones[nombre_delegacion]
            for nombre, descripcion in lista:
                territorio = Territorio.objects.filter(
                    delegacion=delegacion, nombre=nombre
                ).first()
                creado = territorio is None
                if creado:
                    territorio = self.guardar(Territorio(
                        delegacion=delegacion, nombre=nombre, descripcion=descripcion,
                    ))
                territorios[(nombre_delegacion, nombre)] = territorio
                self.contar("territorios", creado)
        return territorios

    def cargar_vecinos(self, delegaciones, territorios):
        vecinos = {}
        for nombre_delegacion, lista in VECINOS.items():
            delegacion = delegaciones[nombre_delegacion]
            vecinos[nombre_delegacion] = []
            for numero, nombre, telefono, nombre_territorio in lista:
                rut = con_dv(numero)
                vecino = Vecino.objects.filter(rut=rut).first()
                creado = vecino is None
                if creado:
                    vecino = self.guardar(Vecino(
                        rut=rut,
                        nombre=nombre,
                        telefono=telefono,
                        delegacion=delegacion,
                        territorio=territorios[(nombre_delegacion, nombre_territorio)],
                        direccion=f"{nombre_territorio}, La Serena",
                    ))
                vecinos[nombre_delegacion].append(vecino)
                self.contar("vecinos", creado)
        return vecinos

    def cargar_juntas(self, delegaciones, vecinos):
        for nombre_delegacion, delegacion in delegaciones.items():
            junta = (
                OrganizacionComunitaria.objects.filter(
                    delegacion=delegacion,
                    tipo=OrganizacionComunitaria.JUNTA_VECINOS,
                ).order_by("nombre").first()
            )
            if junta is None:
                self.stdout.write(self.style.WARNING(
                    f"{nombre_delegacion}: no hay juntas de vecinos importadas; se omiten socios "
                    "y directiva (ejecute importar_organizaciones)."
                ))
                continue

            for indice, vecino in enumerate(vecinos[nombre_delegacion]):
                if MembresiaJunta.objects.filter(
                    vecino=vecino, organizacion=junta, activo=True
                ).exists():
                    self.contar("membresías", False)
                    continue
                if indice < len(DIRECTIVA):
                    membresia = MembresiaJunta(
                        vecino=vecino, organizacion=junta,
                        tipo=MembresiaJunta.DIRIGENTE, cargo=DIRECTIVA[indice],
                        fecha_inicio=date(self.hoy.year, 3, 1),
                    )
                else:
                    membresia = MembresiaJunta(
                        vecino=vecino, organizacion=junta, tipo=MembresiaJunta.SOCIO,
                        fecha_inicio=date(self.hoy.year, 3, 1),
                    )
                self.guardar(membresia)
                self.contar("membresías", True)

    def cargar_hitos(self, delegaciones, territorios):
        responsables = {
            CENTRO: self.funcionario(delegaciones[CENTRO], "matias.araya"),
            COMPANIAS: self.funcionario(delegaciones[COMPANIAS], "felipe.munoz"),
        }
        for nombre_delegacion, nombre, descripcion, dias, estado, nombre_territorio in HITOS:
            delegacion = delegaciones[nombre_delegacion]
            if Hito.objects.filter(delegacion=delegacion, nombre=nombre).exists():
                self.contar("hitos", False)
                continue
            fecha = self.hoy + timedelta(days=dias)
            self.guardar(Hito(
                delegacion=delegacion,
                nombre=nombre,
                descripcion=descripcion,
                territorio=territorios[(nombre_delegacion, nombre_territorio)],
                responsable=responsables[nombre_delegacion],
                fecha_programada=fecha,
                estado=estado,
                fecha_cumplimiento=fecha if estado == Hito.CUMPLIDO else None,
            ))
            self.contar("hitos", True)

    def cargar_asignaciones(self):
        perfil = PerfilUsuario.objects.filter(
            usuario__username=FUNCIONARIA_ASIGNADA
        ).select_related("cargo").first()
        periodo = Periodo.objects.filter(codigo=PERIODO).first()
        if perfil is None or periodo is None or perfil.cargo_id is None:
            self.stdout.write(self.style.WARNING(
                "No se encontró la funcionaria demo o el período 2026-T4: se omiten las metas "
                "individuales (ejecute cargar_datos_demo)."
            ))
            return
        metas = Meta.objects.filter(
            periodo=periodo, cargo_id=perfil.cargo_id, activo=True
        ).select_related("actividad")
        for meta in metas:
            if AsignacionMeta.objects.filter(meta=meta, funcionario=perfil, activo=True).exists():
                self.contar("metas asignadas", False)
                continue
            automatica = meta.actividad.codigo in CODIGOS_AUTOMATICOS
            cantidad = meta.valor_objetivo
            if not automatica:
                cantidad = (meta.valor_objetivo * PROPORCION_ASIGNADA).to_integral_value(ROUND_CEILING)
            self.guardar(AsignacionMeta(
                meta=meta,
                funcionario=perfil,
                cantidad_exigida=max(cantidad, Decimal("1")) if not automatica else cantidad,
                ponderacion=meta.ponderacion,
                observacion=(
                    "Meta del cargo sin ajuste (cálculo automático)." if automatica else
                    "Funcionaria recién contratada: se le exige el 75 % de la meta del cargo."
                ),
            ))
            self.contar("metas asignadas", True)

    def cargar_regalos(self, delegaciones):
        anio = self.hoy.year
        campana = CampanaRegalo.objects.filter(tipo=CampanaRegalo.NAVIDAD, anio=anio).first()
        if campana is None:
            cierre = max(date(anio, 12, 18), self.hoy + timedelta(days=14))
            campana = self.guardar(CampanaRegalo(
                tipo=CampanaRegalo.NAVIDAD,
                anio=anio,
                fecha_inicio=self.hoy - timedelta(days=14),
                fecha_fin=cierre,
                edad_maxima=12,
            ))
            self.contar("campañas", True)
        else:
            self.contar("campañas", False)

        if not campana.inscripciones_abiertas(self.hoy):
            self.stdout.write(self.style.WARNING(
                f"La campaña {campana} no tiene inscripciones abiertas: no se inscriben niños."
            ))
            return

        for nombre_delegacion, numero, nombre, apellido, sexo, anios in NINOS:
            rut = con_dv(numero)
            if NinoInscrito.objects.filter(campana=campana, rut=rut, activo=True).exists():
                self.contar("niños inscritos", False)
                continue
            delegacion = delegaciones[nombre_delegacion]
            nacimiento = date(campana.fecha_fin.year - anios, 6, 15)
            nino = NinoInscrito(
                campana=campana, rut=rut, nombre=nombre, apellido=apellido,
                sexo=sexo, fecha_nacimiento=nacimiento,
            )
            nino.delegacion = delegacion
            nino.registrado_por = self.funcionario(delegacion)
            self.guardar(nino)
            self.contar("niños inscritos", True)
