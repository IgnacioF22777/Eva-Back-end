from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.models import Group
from django.contrib.auth.views import (
    LoginView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.db.models import Count, ProtectedError, Q
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST

from delegacionesAPP.models import Delegacion, Servicio
from sgr_maestrosAPP.models import CatalogoActividad, Meta, Periodo
from tubo_gestionAPP.ambito import compromisos_visibles, delegacion_id_de, es_global
from tubo_gestionAPP.models import Compromiso
from tubo_gestionAPP.validadores import (
    desactivar_cargo,
    verificar_eliminacion_cargo,
)

from .perfiles import (
    ADMINISTRADOR,
    ADMINISTRATIVO,
    ETIQUETAS,
    PERFILES,
    SUPERVISOR,
    nombre_perfil,
    perfil_de,
    perfil_requerido,
)

from .forms import (
    CargoForm,
    LoginForm,
    RecuperarPasswordForm,
    UsuarioForm,
    RestablecerPasswordForm,
    RolForm,
)
from .models import Cargo, PerfilUsuario, normalizar_rut


User = get_user_model()

MAX_INTENTOS_LOGIN = 5
MINUTOS_BLOQUEO = 15


# ============================================================
# INICIO DE SESIÓN (RUT O CORREO)
# ============================================================

def clave_intentos(identificador):
    identificador = (identificador or "").strip().lower()

    if identificador and "@" not in identificador:
        identificador = normalizar_rut(identificador)

    return f"login_intentos:{identificador}"


class IniciarSesionView(LoginView):
    """
    Login con RUT o correo. Tras MAX_INTENTOS_LOGIN intentos fallidos
    la cuenta queda bloqueada temporalmente para frenar ataques de
    fuerza bruta.
    """

    template_name = "seguridad/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def post(self, request, *args, **kwargs):
        clave = clave_intentos(request.POST.get("username"))

        if cache.get(clave, 0) >= MAX_INTENTOS_LOGIN:
            # No se valida el formulario: así ni siquiera se comprueba
            # la contraseña mientras dure el bloqueo.
            form = self.get_form_class()(
                self.request,
                initial={"username": request.POST.get("username", "")}
            )
            return self.render_to_response(
                self.get_context_data(
                    form=form,
                    error_bloqueo=(
                        "Demasiados intentos fallidos. Intente "
                        f"nuevamente en {MINUTOS_BLOQUEO} minutos."
                    )
                ),
                status=429
            )

        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        cache.delete(clave_intentos(form.cleaned_data.get("username")))

        respuesta = super().form_valid(form)

        # Sin "recordar sesión", la sesión termina al cerrar el navegador.
        if not form.cleaned_data.get("recordar"):
            self.request.session.set_expiry(0)

        return respuesta

    def form_invalid(self, form):
        clave = clave_intentos(self.request.POST.get("username"))
        cache.set(clave, cache.get(clave, 0) + 1, MINUTOS_BLOQUEO * 60)

        return super().form_invalid(form)


# ============================================================
# RECUPERACIÓN DE CONTRASEÑA (FLUJO NATIVO DE DJANGO)
# ============================================================
# Flujo en cuatro pasos:
#   1. El usuario escribe su correo institucional.
#   2. Django genera un token firmado y envía el enlace por correo.
#   3. El usuario abre el enlace y define una contraseña nueva.
#   4. Se confirma el cambio y se le invita a iniciar sesión.
#
# El token vale PASSWORD_RESET_TIMEOUT segundos (1 hora), sirve una
# sola vez y se invalida si la contraseña o el último acceso cambian.
#
# Por privacidad, el sistema nunca revela si el correo existe: la
# respuesta es idéntica en ambos casos.

MAX_SOLICITUDES_RECUPERACION = 5
MINUTOS_BLOQUEO_RECUPERACION = 15

TEXTO_BLOQUEO_RECUPERACION = (
    "Ha solicitado demasiados enlaces de recuperación. "
    f"Intente nuevamente en {MINUTOS_BLOQUEO_RECUPERACION} minutos."
)


def clave_intentos_recuperacion(request):
    """
    Cuenta las solicitudes por dirección IP. Se limita por IP y no por
    correo para no revelar qué cuentas existen.

    La IP se toma de X-Real-IP, que Nginx sobrescribe y por lo tanto no
    puede falsificar el cliente. Como respaldo se usa el último valor de
    X-Forwarded-For (el que agrega nuestro proxy) y, por último, la
    dirección de la conexión.
    """
    ip = request.META.get("HTTP_X_REAL_IP", "").strip()

    if not ip:
        reenviadas = request.META.get("HTTP_X_FORWARDED_FOR", "")
        ip = reenviadas.split(",")[-1].strip()

    ip = ip or request.META.get("REMOTE_ADDR", "")

    return f"recuperacion_intentos:{ip or 'desconocida'}"


class RecuperarPasswordView(PasswordResetView):
    template_name = "seguridad/password_reset_form.html"
    form_class = RecuperarPasswordForm
    email_template_name = "seguridad/password_reset_email.txt"
    html_email_template_name = "seguridad/password_reset_email.html"
    subject_template_name = "seguridad/password_reset_subject.txt"
    success_url = reverse_lazy("seguridad:password_reset_done")

    extra_email_context = {
        "nombre_sistema": "Sistema de Gestión de Resultados",
        "nombre_institucion": "Municipalidad de La Serena",
        "minutos_vigencia": max(1, settings.PASSWORD_RESET_TIMEOUT // 60),
    }

    def dispatch(self, request, *args, **kwargs):
        if request.method == "POST":
            clave = clave_intentos_recuperacion(request)

            if cache.get(clave, 0) >= MAX_SOLICITUDES_RECUPERACION:
                return self.render_to_response(
                    self.get_context_data(
                        form=self.get_form_class()(request.POST),
                        error_bloqueo=TEXTO_BLOQUEO_RECUPERACION,
                    ),
                    status=429,
                )

        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        clave = clave_intentos_recuperacion(self.request)
        cache.set(
            clave,
            cache.get(clave, 0) + 1,
            MINUTOS_BLOQUEO_RECUPERACION * 60,
        )

        return super().form_valid(form)


class RecuperarPasswordEnviadoView(PasswordResetDoneView):
    template_name = "seguridad/password_reset_done.html"


class ConfirmarPasswordView(PasswordResetConfirmView):
    template_name = "seguridad/password_reset_confirm.html"
    form_class = RestablecerPasswordForm
    success_url = reverse_lazy("seguridad:password_reset_complete")
    post_reset_login = False


class RecuperarPasswordCompletoView(PasswordResetCompleteView):
    template_name = "seguridad/password_reset_complete.html"


# ============================================================
# CRUD 1: USUARIOS
# ============================================================

def verificar_puede_gestionar(editor, usuario):
    """Solo un superusuario puede modificar a otro superusuario."""
    if usuario.is_superuser and not editor.is_superuser:
        raise PermissionDenied(
            "No tiene permisos para modificar a este usuario."
        )


@login_required
@permission_required("auth.view_user", raise_exception=True)
def usuario_lista(request):
    usuarios = User.objects.select_related(
        "perfil",
        "perfil__delegacion",
    ).prefetch_related(
        "groups"
    ).order_by(
        "last_name",
        "first_name",
    )

    # Ámbito por delegación: el Administrador ve a todos los usuarios; el
    # Supervisor, solo a los funcionarios de su delegación (misma regla que
    # el resto de los módulos).
    if not es_global(request.user):
        propia = delegacion_id_de(request.user)
        if propia is None:
            usuarios = usuarios.none()
        else:
            usuarios = usuarios.filter(perfil__delegacion_id=propia, is_superuser=False)

    busqueda = request.GET.get("q", "").strip()
    rol = request.GET.get("rol", "")
    estado = request.GET.get("estado", "")

    if busqueda:
        usuarios = usuarios.filter(
            Q(first_name__icontains=busqueda)
            | Q(last_name__icontains=busqueda)
            | Q(email__icontains=busqueda)
            | Q(username__icontains=busqueda)
            | Q(perfil__rut__icontains=normalizar_rut(busqueda))
        ).distinct()

    if rol:
        usuarios = usuarios.filter(groups__pk=rol)

    if estado == "activos":
        usuarios = usuarios.filter(is_active=True)
    elif estado == "inactivos":
        usuarios = usuarios.filter(is_active=False)

    return render(
        request,
        "seguridad/usuario_lista.html",
        {
            "usuarios": usuarios,
            "roles": Group.objects.order_by("name"),
            "busqueda": busqueda,
            "rol_seleccionado": rol,
            "estado": estado,
        }
    )


@login_required
@permission_required("auth.add_user", raise_exception=True)
def usuario_crear(request):
    if request.method == "POST":
        form = UsuarioForm(request.POST, editor=request.user)

        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Usuario registrado correctamente."
            )
            return redirect("seguridad:usuario_lista")
    else:
        form = UsuarioForm(editor=request.user)

    return render(
        request,
        "seguridad/usuario_form.html",
        {
            "form": form,
            "titulo": "Registrar usuario",
        }
    )


@login_required
@permission_required("auth.change_user", raise_exception=True)
def usuario_editar(request, pk):
    usuario = get_object_or_404(User, pk=pk)
    verificar_puede_gestionar(request.user, usuario)

    if request.method == "POST":
        form = UsuarioForm(
            request.POST,
            instance=usuario,
            editor=request.user
        )

        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Usuario actualizado correctamente."
            )
            return redirect("seguridad:usuario_lista")
    else:
        form = UsuarioForm(instance=usuario, editor=request.user)

    return render(
        request,
        "seguridad/usuario_form.html",
        {
            "form": form,
            "titulo": "Editar usuario",
            "usuario_editado": usuario,
        }
    )


