
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.db import IntegrityError
from django.db.models import Count, DecimalField, OuterRef, Q, Subquery, Sum
from django.db.models.functions import Coalesce
from django.views.decorators.http import require_POST

from config import exportar
from seguridadAPP.models import Cargo

from .models import (
    CatalogoActividad,
    Periodo,
    DetallePeriodo,
    Meta,
)

from .forms import (
    CatalogoActividadForm,
    PeriodoForm,
    DetallePeriodoForm,
    MetaForm,
)


# ============================================================
# CRUD 1: CATÁLOGO DE ACTIVIDADES
# ============================================================

def filtrar_catalogo(request):
    """Filtros del listado del catálogo (también los usa la exportación)."""
    busqueda = request.GET.get("q", "").strip()
    estado = request.GET.get("estado", "activos")
    tipo = request.GET.get("tipo", "")

    actividades = CatalogoActividad.objects.all()

    if busqueda:
        actividades = actividades.filter(
            Q(codigo__icontains=busqueda)
            | Q(nombre__icontains=busqueda)
            | Q(area__icontains=busqueda)
            | Q(descripcion__icontains=busqueda)
        )

    if estado == "activos":
        actividades = actividades.filter(activo=True)
    elif estado == "inactivos":
        actividades = actividades.filter(activo=False)

    # Filtro por tipo de gestión (R5); un valor desconocido se ignora.
    tipos_validos = dict(CatalogoActividad.TIPO_GESTION_OPCIONES)
    if tipo in tipos_validos:
        actividades = actividades.filter(tipo_gestion=tipo)
    else:
        tipo = ""

    return actividades, busqueda, estado, tipo


@login_required
@permission_required("sgr_maestrosAPP.view_catalogoactividad", raise_exception=True)
def catalogo_lista(request):
    actividades, busqueda, estado, tipo = filtrar_catalogo(request)

    return render(
        request,
        "sgr_maestros/catalogo_lista.html",
        {
            "actividades": actividades,
            "busqueda": busqueda,
            "estado": estado,
            "tipo": tipo,
            "tipos_gestion": CatalogoActividad.TIPO_GESTION_OPCIONES,
            "total_activas": CatalogoActividad.objects.filter(
                activo=True
            ).count(),
            "total_inactivas": CatalogoActividad.objects.filter(
                activo=False
            ).count(),
        }
    )


@login_required
@permission_required("sgr_maestrosAPP.add_catalogoactividad", raise_exception=True)
def catalogo_crear(request):
    if request.method == "POST":
        form = CatalogoActividadForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Actividad registrada correctamente."
            )
            return redirect("sgr_maestros:catalogo_lista")
    else:
        form = CatalogoActividadForm()

    return render(
        request,
        "sgr_maestros/catalogo_form.html",
        {
            "form": form,
            "titulo": "Registrar actividad",
        }
    )


@login_required
@permission_required("sgr_maestrosAPP.change_catalogoactividad", raise_exception=True)
def catalogo_editar(request, pk):
    actividad = get_object_or_404(
        CatalogoActividad,
        pk=pk
    )

    if request.method == "POST":
        form = CatalogoActividadForm(
            request.POST,
            instance=actividad
        )

        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Actividad actualizada correctamente."
            )
            return redirect("sgr_maestros:catalogo_lista")
    else:
        form = CatalogoActividadForm(instance=actividad)

    return render(
        request,
        "sgr_maestros/catalogo_form.html",
        {
            "form": form,
            "titulo": "Editar actividad",
        }
    )


@login_required
@permission_required("sgr_maestrosAPP.change_catalogoactividad", raise_exception=True)
@require_POST
def catalogo_cambiar_estado(request, pk):
    actividad = get_object_or_404(
        CatalogoActividad,
        pk=pk
    )

    # Una actividad con metas activas no se da de baja: las metas
    # quedarían apuntando a una actividad que ya no está vigente.
    if actividad.activo and actividad.metas.filter(activo=True).exists():
        messages.error(
            request,
            f"La actividad '{actividad.nombre}' tiene metas activas. "
            "Dé de baja o reasigne esas metas antes de desactivarla."
        )
        return redirect("sgr_maestros:catalogo_lista")

    actividad.activo = not actividad.activo
    actividad.save(update_fields=["activo"])

    messages.success(
        request,
        "Estado de la actividad actualizado correctamente."
    )

    return redirect("sgr_maestros:catalogo_lista")


