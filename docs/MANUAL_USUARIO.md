# Manual de usuario · SGR, página web

**Sistema de Gestión de Resultados · Delegaciones Territoriales · Ilustre Municipalidad de La Serena**

Versión 1.0 · 15-12-2026 · Autor: Camilo Villalobos (equipo SGR)

> Todas las personas, RUT, correos y teléfonos que aparecen en las imágenes son **datos de demostración inventados**. En la imagen de delegaciones se difuminó la columna de encargados.

---

## Contenido

1. [Qué es el SGR](#1-qué-es-el-sgr)
2. [Entrar al sistema](#2-entrar-al-sistema)
3. [Cómo está organizada la pantalla](#3-cómo-está-organizada-la-pantalla)
4. [Funcionario](#4-funcionario)
5. [Coordinador](#5-coordinador)
6. [Administrador](#6-administrador)
7. [Otros módulos](#7-otros-módulos)
8. [Buscar, filtrar y exportar](#8-buscar-filtrar-y-exportar)
9. [Problemas comunes](#9-problemas-comunes)
10. [Glosario](#10-glosario)

---

## 1. Qué es el SGR

El SGR mide el trabajo de los funcionarios de las delegaciones municipales:

1. Cada **funcionario** registra las actividades que hace en el día.
2. El **coordinador** de su delegación revisa cada registro y lo aprueba o lo rechaza.
3. El sistema calcula el **puntaje** de cada funcionario frente a sus metas del trimestre. Un **semáforo** muestra si va al día.

Hay tres perfiles, y cada uno ve solo lo que le corresponde:

| Perfil | Quién es | Qué puede hacer |
|---|---|---|
| **Funcionario** | Quien atiende a los vecinos en terreno o en la oficina | Registrar sus actividades, ver su matriz y registrar avances de los compromisos de su delegación |
| **Coordinador** | El delegado o jefe de una delegación | Verificar los registros de su equipo, ver el puntaje del equipo, asignar compromisos y registrar ausencias, felicitaciones y reclamos |
| **Administrador** | El encargado del sistema en la municipalidad | Todo lo anterior en todas las delegaciones, más los usuarios, las delegaciones, el catálogo, los períodos y las metas |

**Regla de oro.** El Coordinador y el Funcionario solo ven su propia delegación. Si se intenta abrir algo de otra delegación, el sistema responde «No tiene permisos para acceder a esta sección».

---

## 2. Entrar al sistema

### 2.1 Iniciar sesión

![Pantalla de inicio de sesión](manual/img/01_login.jpg)

1. Abra la dirección del SGR en el navegador.
2. En **RUT o correo electrónico**, escriba su RUT, con o sin puntos (por ejemplo `12.345.678-5` o `123456785`), o su correo institucional.
3. Escriba su **contraseña** y presione **Ingresar**.
4. El sistema lo lleva a **Mi panel**, que es distinto según su perfil.

> **Bloqueo por seguridad.** Después de **5 intentos fallidos**, la cuenta queda bloqueada **15 minutos**, aunque luego escriba la clave correcta. Espere y vuelva a intentar. El bloqueo es el mismo en la página web y en la app SGR Móvil.

No marque **Recordar sesión** en un computador compartido.

### 2.2 Primer ingreso: contraseña temporal

Cuando el Administrador crea su cuenta o le restablece la clave, la contraseña es **temporal**. En el primer ingreso el sistema lo lleva a **Cambiar contraseña** y no lo deja usar ninguna otra página hasta que la cambie.

![Cambiar contraseña](manual/img/03_cambiar_password.jpg)

1. Escriba la **contraseña actual**, que es la temporal que le entregaron.
2. Escriba la **nueva contraseña** dos veces. Debe tener al menos 8 caracteres y no puede ser solo números, una clave común ni parecida a su nombre o correo.
3. Presione **Guardar contraseña**.

Puede cambiar su clave cuando quiera con el enlace **Cambiar contraseña**, abajo a la izquierda, bajo su nombre.

### 2.3 Olvidé mi contraseña

![Recuperar contraseña](manual/img/02_recuperar.jpg)

1. En la pantalla de ingreso, presione **¿Olvidó su contraseña?**
2. Escriba el correo registrado en su cuenta y presione **Enviar enlace de recuperación**.
3. Abra el correo y siga el enlace para definir una nueva clave.

Por seguridad, la pantalla muestra siempre el mismo mensaje, exista o no una cuenta con ese correo. Si no le llega nada, revise la carpeta de spam o pida al Administrador que le restablezca la clave.

### 2.4 Cerrar sesión

Presione el ícono de salida, la flecha junto a su nombre abajo a la izquierda. Hágalo siempre en computadores compartidos.

---

## 3. Cómo está organizada la pantalla

![Panel del Funcionario con el menú lateral](manual/img/10_panel_funcionario.jpg)

- **Menú lateral (izquierda).** Tiene todas las secciones a las que su perfil tiene acceso, agrupadas en General, Actividades, Territorio, Gestión SGR, Matriz SGR, Regalos, Emergencias y Seguridad. Los grupos con flecha se abren con un clic.
- **Mi panel.** Es el resumen de su perfil, con accesos directos a lo más usado.
- **Inicio.** Es la portada pública de las delegaciones.
- **Abajo a la izquierda.** Están su nombre, su perfil, el enlace **Cambiar contraseña** y el botón para salir.

Si usted no ve una opción del menú que aparece en este manual, es porque su perfil no la tiene.

---

## 4. Funcionario

### 4.1 Mi panel

Muestra sus datos (RUT, delegación y cargo), cuántas actividades hay en el catálogo y los botones **Registrar actividad del día** y **Ver compromisos y registrar avance**.

Si alguna de sus actividades fue **rechazada** o el coordinador **pidió más antecedentes**, aparece un aviso amarillo arriba con el botón **Corregir**.

### 4.2 Registrar una actividad

Menú **Actividades → Mis actividades → + Nueva Actividad**, o el botón **Registrar actividad del día** de su panel.

![Formulario para registrar una actividad](manual/img/12_registrar_actividad.jpg)

1. **Actividad realizada.** Elíjala de la lista, por ejemplo «Visita a terreno».
2. **Fecha de la actividad.**
3. **Tipo de solicitante.** Indique si fue un vecino o usuario, o un delegado.
4. **Nombre y teléfono del vecino.** El teléfono debe ser chileno, de 9 dígitos o con +56. **Si falta el nombre o el teléfono no es válido, el registro se guarda igual pero no suma puntaje.**
5. **RUT del vecino (opcional).** Sirve para encontrar el caso después.
6. **Detalle de la gestión.** Qué se hizo, en hasta 1.000 caracteres.
7. **Evidencia (opcional).** Una foto, acta o documento en PDF, JPG o PNG, de hasta 10 MB.
8. **Ingresar al tubo de seguimiento.** Márquelo si la solicitud necesita seguimiento hasta solucionarse, e indique si **es una emergencia** y su **estado** (En proceso, Derivado, Solucionado o No aplica).
9. Presione **Registrar actividad**.

El sistema pone solo su nombre, la fecha de ingreso y un código como `ACT-2026-000524`.

**Reglas que conviene saber:**

| Regla | Qué significa |
|---|---|
| Máximo **7 ingresos por día** | El octavo se rechaza. En «Mis actividades» se ven los cupos que quedan hoy. |
| Semana cerrada | Lo de semanas anteriores se puede ingresar **hasta el lunes siguiente**. |
| Contacto válido | Sin nombre o teléfono válido, la actividad **no suma**. |
| Gestiones del delegado | **No suman** puntaje. |
| Actividades preparatorias | **No suman** puntos. Solo suman las de ejecución. |
| Verificación | **Solo suman las actividades aprobadas** por el coordinador. Una actividad aprobada ya no se puede modificar. |

### 4.3 Mis actividades

![Mis actividades](manual/img/11_mis_actividades.jpg)

Muestra lo que lleva registrado: los ingresos de hoy, los cupos disponibles y una tabla con cada actividad. La columna **Verificación** dice en qué está cada registro:

- **Pendiente:** el coordinador todavía no lo revisa.
- **Aprobada:** suma a su meta y ya no se puede editar.
- **Rechazada** o **Solicitud de más antecedentes:** corrija el registro con la información que pidió el coordinador para que lo vuelva a revisar.

Con **Exportar a PDF** o **Exportar a Excel** puede descargar su listado.

### 4.4 Mi matriz: su puntaje

Menú **Actividades → Mi matriz**. Elija el **período** (trimestre) y presione **Consultar**.

![Mi matriz](manual/img/13_mi_matriz.jpg)

- **Puntaje final.** Es su resultado del trimestre. Se explica debajo: base, felicitaciones (+10 % cada una), reclamos (−20 % cada uno) y días de ausencia.
- **Detalle de metas.** Cada meta de su cargo aparece con la **meta**, la **meta ajustada** por ausencias, el **avance** (registros aprobados), el **cumplimiento** y la **ponderación**, es decir, cuánto pesa esa meta en el total.

**Cómo se calcula, en simple:**

- El cumplimiento de cada meta es su avance dividido por la meta. Una meta no puede pasar de **120 %**.
- El puntaje es la suma de cada cumplimiento multiplicado por su ponderación. Las ponderaciones de un cargo suman 100 %.
- Si estuvo ausente, por vacaciones o licencia por ejemplo, la meta **baja en proporción** a los días hábiles que faltó.
- El puntaje final queda siempre entre **0 y 120**.

**El semáforo** compara su puntaje con lo que debería llevar a la fecha. Por ejemplo, a 53 de 64 días hábiles del trimestre se espera un 82,81 %.

| Color | Significado |
|---|---|
| Verde | Va al día: su puntaje es igual o mayor a lo esperado a la fecha |
| Naranja | Va atrasado, pero tiene al menos el 60 % de lo esperado |
| Rojo | Tiene menos del 60 % de lo esperado |

### 4.5 Tubo de seguimiento

Menú **Actividades → Tubo de seguimiento**. Aquí están las solicitudes de vecinos que marcó como **Ingresar al tubo**. Todo el equipo de la delegación puede verlas, pero cada funcionario actualiza solo las suyas mientras no estén aprobadas. Puede filtrar por estado, funcionario, fechas o **Solo emergencias**.

### 4.6 Compromisos: registrar un avance

Menú **Tubo de Gestión**. Los compromisos son tareas más grandes de la delegación, por ejemplo «Reposición de contenedores de basura». El coordinador se los asigna, y usted informa cuánto ha avanzado:

1. Busque el compromiso y presione **Avance**.
2. Indique el **porcentaje de avance**, que **nunca puede ser menor** que el anterior, y adjunte una **evidencia**, que es obligatoria.
3. Guarde. El cumplimiento y el semáforo del compromiso se actualizan solos.

---

## 5. Coordinador

### 5.1 Mi panel

![Panel del Coordinador](manual/img/20_panel_coordinador.jpg)

Muestra cuántos funcionarios, compromisos y metas activas tiene su delegación, cuántos compromisos están **en rojo**, los compromisos recientes y accesos a sus tareas de supervisión.

### 5.2 Verificar las actividades del equipo

Menú **Actividades → Verificación de actividades**. Esta es la tarea más importante del coordinador: **solo lo que usted aprueba suma a la meta.**

![Verificación de actividades](manual/img/21_verificacion.jpg)

1. Arriba se ve cuántos registros hay **pendientes**, **aprobados**, **rechazados** y con **solicitud de más antecedentes**.
2. Filtre por estado, funcionario, fechas, código, RUT o nombre del vecino.
3. En cada registro elija una opción:
   - **Aprobar:** el registro suma y ya no se puede modificar.
   - **Pedir antecedentes:** el funcionario debe completar la información.
   - **Rechazar:** **debe escribir una observación** que explique el motivo.

### 5.3 Puntaje del equipo y dashboard

Menú **Gestión SGR → Puntaje del Equipo** y **Actividades → Dashboard de la delegación**.

![Puntaje del equipo](manual/img/22_puntaje_equipo.jpg)

- **Puntaje del equipo:** el puntaje promedio, el objetivo al día de hoy, los ingresos del período y el semáforo de cada funcionario.
- **Dashboard:** gráficos del cumplimiento por funcionario, con una línea punteada que marca el objetivo al día, del estado de verificación de los registros y de las tendencias. Puede filtrar por período, funcionario y fechas.

![Dashboard de la delegación](manual/img/23_dashboard.jpg)

### 5.4 Asignar compromisos (Tubo de Gestión)

Menú **Tubo de Gestión**.

![Tubo de Gestión](manual/img/24_compromisos_coordinador.jpg)

1. Con **+ Nuevo compromiso** se crea la tarea. Nace en **rojo**, con 0 % de cumplimiento.
2. Con **Asignar** se elige el servicio y la persona responsable de su delegación. Si cambia de responsable, el cambio queda en el **Historial**.
3. Los funcionarios registran el avance. Usted ve el cumplimiento y el **semáforo** del compromiso: verde desde 90 %, amarillo de 60 a 89 % y rojo bajo 60 %.

### 5.5 Ausencias

Menú **Matriz SGR → Ausencias → + Registrar ausencia**.

![Ausencias](manual/img/25_ausencias.jpg)

Elija el **funcionario**, el **tipo** (día libre, vacaciones, día administrativo, licencia médica, compensatorio o emergencia) y las fechas **desde** y **hasta**. El sistema cuenta solo los días hábiles, sin fines de semana ni feriados, y **baja la meta** del funcionario en proporción. Una ausencia mal ingresada se puede **Editar** o **Anular**.

### 5.6 Felicitaciones y reclamos

Menú **Matriz SGR → Felicitaciones y reclamos → + Registrar**.

![Felicitaciones y reclamos](manual/img/26_felicitaciones.jpg)

Solo valen si llegaron **por escrito** al delegado o a la delegación: correo, WhatsApp al delegado, libro de observaciones o carta.

1. Elija el **tipo**: felicitación (+10 %) o reclamo (−20 %).
2. Indique el **funcionario**, la **fecha**, el **medio escrito**, **quién** felicita o reclama, su **contacto** y una **descripción**.
3. Adjunte el **respaldo**, que es obligatorio: una captura, el correo, una foto del libro o la carta.

### 5.7 Alertas de registros sospechosos

Menú **Actividades → Alertas de registros sospechosos**.

![Alertas](manual/img/28_alertas.jpg)

El sistema marca registros que parecen hechos solo para sumar puntaje: el mismo contacto repetido, muchos ingresos en pocos minutos, el mismo detalle copiado o el cupo diario siempre al máximo. **Una alerta no cambia el puntaje ni rechaza nada.** Solo indica qué conviene revisar. Use **Ir a la verificación** para revisar esos registros.

### 5.8 Tubo de seguimiento de la delegación

![Tubo de seguimiento](manual/img/27_tubo.jpg)

Muestra las solicitudes de vecinos de toda la delegación: cuántas entraron, cuántas siguen en proceso, cuántas se derivaron y cuántas se solucionaron, con el porcentaje de soluciones frente a la meta del 80 %.

---

## 6. Administrador

### 6.1 Mi panel

![Panel del Administrador](manual/img/30_panel_admin.jpg)

Es el resumen de todo el sistema: usuarios activos, delegaciones, compromisos y metas, usuarios por perfil, estado de los compromisos y accesos rápidos a cada mantenedor.

### 6.2 Usuarios

Menú **Seguridad → Usuarios**, o el acceso rápido **Gestión de usuarios** de su panel.

![Listado de usuarios](manual/img/31_usuarios.jpg)

**Crear un usuario:** presione **+ Nuevo Usuario**.

![Registrar usuario](manual/img/32_usuario_nuevo.jpg)

1. Complete el **RUT**, los **nombres**, los **apellidos** y el **correo**.
2. Elija la **delegación**, obligatoria para Coordinador y Funcionario, y el **cargo**, que define sus metas.
3. Marque el **rol**: Administrador, Coordinador o Funcionario.
4. Escriba una **contraseña temporal** y confírmela. El usuario deberá cambiarla en su primer ingreso.
5. Presione **Guardar Usuario**.

**En cada usuario del listado:**

- **Editar:** cambiar sus datos, delegación, cargo o rol.
- **Contraseña:** restablecer su clave. Queda como temporal.
- **Desactivar:** la persona deja de poder entrar, en la web y en la app. Es lo recomendado cuando alguien deja la delegación, porque conserva su historial.
- **Eliminar:** borra la cuenta. Úselo solo con cuentas creadas por error.

### 6.3 Delegaciones y servicios

Acceso rápido **Delegaciones y servicios** de su panel. La opción **Delegaciones** del menú muestra la vista pública.

![Delegaciones](manual/img/33_delegaciones.jpg)

Con **+ Nueva delegación** se crea una delegación: nombre, dirección, encargado y contacto. Con **Ver** se administran sus **servicios**. **Dar de baja** la deja inactiva sin borrarla, pero no se puede mientras tenga servicios activos.

### 6.4 Catálogo de actividades

Menú **Gestión SGR → Catálogo de Actividades**.

![Catálogo](manual/img/34_catalogo.jpg)

Es la lista de actividades que los funcionarios pueden registrar. Cada actividad tiene un **código** único, un nombre, un área y un **tipo de gestión**: **Ejecución**, que suma puntaje, o **Preparatoria**, que no suma. Una actividad que tiene metas activas no se puede desactivar.

### 6.5 Períodos

Menú **Gestión SGR → Gestión de Períodos**.

![Períodos](manual/img/35_periodos.jpg)

Un período es un **trimestre**, por ejemplo «2026-T4, del 01-10-2026 al 31-12-2026». En el listado se ve si las metas de cada cargo suman 100 %.

> **Cerrar un período** lo deja fijo: ya no se puede editar. Solo se puede cerrar cuando las metas de cada cargo suman exactamente 100 %.

### 6.6 Metas

Menú **Gestión SGR → Gestión de Metas → + Nueva Meta**.

![Metas](manual/img/36_metas.jpg)

1. Indique el **código** y el **nombre** de la meta.
2. Elija el **período**, el **cargo** al que se aplica y la **actividad del catálogo** que cuenta para la meta.
3. Escriba el **valor objetivo**, es decir, cuántas veces se espera hacerla en el trimestre, y la **ponderación**, que es cuánto pesa esa meta.

Las ponderaciones de un mismo cargo en un período **no pueden pasar del 100 %**. El sistema rechaza la meta que lo supere.

### 6.7 Metas por funcionario

Menú **Gestión SGR → Metas por Funcionario → + Asignar meta**.

![Metas por funcionario](manual/img/37_asignaciones.jpg)

Sirve para darle a **una persona** una cantidad o una ponderación distinta de la de su cargo. Si un funcionario no tiene asignación, usa la meta de su cargo.

### 6.8 Configuración de felicitaciones y reclamos

Menú **Matriz SGR → Configuración de porcentajes**.

![Configuración](manual/img/38_configuracion.jpg)

Aquí se define cuánto **descuenta un reclamo**, entre 20 % y 30 %, cuánto **suma una felicitación** (10 % por defecto) y si las felicitaciones pueden pasar o no el tope de 120 %. Solo el Administrador puede cambiarlo, y el cambio se aplica a todos los funcionarios.

---

## 7. Otros módulos

Estos módulos registran el trabajo territorial de las delegaciones. Cada uno tiene su listado, con búsqueda, filtros y un botón para crear. El Coordinador y el Funcionario los ven solo para su delegación.

| Módulo | Menú | Para qué sirve |
|---|---|---|
| Organizaciones comunitarias | Territorio → Organizaciones | Registro de juntas de vecinos y organizaciones funcionales (leyes 19.418 y 20.500) |
| Vecinos, territorios e hitos | Territorio → Vecinos / Territorios / Hitos | Datos de los vecinos atendidos y los sectores de cada delegación |
| Oficina de partes | Territorio → Cartas | Seguimiento de las cartas recibidas: estado, encargado, derivación y atrasos de más de 15 días |
| Atención social | Territorio → Atención social | Informes sociales, subsidios (IPS, PGU, SUF, SAP) y derivaciones |
| Regalos para niños | Regalos → Niños inscritos / Campañas | Inscripción de niños en campañas (Navidad, Día del Niño, aniversario). Cada RUT se inscribe una vez por campaña |
| Emergencias | Emergencias → Zonas de Riesgo / Contactos de Emergencia | Zonas de riesgo y contactos de emergencia de cada sector |
| Reportes ciudadanos | Emergencias → Reportes Ciudadanos | Problemas informados por los vecinos (alumbrado, baches, etc.), su prioridad y su derivación |

![Oficina de partes](manual/img/41_oficina_partes.jpg)

![Atención social](manual/img/42_atencion_social.jpg)

![Regalos para niños](manual/img/43_beneficios.jpg)

![Reportes ciudadanos](manual/img/45_reportes.jpg)

---

## 8. Buscar, filtrar y exportar

- **Buscar:** escriba en el cuadro de búsqueda (nombre, código, RUT, etc.) y presione **Buscar** o **Filtrar**.
- **Filtros:** use las listas desplegables (estado, tipo, delegación, fechas) y vuelva a presionar **Buscar**.
- **Activos e inactivos:** los registros dados de baja no se borran. Para verlos, cambie el filtro **Estado** a «Inactivos» o «Todos», y use **Reactivar** si corresponde.
- **Exportar:** los botones **Exportar a PDF** y **Exportar a Excel** descargan el listado tal como está filtrado.

---

## 9. Problemas comunes

| Lo que pasa | Por qué | Qué hacer |
|---|---|---|
| «Demasiados intentos fallidos» | Se equivocó 5 veces en la clave | Espere 15 minutos o pida al Administrador que le restablezca la clave |
| «No tiene permisos para acceder a esta sección» | Su perfil no tiene esa opción, o el registro es de otra delegación | Vuelva al inicio. Si cree que es un error, avise al Administrador |
| Me lleva siempre a «Cambiar contraseña» | Su clave es temporal | Cámbiela (sección 2.2) |
| Mi actividad no suma puntaje | Falta el nombre o el teléfono del vecino, es preparatoria, es una gestión del delegado o todavía no está aprobada | Revise la columna Verificación en «Mis actividades» y complete los datos |
| No puedo registrar más actividades hoy | Ya hizo 7 ingresos | Registre el resto al día siguiente, con la fecha real de la actividad |
| No puedo editar una actividad | Ya fue aprobada | Si hay un error, pida al coordinador que lo revise |
| No puedo registrar una actividad de hace dos semanas | La semana ya cerró: se puede hasta el lunes siguiente | Avise a su coordinador |
| El avance del compromiso se rechaza | El porcentaje es menor que el anterior, o falta la evidencia | Ingrese un porcentaje igual o mayor y adjunte la evidencia |
| No puedo dar de baja una delegación o una actividad | Tiene servicios o metas activas | Dé de baja primero lo que depende de ella |

---

## 10. Glosario

| Término | Significado |
|---|---|
| **Delegación** | Oficina municipal de un sector de la comuna, por ejemplo Las Compañías o Centro |
| **Período** | Trimestre en que se miden las metas |
| **Meta** | Cantidad de una actividad que se espera en el período, con su ponderación |
| **Ponderación** | Cuánto pesa una meta en el puntaje total. Las de un cargo suman 100 % |
| **Matriz** | Tabla con las metas, avances y puntaje de un funcionario |
| **Objetivo al día** | Lo que se espera llevar a la fecha, según los días hábiles transcurridos |
| **Semáforo** | Color que indica si se va al día (verde), atrasado (naranja o amarillo) o muy atrasado (rojo) |
| **Verificación** | Revisión del coordinador: solo lo aprobado suma |
| **Tubo de seguimiento** | Solicitudes de vecinos que se siguen hasta solucionarse |
| **Tubo de Gestión / compromiso** | Tareas de la delegación con responsable, avance y semáforo |
| **Dar de baja** | Dejar inactivo un registro sin borrarlo. Se puede reactivar |
| **Contraseña temporal** | Clave que da el Administrador y que se debe cambiar en el primer ingreso |