@login_required
@permission_required("auth.change_user", raise_exception=True)
def usuario_password(request, pk):
    usuario = get_object_or_404(User, pk=pk)
    verificar_puede_gestionar(request.user, usuario)

    if request.method == "POST":
        form = RestablecerPasswordForm(usuario, request.POST)

        if form.is_valid():
            form.save()
            # La contraseña que entrega el administrador es temporal.
            PerfilUsuario.objects.filter(usuario=usuario).update(
                debe_cambiar_password=True
            )
            messages.success(
                request,
                "Contraseña temporal asignada: el usuario deberá "
                "cambiarla en su próximo ingreso."
            )
            return redirect("seguridad:usuario_lista")
    else:
        form = RestablecerPasswordForm(usuario)

    return render(
        request,
        "seguridad/usuario_password.html",
        {
            "form": form,
            "usuario_editado": usuario,
        }
    )


@login_required
@permission_required("auth.change_user", raise_exception=True)
@require_POST
def usuario_cambiar_estado(request, pk):
    usuario = get_object_or_404(User, pk=pk)
    verificar_puede_gestionar(request.user, usuario)

    if usuario.pk == request.user.pk:
        messages.error(
            request,
            "No puede desactivar su propia cuenta."
        )
        return redirect("seguridad:usuario_lista")

    # Baja lógica: el usuario se conserva para mantener su historial.
    usuario.is_active = not usuario.is_active
    usuario.save(update_fields=["is_active"])

    messages.success(
        request,
        "Estado del usuario actualizado correctamente."
    )

    return redirect("seguridad:usuario_lista")