# ============================================================
# CRUD 2: GESTIÓN DE PERÍODOS
# ============================================================

def filtrar_periodos(request):
    """Filtros del listado de períodos (también los usa la exportación)."""
    busqueda = request.GET.get("q", "").strip()
    estado = request.GET.get("estado", "todos")

    # Suma de ponderaciones de las metas activas (subconsulta, para no
    # multiplicar filas con el conteo de detalles).
    suma_metas = Meta.objects.filter(
        periodo=OuterRef("pk"), activo=True
    ).values("periodo").annotate(
        total=Sum("ponderacion")
    ).values("total")

    periodos = Periodo.objects.annotate(
        total_detalles=Count("detalles", distinct=True),
        total_metas=Count("metas", distinct=True),
        suma_ponderaciones=Coalesce(
            Subquery(suma_metas, output_field=DecimalField()),
            0,
            output_field=DecimalField(),
        ),
    )

    if busqueda:
        periodos = periodos.filter(
            Q(codigo__icontains=busqueda)
            | Q(nombre__icontains=busqueda)
        )

    if estado == "abiertos":
        periodos = periodos.filter(cerrado=False)
    elif estado == "cerrados":
        periodos = periodos.filter(cerrado=True)

    return periodos, busqueda, estado


@login_required
@permission_required("sgr_maestrosAPP.view_periodo", raise_exception=True)
def periodo_lista(request):
    periodos, busqueda, estado = filtrar_periodos(request)

    return render(
        request,
        "sgr_maestros/periodo_lista.html",
        {
            "periodos": periodos,
            "busqueda": busqueda,
            "estado": estado,
            "total_abiertos": Periodo.objects.filter(cerrado=False).count(),
            "total_cerrados": Periodo.objects.filter(cerrado=True).count(),
        }
    )



def avisar_periodos_anidados(request, periodo):
    """
    Aviso informativo (no bloquea): el período queda dentro de otro más
    amplio o lo contiene. Por defecto, paneles y matrices muestran el más
    corto de los vigentes; el usuario puede elegir otro en el filtro.
    """
    contenedores = periodo.periodos_que_lo_contienen()
    contenidos = [
        otro for otro in Periodo.objects.filter(
            fecha_inicio__gte=periodo.fecha_inicio,
            fecha_fin__lte=periodo.fecha_fin,
        ).exclude(pk=periodo.pk).order_by("fecha_inicio")
        if not periodo._mismas_fechas(otro)
    ]
    if contenedores:
        codigos = ", ".join(p.codigo for p in contenedores)
        messages.info(
            request,
            f"El período {periodo.codigo} queda dentro de {codigos}. Mientras esté "
            "vigente, los paneles y las matrices lo mostrarán por defecto "
            "(se puede elegir el otro en el filtro de período).",
        )
    elif contenidos:
        codigos = ", ".join(p.codigo for p in contenidos)
        messages.info(
            request,
            f"El período {periodo.codigo} contiene a {codigos}. Mientras alguno de "
            "ellos esté vigente, los paneles y las matrices mostrarán por defecto "
            "ese período más corto (se puede elegir otro en el filtro de período).",
        )

@login_required
@permission_required("sgr_maestrosAPP.add_periodo", raise_exception=True)
def periodo_crear(request):
    if request.method == "POST":
        form = PeriodoForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Período registrado correctamente."
            )
            avisar_periodos_anidados(request, form.instance)
            return redirect("sgr_maestros:periodo_lista")
    else:
        form = PeriodoForm()

    return render(
        request,
        "sgr_maestros/periodo_form.html",
        {
            "form": form,
            "titulo": "Registrar período",
        }
    )


@login_required
@permission_required("sgr_maestrosAPP.change_periodo", raise_exception=True)
def periodo_editar(request, pk):
    periodo = get_object_or_404(Periodo, pk=pk)

    if periodo.cerrado:
        messages.error(
            request,
            "Este período está cerrado y no puede modificarse."
        )
        return redirect("sgr_maestros:periodo_lista")

    if request.method == "POST":
        form = PeriodoForm(
            request.POST,
            instance=periodo
        )

        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Período actualizado correctamente."
            )
            avisar_periodos_anidados(request, form.instance)
            return redirect("sgr_maestros:periodo_lista")
    else:
        form = PeriodoForm(instance=periodo)

    return render(
        request,
        "sgr_maestros/periodo_form.html",
        {
            "form": form,
            "titulo": "Editar período",
        }
    )


