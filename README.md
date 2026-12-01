# Sistema Web de Gestión de Cursos, Eventos e Inscripciones

Aplicación web desarrollada con **Django** y **Django REST Framework** para administrar cursos y eventos académicos, instructores, alumnos, inscripciones y evidencias de participación. Incluye una interfaz web propia (plantillas HTML con Bootstrap) y una API REST.

> **Proyecto final de la materia de Frameworks.**
> Equipo: `[NOMBRE DEL EQUIPO]` · Integrantes: `[INTEGRANTE 1]`, `[INTEGRANTE 2]`, `[INTEGRANTE 3]`
> Institución: `[INSTITUCIÓN]` · Fecha: `[FECHA DE ENTREGA]`

---

## Contenido

1. [Tecnologías](#tecnologías)
2. [Cómo ejecutar el proyecto](#cómo-ejecutar-el-proyecto)
3. [Cuentas de demostración](#cuentas-de-demostración)
4. [Roles y permisos](#roles-y-permisos)

5. [Validaciones de datos](#validaciones-de-datos)
6. [Rutas de la aplicación web](#rutas-de-la-aplicación-web)
7. [API REST](#api-rest)
8. [Estructura del proyecto](#estructura-del-proyecto)
9. [Decisiones de diseño y limitaciones conocidas](#decisiones-de-diseño-y-limitaciones-conocidas)
10. [Notas para el equipo de pruebas](#notas-para-el-equipo-de-pruebas)

---

## Tecnologías

| Componente | Detalle |
|---|---|
| Lenguaje | Python 3.12 |
| Framework web | Django (versión exacta en `requirements.txt`) |
| API | Django REST Framework |
| Base de datos | SQLite (relacional) |
| Archivos | Pillow, para imágenes de cursos |
| Interfaz | Plantillas HTML de Django con Bootstrap 5 (cargado por CDN) |
| Contenedores | Docker y Docker Compose (opcional) |

> Bootstrap se carga desde un CDN, por lo que la interfaz necesita conexión a internet para verse con estilos.

---

## Cómo ejecutar el proyecto

### Opción A: entorno virtual (local)

Requisitos: **Python 3.12** y **Git**.

```bash
# 1. Clonar el repositorio
git clone [URL-DEL-REPOSITORIO]
cd gestion_cursos

# 2. Crear y activar el entorno virtual
python -m venv venv
venv\Scripts\activate          # Windows (CMD)
# source venv/bin/activate     # Linux / macOS

# 3. Instalar las dependencias
pip install -r requirements.txt

# 4. Crear la base de datos
python manage.py migrate

# 5. (Opcional) Cargar datos de ejemplo
python manage.py seed_demo

# 6. Iniciar el servidor
python manage.py runserver
```

Abre `http://127.0.0.1:8000/`.

Si no cargas los datos de ejemplo, crea un administrador con:

```bash
python manage.py createsuperuser
```

### Opción B: Docker

Requisitos: **Docker Desktop** abierto y funcionando.

```bash
# 1. Construir y arrancar (la primera vez tarda unos minutos)
docker compose up --build

# 2. En otra terminal: cargar los datos de ejemplo
docker compose exec web python manage.py seed_demo
```

Abre `http://localhost:8000/`.

| Comando | Para qué |
|---|---|
| `docker compose up --build` | Construye y arranca |
| `docker compose up` | Arranca sin reconstruir |
| `docker compose exec web python manage.py seed_demo` | Carga los datos de ejemplo |
| `docker compose exec web python manage.py createsuperuser` | Crea otro administrador |
| `docker compose down` | Detiene el contenedor y **conserva** los datos |
| `docker compose down -v` | Detiene y **borra** la base de datos y los archivos subidos |

El contenedor tiene su propia base de datos (en un volumen), independiente de la que se use en modo local.

### Variables de entorno (opcionales)

El proyecto arranca sin configurar nada. Para otros entornos, copia `.env.example` y ajusta los valores:

| Variable | Valor por defecto | Descripción |
|---|---|---|
| `DJANGO_SECRET_KEY` | Clave solo para desarrollo | Clave secreta de Django. **Cambiarla fuera de desarrollo** |
| `DJANGO_DEBUG` | `True` | Modo depuración |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost` | Hosts permitidos, separados por coma |
| `DJANGO_DB_PATH` | `db.sqlite3` | Ruta del archivo de base de datos |

---

## Cuentas de demostración

El comando `python manage.py seed_demo` crea las siguientes cuentas. Puede ejecutarse varias veces sin duplicar datos.

| Rol | Usuario | Contraseña |
|---|---|---|
| Administrador | `admin` | `Admin#2026ok` |
| Instructor | `ivan@correo.com` | `Cursos#2026ok` |
| Instructor | `olga@correo.com` | `Cursos#2026ok` |
| Alumno | `ana@correo.com` | `Cursos#2026ok` |
| Alumno | `beto@correo.com` | `Cursos#2026ok` |
| Alumno | `carla@correo.com` | `Cursos#2026ok` |
| Alumno | `diego@correo.com` | `Cursos#2026ok` |

> Estas contraseñas son **solo de demostración**. No usarlas en un entorno real.

Datos que carga el comando:

| Curso | Instructor | Estado | Cupo | Situación |
|---|---|---|---|---|
| Python Básico | Iván | Activo | 5 | Con lugares libres |
| Python Avanzado | Olga | Activo | 1 | **Lleno** |
| Diseño Web | Iván | Cerrado | 10 | No acepta inscripciones |
| Bases de Datos | Olga | Cancelado | 10 | No acepta inscripciones |

Incluye 5 inscripciones de ejemplo, una de ellas cancelada.

---

## Roles y permisos

Un **administrador** es cualquier usuario con `is_staff` o `is_superuser`. Un **alumno** o **instructor** es quien tiene el perfil correspondiente, que se crea al registrarse o cuando lo da de alta un administrador. El correo electrónico es el nombre de usuario.

| Acción | Visitante | Alumno | Instructor | Administrador |
|---|---|---|---|---|
| Ver el catálogo y el detalle de cursos | ✅ | ✅ | ✅ | ✅ |
| Registrarse e iniciar sesión | ✅ | | | |
| Inscribirse y cancelar su inscripción | | ✅ | | |
| Subir, reemplazar y eliminar su evidencia | | ✅ | | |
| Ver sus inscripciones (**Mis cursos**) | | ✅ | | |
| Ver los cursos que imparte (**Mis cursos**) | | | ✅ | |
| Ver los inscritos de un curso | | | Solo **sus** cursos | ✅ Todos |
| Ver una evidencia | | Solo la suya | De **sus** cursos | ✅ Todas |
| Editar su perfil (nombre y teléfono) y cambiar su contraseña | | ✅ | ✅ | Solo la contraseña |
| Crear, editar y eliminar cursos | | | | ✅ |
| Gestionar instructores y alumnos | | | | ✅ |
| Crear, cancelar, reactivar y eliminar inscripciones de cualquier alumno | | | | ✅ |

**Notas:**
- El **correo** y la **matrícula** solo los modifica un administrador.
- Al registrarse, una persona puede elegir **Alumno** o **Instructor**. Un instructor recién registrado no ve ningún inscrito hasta que un administrador le asigne cursos.
- Un administrador **no puede inscribirse** a un curso por sí mismo (no es alumno), pero sí puede inscribir a cualquier alumno desde **Inscripciones**.
- Las cuentas creadas por un administrador reciben una contraseña inicial (la **matrícula** en el caso de alumnos, o una **contraseña temporal** en el caso de instructores) y se **obliga a cambiarla** en el primer inicio de sesión.

---

## Reglas de negocio

| # | Regla | Dónde se aplica |
|---|---|---|
| 1 | Un alumno no puede inscribirse dos veces al mismo curso | Servicio de inscripciones y restricción única en la base de datos |
| 2 | Un curso no acepta más alumnos que su cupo máximo (solo cuentan las inscripciones **activas**) | Servicio de inscripciones |
| 3 | Un curso **cancelado** no acepta nuevas inscripciones (tampoco uno **cerrado**) | Servicio de inscripciones |
| 4 | La fecha de término no puede ser anterior a la de inicio | Modelo `Curso` |
| 5 | Solo los usuarios autenticados pueden inscribirse | Vistas y API |
| 6 | Solo administradores o el instructor del curso consultan la lista de inscritos | Vistas y API |
| 7 | Solo los administradores pueden eliminar cursos | Vistas y API |

Reglas adicionales:
- El cupo de un curso no puede reducirse por debajo de los alumnos ya inscritos.
- Una inscripción cancelada libera su lugar. Si el alumno vuelve a inscribirse, se **reactiva** la inscripción anterior (no se crea otra).
- Todas las reglas de inscripción viven en un solo lugar (`core/services.py`), por lo que **la web, la API y los administradores** las respetan por igual.

---

## Validaciones de datos

| Campo | Regla |
|---|---|
| Nombre (curso, alumno, instructor) | Mínimo 3 caracteres |
| Correo electrónico | Formato `nombre@dominio.ext`, con extensión de 2 o más letras; sin puntos consecutivos. Debe ser único |
| Teléfono | Exactamente **10 dígitos numéricos**. Es opcional |
| Matrícula (alumnos) | Exactamente **8 dígitos numéricos**. Debe ser única |
| Cupo máximo | Mayor que cero |
| Fechas del curso | Término posterior o igual al inicio |
| Imagen del curso | Máximo 2 MB |
| Evidencia de inscripción | Formato **PDF, JPG o PNG**, máximo 3 MB |
| Contraseña | Validadores estándar de Django (longitud mínima, no ser demasiado común, no ser solo numérica) |

Las validaciones de correo, teléfono y matrícula están en el modelo, así que se aplican en el registro, en los formularios de administración, en el panel `/admin/` y en la API.

Los formularios muestran mensajes de **éxito**, **error** y **advertencia** al crear, editar, eliminar o inscribirse.

---

## Rutas de la aplicación web

### Públicas

| Ruta | Descripción |
|---|---|
| `/` | Página de inicio |
| `/registro/` | Registro de usuarios (alumno o instructor) |
| `/login/` | Inicio de sesión |
| `/cursos/` | Catálogo de cursos, con búsqueda y filtros |
| `/cursos/<id>/` | Detalle de un curso |

El catálogo acepta los parámetros `q` (texto en el nombre del curso o del instructor), `estado` (`activo`, `cerrado` o `cancelado`) y `disponibles=1` (solo cursos activos con cupo libre). Ejemplo: `/cursos/?q=python&estado=activo`.

### Con sesión iniciada

| Ruta | Descripción |
|---|---|
| `/perfil/` | Perfil del usuario |
| `/cambiar-password/` | Cambio de contraseña |
| `/logout/` | Cierre de sesión (**solo POST**) |
| `/mis-inscripciones/` | Inscripciones del alumno |
| `/mis-cursos/` | Cursos que imparte el instructor |
| `/cursos/<id>/inscribirse/` | Inscribirse (**solo POST**) |
| `/inscripciones/<id>/cancelar/` | Cancelar la propia inscripción (**solo POST**) |
| `/inscripciones/<id>/evidencia/` | Subir o reemplazar evidencia |
| `/inscripciones/<id>/evidencia/eliminar/` | Eliminar evidencia (**solo POST**) |
| `/inscripciones/<id>/evidencia/ver/` | Ver una evidencia (con control de permisos) |
| `/cursos/<id>/inscritos/` | Inscritos de un curso (administrador o instructor del curso) |

### Solo administradores

| Ruta | Descripción |
|---|---|
| `/cursos/nuevo/`, `/cursos/<id>/editar/`, `/cursos/<id>/eliminar/` | CRUD de cursos |
| `/instructores/`, `/instructores/nuevo/`, `/instructores/<id>/editar/`, `/instructores/<id>/eliminar/` | CRUD de instructores |
| `/alumnos/`, `/alumnos/nuevo/`, `/alumnos/<id>/editar/`, `/alumnos/<id>/eliminar/` | CRUD de alumnos |
| `/inscripciones/` | Lista de todas las inscripciones, con filtros |
| `/inscripciones/nueva/` | Inscribir a un alumno |
| `/inscripciones/<id>/cancelar-admin/`, `/inscripciones/<id>/reactivar/` | Cancelar o reactivar (**solo POST**) |
| `/inscripciones/<id>/eliminar/` | Eliminar una inscripción |
| `/admin/` | Panel de administración de Django |

---

## API REST

Base: `/api/`. El índice navegable (Browsable API) está en `/api/`.

### Autenticación

| Método | Uso |
|---|---|
| **Sesión** | Al navegar la API desde el navegador con la sesión iniciada en la web |
| **Basic Auth** | Para Postman, Thunder Client o `curl`. Usuario: el **correo** (o `admin`); contraseña: la de la cuenta |

Quien aún no haya cambiado su contraseña inicial recibe `403` hasta hacerlo desde la aplicación web.

### Endpoints

| Endpoint | Métodos | Quién |
|---|---|---|
| `/api/cursos/` | `GET`, `POST` | Lectura: **público**. Escritura: administradores |
| `/api/cursos/<id>/` | `GET`, `PUT`, `PATCH`, `DELETE` | Lectura: **público**. Escritura: administradores |
| `/api/alumnos/` y `/api/alumnos/<id>/` | `GET` | Administradores |
| `/api/inscripciones/` | `GET`, `POST` | Usuarios con sesión |
| `/api/inscripciones/<id>/` | `GET`, `PATCH`, `DELETE` | `GET`: según el rol. `PATCH` y `DELETE`: administradores |
| `/api/inscripciones/<id>/cancelar/` | `POST` | El alumno dueño de la inscripción |

Parámetros de consulta: `/api/cursos/?search=python`, `/api/cursos/?estado=activo` y `/api/alumnos/?search=ana`.

### Qué ve cada rol en `/api/inscripciones/`

| Rol | Ve |
|---|---|
| Alumno | Solo sus inscripciones |
| Instructor | Las inscripciones de **sus** cursos |
| Administrador | Todas |

### Ejemplos

Crear un curso (administrador):

```bash
curl -u admin:Admin#2026ok -X POST http://localhost:8000/api/cursos/ \
  -H "Content-Type: application/json" \
  -d '{
        "nombre": "Curso API",
        "descripcion": "Creado desde la API",
        "fecha_inicio": "2027-01-10",
        "fecha_termino": "2027-02-10",
        "cupo_maximo": 5,
        "estado": "activo",
        "instructor": 1
      }'
```

Inscribirse (alumno; el alumno se toma de la sesión, no del cuerpo):

```bash
curl -u ana@correo.com:Cursos#2026ok -X POST http://localhost:8000/api/inscripciones/ \
  -H "Content-Type: application/json" \
  -d '{"curso": 1}'
```

Inscribir a otro alumno (administrador; debe enviar `alumno`):

```bash
curl -u admin:Admin#2026ok -X POST http://localhost:8000/api/inscripciones/ \
  -H "Content-Type: application/json" \
  -d '{"curso": 1, "alumno": 3}'
```

Cambiar el estado de una inscripción (administrador):

```bash
curl -u admin:Admin#2026ok -X PATCH http://localhost:8000/api/inscripciones/1/ \
  -H "Content-Type: application/json" \
  -d '{"estado": "cancelada"}'
```

> En Windows CMD las comillas simples de `curl` no funcionan igual. Para probar la API se recomienda **Thunder Client** (extensión de VS Code) o **Postman**.

### Códigos de respuesta habituales

| Código | Significado |
|---|---|
| `200` / `201` / `204` | Operación correcta / recurso creado / eliminado |
| `400` | Datos inválidos o regla de negocio incumplida (el cuerpo explica el motivo) |
| `403` | Sin autenticar o sin permiso |
| `404` | El recurso no existe o no es visible para ese usuario |
| `405` | Método no permitido (por ejemplo, `PUT` en inscripciones) |

---

## Estructura del proyecto

```
gestion_cursos/
├── config/                  # Configuración del proyecto
│   ├── settings.py
│   └── urls.py
├── core/                    # Aplicación principal
│   ├── management/commands/
│   │   └── seed_demo.py     # Datos de ejemplo
│   ├── migrations/
│   ├── templates/core/      # Plantillas HTML
│   ├── models.py            # Instructor, Alumno, Curso, Inscripción
│   ├── forms.py             # Formularios y validaciones
│   ├── validators.py        # Validadores de teléfono, correo y matrícula
│   ├── views.py             # Vistas basadas en clases
│   ├── mixins.py            # Permisos y utilidades de vistas
│   ├── middleware.py        # Cambio obligatorio de contraseña inicial
│   ├── services.py          # Reglas de negocio de las inscripciones
│   ├── permissions.py       # Permisos de la API
│   ├── serializers.py       # Serializers de la API
│   ├── api_views.py         # ViewSets de la API
│   ├── api_urls.py          # Rutas de la API
│   ├── urls.py              # Rutas de la web
│   └── admin.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── manage.py
```

### Modelo de datos


| Entidad | Campos principales |
|---|---|
| **Instructor** |  nombre, correo, especialidad, teléfono |
| **Alumno** | nombre, correo, matrícula, teléfono, fecha de registro |
| **Curso** | nombre, descripción, fecha de inicio, fecha de término, cupo máximo, estado, instructor, imagen |
| **Inscripción** | alumno, curso, fecha, estado (`activa` o `cancelada`), evidencia. Única por (alumno, curso) |

---

## Decisiones de diseño y limitaciones conocidas

### Decisiones de diseño

| Decisión | Motivo |
|---|---|
| Las reglas de inscripción están en `core/services.py` | La web, la API y los administradores usan la misma lógica, y ninguna puede saltarse una regla |
| El rol se deduce del perfil, no de un campo | Evita datos contradictorios (un usuario con dos roles o ninguno) |
| `/api/alumnos/` es de solo lectura y no existe `/api/instructores/` | Crear un alumno implica crear su cuenta y su contraseña inicial. El requisito pide CRUD completo en al menos una entidad, y `/api/cursos/` lo cumple |
| La evidencia no se sube ni se consulta por la API | Su URL directa saltaría los permisos de la vista web. Solo se expone `tiene_evidencia` |
| Se edita una inscripción cambiando su **estado**, no su alumno o curso | Mover una inscripción de curso equivale a cancelar y crear otra, y evita casos extraños con el cupo y las evidencias |
| El correo y la matrícula no los edita el propio usuario | El correo es el nombre de usuario, y cambiarlo sin verificar permitiría confusión de identidades |
| Docker usa el servidor de desarrollo de Django | Es adecuado para demostrar y probar el proyecto; no para un despliegue real |

### Limitaciones conocidas

| Limitación | Detalle |
|---|---|
| Archivos de `/media/` | En modo desarrollo, Django sirve toda la carpeta `media/`. Quien conozca la ruta exacta de un archivo puede abrirlo sin pasar por los permisos de la vista |
| Correo | Se valida el **formato**, no que el correo exista. Una extensión válida pero equivocada (`.co` en lugar de `.com`) se acepta |
| Búsqueda | Ignora mayúsculas, pero **no las tildes**: `diseno` no encuentra "Diseño" |
| Basic Auth | Envía las credenciales sin cifrar. Aceptable en local; en producción se usarían tokens y HTTPS |
| API | Sin paginación |
| Contraseña inicial | Hasta el primer inicio de sesión, la contraseña inicial de un alumno es su matrícula, que puede ser conocida |
| Teléfono | Solo se valida que sean 10 dígitos, sin distinguir lada ni formato |
| Instructores | Cualquier persona puede registrarse como instructor, aunque no ve ningún inscrito hasta que un administrador le asigne cursos |

---