@login_required
@permission_required("auth.delete_user", raise_exception=True)
def usuario_eliminar(request, pk):
    usuario = get_object_or_404(User, pk=pk)
    verificar_puede_gestionar(request.user, usuario)

    if usuario.pk == request.user.pk:
        messages.error(
            request,
            "No puede eliminar su propia cuenta."
        )
        return redirect("seguridad:usuario_lista")

    if request.method == "POST":
        # Baja lógica: el usuario se conserva para no perder su historial.
        if usuario.is_active:
            usuario.is_active = False
            usuario.save(update_fields=["is_active"])

            messages.success(
                request,
                "Usuario dado de baja. Puede reactivarlo desde el listado "
                "cuando sea necesario."
            )
        else:
            messages.info(
                request,
                "El usuario ya estaba dado de baja."
            )

        return redirect("seguridad:usuario_lista")

    return render(
        request,
        "seguridad/confirmar_eliminar.html",
        {
            "objeto": usuario.get_full_name() or usuario.username,
            "tipo": "usuario",
            "accion": "dar de baja",
            "aviso": (
                "El usuario no se eliminará: quedará inactivo y podrá "
                "reactivarse más adelante. Su historial se conserva."
            ),
            "url_cancelar": "seguridad:usuario_lista",
        }
    )