@login_required
@permission_required("sgr_maestrosAPP.delete_periodo", raise_exception=True)
def periodo_eliminar(request, pk):
    """
    Elimina un período solo si no tiene detalles ni metas asociados.
    Con registros asociados se conserva (integridad referencial): en ese
    caso corresponde cerrarlo, no borrarlo.
    """
    periodo = get_object_or_404(Periodo, pk=pk)

    tiene_dependencias = (
        periodo.detalles.exists() or periodo.metas.exists()
    )

    if tiene_dependencias:
        messages.error(
            request,
            f"El período '{periodo.codigo}' tiene detalles o metas "
            "asociados y no puede eliminarse. Ciérrelo para conservar "
            "su historial."
        )
        return redirect("sgr_maestros:periodo_lista")

    if request.method == "POST":
        codigo = periodo.codigo
        periodo.delete()

        messages.success(
            request,
            f"Período '{codigo}' eliminado correctamente."
        )
        return redirect("sgr_maestros:periodo_lista")

    return render(
        request,
        "seguridad/confirmar_eliminar.html",
        {
            "objeto": f"{periodo.codigo} - {periodo.nombre}",
            "tipo": "período",
            "aviso": (
                "El período no tiene detalles ni metas asociados, por lo "
                "que se eliminará definitivamente."
            ),
            "url_cancelar": "sgr_maestros:periodo_lista",
        }
    )


# ============================================================
# CRUD 3: DETALLE DE PERÍODO
# ============================================================

@login_required
@permission_required("sgr_maestrosAPP.view_detalleperiodo", raise_exception=True)
def detalle_periodo_lista(request):
    busqueda = request.GET.get("q", "").strip()
    estado = request.GET.get("estado", "activos")

    detalles = DetallePeriodo.objects.select_related(
        "periodo"
    ).all()

    if busqueda:
        detalles = detalles.filter(
            Q(nombre__icontains=busqueda)
            | Q(periodo__codigo__icontains=busqueda)
            | Q(periodo__nombre__icontains=busqueda)
        )

    if estado == "activos":
        detalles = detalles.filter(activo=True)
    elif estado == "inactivos":
        detalles = detalles.filter(activo=False)

    return render(
        request,
        "sgr_maestros/detalle_periodo_lista.html",
        {
            "detalles": detalles,
            "busqueda": busqueda,
            "estado": estado,
            "total_activos": DetallePeriodo.objects.filter(
                activo=True
            ).count(),
            "total_inactivos": DetallePeriodo.objects.filter(
                activo=False
            ).count(),
        }
    )


@login_required
@permission_required("sgr_maestrosAPP.add_detalleperiodo", raise_exception=True)
def detalle_periodo_crear(request):
    # Si ya existe un detalle inactivo con el mismo nombre en el período,
    # se reactiva ese registro en lugar de crear un duplicado. Se usa como
    # instancia del formulario para que la validación de unicidad no lo
    # rechace a sí mismo.
    inactivo = None

    if request.method == "POST":
        nombre = (request.POST.get("nombre") or "").strip()
        periodo_id = request.POST.get("periodo")

        if nombre and periodo_id:
            inactivo = DetallePeriodo.objects.filter(
                periodo_id=periodo_id,
                nombre__iexact=nombre,
                activo=False,
            ).first()

        form = DetallePeriodoForm(request.POST, instance=inactivo)

        if form.is_valid():
            detalle = form.save(commit=False)
            detalle.activo = True

            try:
                detalle.save()
            except IntegrityError:
                form.add_error(
                    "nombre",
                    "Ya existe un detalle con este nombre en el "
                    "período seleccionado."
                )
            else:
                if inactivo:
                    messages.success(
                        request,
                        "Se reactivó el detalle existente en lugar de "
                        "duplicarlo."
                    )
                else:
                    messages.success(
                        request,
                        "Detalle de período registrado correctamente."
                    )

                return redirect(
                    "sgr_maestros:detalle_periodo_lista"
                )
    else:
        form = DetallePeriodoForm()

    return render(
        request,
        "sgr_maestros/detalle_periodo_form.html",
        {
            "form": form,
            "titulo": "Registrar detalle de período",
        }
    )


@login_required
@permission_required("sgr_maestrosAPP.change_detalleperiodo", raise_exception=True)
def detalle_periodo_editar(request, pk):
    detalle = get_object_or_404(
        DetallePeriodo.objects.select_related("periodo"),
        pk=pk
    )

    if detalle.periodo.cerrado:
        messages.error(
            request,
            "No puedes modificar detalles de períodos cerrados."
        )
        return redirect(
            "sgr_maestros:detalle_periodo_lista"
        )

    if request.method == "POST":
        form = DetallePeriodoForm(
            request.POST,
            instance=detalle
        )

        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Detalle de período actualizado correctamente."
            )
            return redirect(
                "sgr_maestros:detalle_periodo_lista"
            )
    else:
        form = DetallePeriodoForm(instance=detalle)

    return render(
        request,
        "sgr_maestros/detalle_periodo_form.html",
        {
            "form": form,
            "titulo": "Editar detalle de período",
        }
    )


@login_required
@permission_required("sgr_maestrosAPP.delete_detalleperiodo", raise_exception=True)
@require_POST
def detalle_periodo_eliminar(request, pk):
    detalle = get_object_or_404(
        DetallePeriodo.objects.select_related("periodo"),
        pk=pk
    )

    if detalle.periodo.cerrado:
        messages.error(
            request,
            "No se puede cambiar el estado de detalles de períodos "
            "cerrados."
        )
        return redirect(
            "sgr_maestros:detalle_periodo_lista"
        )

    # Baja lógica: el detalle se conserva para no perder trazabilidad.
    detalle.activo = not detalle.activo
    detalle.save(update_fields=["activo"])

    if detalle.activo:
        messages.success(
            request,
            "Detalle de período reactivado correctamente."
        )
    else:
        messages.success(
            request,
            "Detalle de período dado de baja. Puede reactivarlo cuando "
            "sea necesario."
        )

    return redirect(
        "sgr_maestros:detalle_periodo_lista"
    )


# ============================================================
# CRUD 4: GESTIÓN DE METAS
# ============================================================

def filtrar_metas(request):
    """Filtros del listado de metas (también los usa la exportación)."""
    busqueda = request.GET.get("q", "").strip()
    estado = request.GET.get("estado", "activos")

    cargo_id = request.GET.get("cargo", "")

    metas = Meta.objects.select_related(
        "periodo",
        "actividad",
        "cargo",
    ).all()

    if busqueda:
        metas = metas.filter(
            Q(codigo__icontains=busqueda)
            | Q(nombre__icontains=busqueda)
            | Q(periodo__codigo__icontains=busqueda)
            | Q(actividad__nombre__icontains=busqueda)
            | Q(cargo__nombre__icontains=busqueda)
        )

    # Filtro por cargo: "sin" = metas generales; un id inválido se ignora.
    if cargo_id == "sin":
        metas = metas.filter(cargo__isnull=True)
    elif cargo_id.isdigit():
        metas = metas.filter(cargo_id=int(cargo_id))
    else:
        cargo_id = ""

    if estado == "activos":
        metas = metas.filter(activo=True)
    elif estado == "inactivos":
        metas = metas.filter(activo=False)

    return metas, busqueda, estado, cargo_id


@login_required
@permission_required("sgr_maestrosAPP.view_meta", raise_exception=True)
def meta_lista(request):
    metas, busqueda, estado, cargo_id = filtrar_metas(request)

    return render(
        request,
        "sgr_maestros/meta_lista.html",
        {
            "metas": metas,
            "busqueda": busqueda,
            "estado": estado,
            "cargo_id": cargo_id,
            "cargos": Cargo.objects.order_by("nombre"),
            "total_activas": Meta.objects.filter(activo=True).count(),
            "total_inactivas": Meta.objects.filter(activo=False).count(),
        }
    )


@login_required
@permission_required("sgr_maestrosAPP.add_meta", raise_exception=True)
def meta_crear(request):
    if request.method == "POST":
        form = MetaForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Meta registrada correctamente."
            )

            return redirect("sgr_maestros:meta_lista")
    else:
        form = MetaForm()

    return render(
        request,
        "sgr_maestros/meta_form.html",
        {
            "form": form,
            "titulo": "Registrar meta",
        }
    )