# ============================================================
# CRUD 2: ROLES (GRUPOS Y PERMISOS)
# ============================================================

@login_required
@permission_required("auth.view_group", raise_exception=True)
def rol_lista(request):
    busqueda = request.GET.get("q", "").strip()

    roles = Group.objects.annotate(
        total_usuarios=Count("user", distinct=True),
        total_permisos=Count("permissions", distinct=True),
    ).order_by("name")

    if busqueda:
        # Se busca por el nombre que se ve en pantalla.
        visibles = [
            grupo for grupo, etiqueta in ETIQUETAS.items()
            if busqueda.lower() in etiqueta.lower()
        ]
        roles = roles.filter(
            Q(name__in=visibles)
            | (Q(name__icontains=busqueda) & ~Q(name__in=PERFILES))
        )

    return render(
        request,
        "seguridad/rol_lista.html",
        {
            "roles": roles,
            "busqueda": busqueda,
            "perfiles_base": PERFILES,
        }
    )


@login_required
@permission_required("auth.add_group", raise_exception=True)
def rol_crear(request):
    if request.method == "POST":
        form = RolForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Rol registrado correctamente."
            )
            return redirect("seguridad:rol_lista")
    else:
        form = RolForm()

    return render(
        request,
        "seguridad/rol_form.html",
        {
            "form": form,
            "titulo": "Registrar rol",
        }
    )


@login_required
@permission_required("auth.change_group", raise_exception=True)
def rol_editar(request, pk):
    rol = get_object_or_404(Group, pk=pk)

    if request.method == "POST":
        form = RolForm(request.POST, instance=rol)

        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Rol actualizado correctamente."
            )
            return redirect("seguridad:rol_lista")
    else:
        form = RolForm(instance=rol)

    return render(
        request,
        "seguridad/rol_form.html",
        {
            "form": form,
            "titulo": f"Editar rol: {nombre_perfil(rol.name)}",
        }
    )


@login_required
@permission_required("auth.delete_group", raise_exception=True)
def rol_eliminar(request, pk):
    rol = get_object_or_404(Group, pk=pk)

    # Los tres perfiles base sostienen el control de acceso del sistema
    # y no se eliminan. Un rol adicional solo se elimina si ya no tiene
    # usuarios: así nadie pierde sus permisos sin darse cuenta.
    if rol.name in PERFILES:
        messages.error(
            request,
            f"El rol '{nombre_perfil(rol.name)}' es un perfil base del sistema y no "
            "puede eliminarse."
        )
        return redirect("seguridad:rol_lista")

    if rol.user_set.exists():
        messages.error(
            request,
            f"El rol '{rol.name}' tiene usuarios asignados. Quíteselo a "
            "esos usuarios antes de eliminarlo."
        )
        return redirect("seguridad:rol_lista")

    if request.method == "POST":
        nombre = rol.name
        rol.delete()

        messages.success(
            request,
            f"Rol '{nombre}' eliminado correctamente."
        )
        return redirect("seguridad:rol_lista")

    return render(
        request,
        "seguridad/confirmar_eliminar.html",
        {
            "objeto": rol.name,
            "tipo": "rol",
            "aviso": (
                "El rol no tiene usuarios asignados y se eliminará "
                "definitivamente junto con su lista de permisos."
            ),
            "url_cancelar": "seguridad:rol_lista",
        }
    )


# ============================================================
# CRUD 3: CARGOS
# ============================================================