@login_required
@permission_required("sgr_maestrosAPP.change_meta", raise_exception=True)
def meta_editar(request, pk):
    meta = get_object_or_404(
        Meta.objects.select_related(
            "periodo",
            "actividad",
            "cargo",
        ),
        pk=pk
    )

    if meta.periodo.cerrado:
        messages.error(
            request,
            "No puedes modificar una meta de un período cerrado."
        )

        return redirect("sgr_maestros:meta_lista")

    if request.method == "POST":
        form = MetaForm(
            request.POST,
            instance=meta
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Meta actualizada correctamente."
            )

            return redirect("sgr_maestros:meta_lista")
    else:
        form = MetaForm(instance=meta)

    return render(
        request,
        "sgr_maestros/meta_form.html",
        {
            "form": form,
            "titulo": "Editar meta",
        }
    )


@login_required
@permission_required("sgr_maestrosAPP.change_meta", raise_exception=True)
@require_POST
def meta_cambiar_estado(request, pk):
    meta = get_object_or_404(
        Meta.objects.select_related(
            "periodo",
            "actividad",
            "cargo",
        ),
        pk=pk
    )

    if meta.periodo.cerrado:
        messages.error(
            request,
            "No puedes modificar metas de períodos cerrados."
        )

        return redirect("sgr_maestros:meta_lista")

    if not meta.activo and not meta.actividad.activo:
        messages.error(
            request,
            "No puedes reactivar una meta asociada "
            "a una actividad inactiva."
        )

        return redirect("sgr_maestros:meta_lista")

    # Al reactivar, la suma del período (y del cargo de la meta) no
    # puede superar el 100%.
    if not meta.activo:
        disponible = meta.ponderacion_disponible()

        if meta.ponderacion > disponible:
            ambito = (
                f"el cargo '{meta.cargo.nombre}' en el período"
                if meta.cargo_id else "el período"
            )
            messages.error(
                request,
                f"No puedes reactivar la meta: {ambito} superaría el "
                f"100% de ponderación (disponible: {disponible}%)."
            )

            return redirect("sgr_maestros:meta_lista")

    meta.activo = not meta.activo
    meta.save(update_fields=["activo"])

    messages.success(
        request,
        "Estado de la meta actualizado correctamente."
    )

    return redirect("sgr_maestros:meta_lista")


# ============================================================
# EXPORTACIÓN A EXCEL Y PDF
# ============================================================
# Cada exportación usa los mismos filtros y permisos que su listado, de
# modo que el archivo contiene exactamente lo que el usuario ve en pantalla.

ETIQUETAS_ESTADO = {
    "activos": "Activos",
    "inactivos": "Inactivos",
    "todos": "Todos",
    "abiertos": "Abiertos",
    "cerrados": "Cerrados",
}


def describir_filtros(busqueda, estado, **otros):
    """Texto con los filtros aplicados, para el encabezado del PDF."""
    partes = []
    if busqueda:
        partes.append(f'búsqueda "{busqueda}"')
    partes.append(f"estado: {ETIQUETAS_ESTADO.get(estado, 'Todos')}")
    for nombre, valor in otros.items():
        if valor:
            partes.append(f"{nombre}: {valor}")
    return "; ".join(partes)


# --- CATÁLOGO DE ACTIVIDADES ---

ENCABEZADOS_CATALOGO = [
    "Código", "Nombre", "Área", "Tipo de gestión", "Descripción", "Estado",
]


def datos_catalogo(request):
    actividades, busqueda, estado, tipo = filtrar_catalogo(request)
    filas = [
        [
            actividad.codigo,
            actividad.nombre,
            actividad.area,
            actividad.get_tipo_gestion_display(),
            actividad.descripcion,
            exportar.activo_inactivo(actividad.activo),
        ]
        for actividad in actividades
    ]
    tipo_texto = dict(CatalogoActividad.TIPO_GESTION_OPCIONES).get(tipo, "")
    return filas, describir_filtros(busqueda, estado, tipo=tipo_texto)


@login_required
@permission_required("sgr_maestrosAPP.view_catalogoactividad", raise_exception=True)
def exportar_catalogo_excel(request):
    filas, _ = datos_catalogo(request)
    return exportar.exportar_excel(
        "Catálogo de Actividades",
        ENCABEZADOS_CATALOGO,
        filas,
        "catalogo_actividades",
        usuario=request.user,
    )


@login_required
@permission_required("sgr_maestrosAPP.view_catalogoactividad", raise_exception=True)
def exportar_catalogo_pdf(request):
    filas, filtros = datos_catalogo(request)
    return exportar.exportar_pdf(
        "Catálogo de Actividades",
        ENCABEZADOS_CATALOGO,
        filas,
        "catalogo_actividades",
        usuario=request.user,
        anchos=[1, 2, 1.3, 1.5, 3, 0.9],
        horizontal=True,
        filtros=filtros,
    )


# --- PERÍODOS DE EVALUACIÓN ---

ENCABEZADOS_PERIODOS = [
    "Código", "Nombre", "Fecha de inicio", "Fecha de término",
    "Detalles", "Metas", "Ponderación de metas", "Estado",
]


def texto_ponderacion(periodo):
    """Igual que el listado: la suma por cargo, o el total si no hay cargos."""
    grupos = periodo.resumen_ponderaciones_por_cargo()
    if len(grupos) > 1 or (grupos and not grupos[0]["general"]):
        return "; ".join(
            f"{grupo['cargo']}: {exportar.a_texto(grupo['suma'])}%"
            + ("" if grupo["completo"] else " de 100%")
            for grupo in grupos
        )
    suma = exportar.a_texto(periodo.suma_ponderaciones)
    if periodo.suma_ponderaciones == 100:
        return f"{suma}%"
    return f"{suma}% de 100%"


def datos_periodos(request):
    periodos, busqueda, estado = filtrar_periodos(request)
    filas = [
        [
            periodo.codigo,
            periodo.nombre,
            periodo.fecha_inicio,
            periodo.fecha_fin,
            periodo.total_detalles,
            periodo.total_metas,
            texto_ponderacion(periodo),
            "Cerrado" if periodo.cerrado else "Abierto",
        ]
        for periodo in periodos
    ]
    return filas, describir_filtros(busqueda, estado)


@login_required
@permission_required("sgr_maestrosAPP.view_periodo", raise_exception=True)
def exportar_periodos_excel(request):
    filas, _ = datos_periodos(request)
    return exportar.exportar_excel(
        "Períodos de Evaluación",
        ENCABEZADOS_PERIODOS,
        filas,
        "periodos_evaluacion",
        usuario=request.user,
    )


@login_required
@permission_required("sgr_maestrosAPP.view_periodo", raise_exception=True)
def exportar_periodos_pdf(request):
    filas, filtros = datos_periodos(request)
    return exportar.exportar_pdf(
        "Períodos de Evaluación",
        ENCABEZADOS_PERIODOS,
        filas,
        "periodos_evaluacion",
        usuario=request.user,
        anchos=[1, 2, 1.1, 1.1, 0.8, 0.7, 2.6, 0.9],
        horizontal=True,
        filtros=filtros,
    )


# --- METAS ---

ENCABEZADOS_METAS = [
    "Código", "Nombre", "Período", "Cargo", "Actividad",
    "Valor objetivo", "Ponderación (%)", "Estado",
]


def datos_metas(request):
    metas, busqueda, estado, cargo_id = filtrar_metas(request)
    filas = [
        [
            meta.codigo,
            meta.nombre,
            meta.periodo.codigo,
            meta.cargo.nombre if meta.cargo else "Sin cargo (general)",
            meta.actividad.nombre,
            meta.valor_objetivo,
            meta.ponderacion,
            exportar.activo_inactivo(meta.activo),
        ]
        for meta in metas
    ]

    cargo_texto = ""
    if cargo_id == "sin":
        cargo_texto = "Sin cargo (general)"
    elif cargo_id:
        cargo = Cargo.objects.filter(pk=cargo_id).first()
        cargo_texto = cargo.nombre if cargo else ""

    return filas, describir_filtros(busqueda, estado, cargo=cargo_texto)


@login_required
@permission_required("sgr_maestrosAPP.view_meta", raise_exception=True)
def exportar_metas_excel(request):
    filas, _ = datos_metas(request)
    return exportar.exportar_excel(
        "Metas Municipales",
        ENCABEZADOS_METAS,
        filas,
        "metas",
        usuario=request.user,
    )


@login_required
@permission_required("sgr_maestrosAPP.view_meta", raise_exception=True)
def exportar_metas_pdf(request):
    filas, filtros = datos_metas(request)
    return exportar.exportar_pdf(
        "Metas Municipales",
        ENCABEZADOS_METAS,
        filas,
        "metas",
        usuario=request.user,
        anchos=[1, 2.2, 1, 1.6, 2, 1, 1, 0.9],
        horizontal=True,
        filtros=filtros,
    )