@login_required
@permission_required("seguridadAPP.view_cargo", raise_exception=True)
def cargo_lista(request):
    busqueda = request.GET.get("q", "").strip()
    estado = request.GET.get("estado", "activos")

    cargos = Cargo.objects.annotate(
        total_funcionarios=Count("funcionarios", distinct=True),
    ).order_by("nombre")

    if busqueda:
        cargos = cargos.filter(
            Q(nombre__icontains=busqueda)
            | Q(descripcion__icontains=busqueda)
        )

    if estado == "activos":
        cargos = cargos.filter(activo=True)
    elif estado == "inactivos":
        cargos = cargos.filter(activo=False)

    return render(
        request,
        "seguridad/cargo_lista.html",
        {
            "cargos": cargos,
            "busqueda": busqueda,
            "estado": estado,
            "total_activos": Cargo.objects.filter(activo=True).count(),
            "total_inactivos": Cargo.objects.filter(activo=False).count(),
        }
    )


@login_required
@permission_required("seguridadAPP.add_cargo", raise_exception=True)
def cargo_crear(request):
    if request.method == "POST":
        form = CargoForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, "Cargo registrado correctamente.")
            return redirect("seguridad:cargo_lista")
    else:
        form = CargoForm()

    return render(
        request,
        "seguridad/cargo_form.html",
        {"form": form, "titulo": "Registrar cargo"}
    )


@login_required
@permission_required("seguridadAPP.change_cargo", raise_exception=True)
def cargo_editar(request, pk):
    cargo = get_object_or_404(Cargo, pk=pk)

    if request.method == "POST":
        form = CargoForm(request.POST, instance=cargo)

        if form.is_valid():
            form.save()
            messages.success(request, "Cargo actualizado correctamente.")
            return redirect("seguridad:cargo_lista")
    else:
        form = CargoForm(instance=cargo)

    return render(
        request,
        "seguridad/cargo_form.html",
        {"form": form, "titulo": f"Editar cargo: {cargo.nombre}"}
    )


@login_required
@permission_required("seguridadAPP.change_cargo", raise_exception=True)
@require_POST
def cargo_cambiar_estado(request, pk):
    cargo = get_object_or_404(Cargo, pk=pk)

    if cargo.activo:
        # Baja lógica (CP-CAR-002): el cargo se conserva como historial.
        cargo.activo = desactivar_cargo(cargo.activo)
        mensaje = "Cargo dado de baja. Puede reactivarlo cuando lo necesite."
    else:
        cargo.activo = True
        mensaje = "Cargo reactivado correctamente."

    cargo.save(update_fields=["activo"])
    messages.success(request, mensaje)

    return redirect("seguridad:cargo_lista")


@login_required
@permission_required("seguridadAPP.delete_cargo", raise_exception=True)
def cargo_eliminar(request, pk):
    """
    Eliminación física solo sin dependencias (CP-CAR-001). Si hay
    funcionarios con el cargo, se bloquea y se ofrece la baja lógica.
    """
    cargo = get_object_or_404(Cargo, pk=pk)

    try:
        # Desde la Eva 3 las metas se definen por cargo (Meta.cargo).
        verificar_eliminacion_cargo(
            usuarios_asociados=cargo.funcionarios.count(),
            metas_asociadas=cargo.metas.count(),
        )
    except ProtectedError:
        messages.error(
            request,
            f"El cargo '{cargo.nombre}' tiene funcionarios o metas "
            "asociadas y no puede eliminarse. Puede darlo de baja para "
            "que no se asigne a nuevos usuarios."
        )
        return redirect("seguridad:cargo_lista")

    if request.method == "POST":
        nombre = cargo.nombre
        cargo.delete()
        messages.success(request, f"Cargo '{nombre}' eliminado correctamente.")
        return redirect("seguridad:cargo_lista")

    return render(
        request,
        "seguridad/confirmar_eliminar.html",
        {
            "objeto": cargo.nombre,
            "tipo": "cargo",
            "aviso": (
                "El cargo no tiene funcionarios asociados y se eliminará "
                "definitivamente."
            ),
            "url_cancelar": "seguridad:cargo_lista",
        }
    )


# ============================================================
# PANELES POR PERFIL
# ============================================================
# Cada perfil tiene su propio panel y no puede abrir el de otro:
# el decorador @perfil_requerido responde 403 si el perfil no calza.

PANEL_POR_PERFIL = {
    ADMINISTRADOR: "seguridad:panel_administrador",
    SUPERVISOR: "seguridad:panel_supervisor",
    ADMINISTRATIVO: "seguridad:panel_administrativo",
}


def resumen_compromisos(queryset=None):
    """Cantidad de compromisos por estado, sin consultas por fila."""
    resumen = {"verde": 0, "amarillo": 0, "rojo": 0, "total": 0}

    if queryset is None:
        queryset = Compromiso.objects.all()

    for fila in queryset.values("estado").annotate(
        total=Count("pk")
    ):
        if fila["estado"] in resumen:
            resumen[fila["estado"]] = fila["total"]

        resumen["total"] += fila["total"]

    return resumen


def datos_personales(usuario):
    perfil = getattr(usuario, "perfil", None)

    return {
        "perfil_usuario": perfil,
        "delegacion_usuario": perfil.delegacion if perfil else None,
        "cargo_usuario": perfil.cargo if perfil else "",
    }


@login_required
def panel(request):
    """Redirige a cada usuario al panel de su perfil."""
    perfil = perfil_de(request.user)

    if perfil is None:
        raise PermissionDenied(
            "Su usuario no tiene un perfil asignado. "
            "Contacte al administrador del sistema."
        )

    return redirect(PANEL_POR_PERFIL[perfil])


@perfil_requerido(ADMINISTRADOR)
def panel_administrador(request):
    compromisos_activos = Compromiso.objects.filter(activo=True)

    return render(
        request,
        "seguridad/panel_administrador.html",
        {
            "compromisos": resumen_compromisos(compromisos_activos),
            "total_usuarios": User.objects.count(),
            "usuarios_activos": User.objects.filter(is_active=True).count(),
            "total_delegaciones": Delegacion.objects.count(),
            "delegaciones_activas": Delegacion.objects.filter(
                activo=True
            ).count(),
            "delegaciones_inactivas": Delegacion.objects.filter(
                activo=False
            ).count(),
            "total_servicios": Servicio.objects.count(),
            "servicios_activos": Servicio.objects.filter(
                activo=True
            ).count(),
            "total_compromisos": Compromiso.objects.count(),
            "compromisos_inactivos": Compromiso.objects.filter(
                activo=False
            ).count(),
            "total_actividades": CatalogoActividad.objects.count(),
            "actividades_activas": CatalogoActividad.objects.filter(
                activo=True
            ).count(),
            "total_metas": Meta.objects.count(),
            "metas_activas": Meta.objects.filter(activo=True).count(),
            "periodos_abiertos": Periodo.objects.filter(cerrado=False).count(),
            "usuarios_por_perfil": Group.objects.filter(
                name__in=PERFILES
            ).annotate(total=Count("user")).order_by("name"),
            "ultimos_usuarios": User.objects.select_related(
                "perfil"
            ).order_by("-date_joined")[:5],
            "ultimos_compromisos": compromisos_activos.select_related(
                "delegacion"
            ).order_by("-pk")[:5],
        }
    )


@perfil_requerido(SUPERVISOR)
def panel_supervisor(request):
    contexto = datos_personales(request.user)
    delegacion = contexto["delegacion_usuario"]

    # Mismo ámbito que el tablero: su delegación y los compromisos aún
    # sin asignar. Sin delegación asignada no ve compromisos.
    compromisos = compromisos_visibles(
        request.user, Compromiso.objects.filter(activo=True)
    )

    contexto.update({
        "compromisos": resumen_compromisos(compromisos),
        "funcionarios_delegacion": (
            User.objects.filter(
                perfil__delegacion=delegacion,
                is_active=True,
            ).count()
            if delegacion else 0
        ),
        "actividades_activas": CatalogoActividad.objects.filter(
            activo=True
        ).count(),
        "metas_activas": Meta.objects.filter(activo=True).count(),
        "periodos_abiertos": Periodo.objects.filter(cerrado=False).count(),
        "ultimos_compromisos": compromisos.select_related(
            "delegacion"
        ).order_by("-pk")[:5],
    })

    return render(
        request,
        "seguridad/panel_supervisor.html",
        contexto
    )


def avisos_del_funcionario(usuario):
    """
    Lo que le asignaron al funcionario y debe atender: hitos a su cargo,
    actividades que le devolvieron para corregir y actividades que su
    Supervisor o el Administrador cargaron a su nombre y siguen pendientes.
    """
    from actividadesAPP.models import RegistroActividad
    from comunidadAPP.models import Hito

    hitos = Hito.objects.filter(
        responsable=usuario, activo=True, estado__in=[Hito.PENDIENTE, Hito.EN_CURSO]
    )
    propias = RegistroActividad.objects.filter(funcionario__usuario=usuario, activo=True)
    return {
        "hitos_a_cargo": hitos.count(),
        "proximos_hitos": hitos.select_related("delegacion").order_by("fecha_programada")[:3],
        "actividades_por_corregir": propias.filter(
            estado_verificacion__in=[RegistroActividad.RECHAZADA, RegistroActividad.ANTECEDENTES]
        ).count(),
        "actividades_cargadas_por_otros": propias.filter(
            estado_verificacion=RegistroActividad.PENDIENTE,
            registrado_por__isnull=False,
        ).exclude(registrado_por=usuario).count(),
    }


@perfil_requerido(ADMINISTRATIVO)
def panel_administrativo(request):
    contexto = datos_personales(request.user)

    # Solo los compromisos de su delegación.
    compromisos = compromisos_visibles(
        request.user, Compromiso.objects.filter(activo=True)
    )

    contexto.update(avisos_del_funcionario(request.user))
    contexto.update({
        "compromisos": resumen_compromisos(compromisos),
        "actividades": CatalogoActividad.objects.filter(
            activo=True
        ).order_by("nombre")[:6],
        "total_actividades_activas": CatalogoActividad.objects.filter(
            activo=True
        ).count(),
        "periodos_abiertos": Periodo.objects.filter(cerrado=False).count(),
        "ultimos_compromisos": compromisos.select_related(
            "delegacion"
        ).order_by("-pk")[:5],
    })

    return render(
        request,
        "seguridad/panel_administrativo.html",
        contexto
    )


# ============================================================
# CAMBIO DE CONTRASEÑA (OBLIGATORIO EN EL PRIMER INGRESO)
# ============================================================

@login_required
def cambiar_password(request):
    """
    Cambio de contraseña del propio usuario. Si su contraseña es temporal,
    el middleware CambioPasswordObligatorioMiddleware lo trae aquí y no le
    deja usar el sistema hasta que la cambie.
    """
    perfil = PerfilUsuario.objects.filter(usuario=request.user).first()
    obligatorio = bool(perfil and perfil.debe_cambiar_password)

    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)
        for campo in form.fields.values():
            campo.widget.attrs.setdefault("class", "form-control")

        if form.is_valid():
            usuario = form.save()
            update_session_auth_hash(request, usuario)
            if perfil:
                PerfilUsuario.objects.filter(pk=perfil.pk).update(
                    debe_cambiar_password=False
                )
            messages.success(request, "Contraseña actualizada correctamente.")
            return redirect("inicio")
    else:
        form = PasswordChangeForm(request.user)
        for campo in form.fields.values():
            campo.widget.attrs.setdefault("class", "form-control")

    form.fields["old_password"].label = (
        "Contraseña temporal" if obligatorio else "Contraseña actual"
    )
    form.fields["new_password1"].label = "Nueva contraseña"
    form.fields["new_password2"].label = "Confirmar nueva contraseña"

    return render(
        request,
        "seguridad/cambiar_password.html",
        {"form": form, "obligatorio": obligatorio},
    )
