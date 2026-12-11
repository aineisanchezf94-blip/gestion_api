# API de gestion de tareas

API REST construida con Django REST Framework y MySQL/MariaDB para crear, consultar,
actualizar y eliminar tareas.

## Ejecutar el proyecto

Requiere Python 3.12 o posterior y Docker Desktop.

1. Crea y activa el entorno virtual; instala las dependencias:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

DRF ya está incluido en `requirements.txt` y registrado en `INSTALLED_APPS`.

2. Crea la configuración local de secretos:

```bash
cp .env.example .env
python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'
openssl rand -hex 32
openssl rand -hex 32
```

Reemplaza los valores `replace_with_...` en `.env` con los valores generados.
Usa una contraseña distinta para `DB_PASSWORD` y `DB_ROOT_PASSWORD`. `.env`
está excluido de Git; no compartas ni subas ese archivo.

3. Inicia Docker Desktop y MariaDB/phpMyAdmin:

```bash
docker compose up -d
```

La aplicación se conecta como `gestion_api`, no como `root`. Ese usuario se
limita a la base `gestion_tareas`. MariaDB y phpMyAdmin escuchan solo en
`127.0.0.1:3307` y `127.0.0.1:8081`; phpMyAdmin solicita credenciales al iniciar
sesión. Para una instalación nueva, Docker crea los usuarios a partir de `.env`.

Si ya existía el volumen `gestion_tareas_data`, las variables de inicialización
de Docker no modifican las cuentas existentes. Conserva el volumen y crea el
usuario de aplicación una vez, conectándote como administrador en phpMyAdmin o
con `docker compose exec db mariadb -uroot`. En MariaDB, ejecuta el siguiente
SQL reemplazando el marcador por el valor local de `DB_PASSWORD`:

```sql
CREATE USER IF NOT EXISTS 'gestion_api'@'%' IDENTIFIED BY 'REEMPLAZAR_DB_PASSWORD';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, DROP, REFERENCES
ON gestion_tareas.* TO 'gestion_api'@'%';
```

En un volumen existente, establece también una contraseña para la cuenta `root`
desde la gestión de usuarios de phpMyAdmin. No uses `docker compose down -v`:
el volumen contiene los datos.

4. Aplica migraciones y arranca Django:

```bash
python manage.py migrate
python manage.py runserver
```

Las migraciones crean las tablas en MariaDB. No copian automáticamente los
registros que pudieran existir en `db.sqlite3`. Django usa su backend MySQL,
compatible con MariaDB; PostgreSQL no forma parte de este proyecto ni del
Compose actual.

El servicio MariaDB de Compose exige TLS para toda conexión. Al iniciar,
`tls-init` genera una CA local y un certificado de servidor; el certificado CA
público queda en `certs/mariadb/ca.pem`, excluido de Git. Django verifica el
certificado y el nombre del servidor, y phpMyAdmin también conecta usando TLS y
verifica esa CA. Esta CA autogenerada es solo para desarrollo local; en
producción usa certificados emitidos por una CA administrada y no reutilices
la configuración local. No borres el volumen de la base de datos para
regenerar certificados.

Para una base MariaDB remota, configura `DB_SSL_CA` con la ruta a su CA
confiable y usa un `DB_HOST` que coincida con el certificado. La aplicación
falla al arrancar si falta el certificado CA o el archivo no existe. No
desactives la verificación TLS ni publiques puertos de base de datos en redes
públicas. Limita el acceso de red a los hosts de la aplicación. Usa un usuario
de aplicación sin privilegios administrativos y mantén sus credenciales en
`.env`, nunca en el código.

La portada de gestión de tareas queda disponible en `http://127.0.0.1:8000/`.
El formulario para ingresar y consultar tareas está en
`http://127.0.0.1:8000/tareas/`; en cada tarea del panel están las acciones
GET para ver sus datos, PUT para editar y DELETE para eliminar. El API REST está en
`http://127.0.0.1:8000/api/` y la interfaz
administrativa de Django está en `http://127.0.0.1:8000/admin/`.
El API usa `ModelViewSet` de DRF para las operaciones CRUD y un `DefaultRouter`
genera las rutas de colección y detalle.
La API REST expone únicamente el recurso de tareas. En el navegador se muestra
la interfaz navegable de DRF; los clientes que envíen
`Accept: application/json` reciben JSON.
Para usar la interfaz navegable, inicia sesión con un usuario de Django en
`/api-auth/login/`. Los clientes externos pueden seguir autenticándose con
`Authorization: Token <token>`; las solicitudes de sesión mantienen protección
CSRF. Los endpoints de API requieren token o sesión autenticada y usan límites
de solicitudes; la solicitud de token está limitada a 10 intentos por hora.
El formulario web de tareas requiere iniciar sesión en
`http://127.0.0.1:8000/login/`. Crea el primer usuario administrador con
`python manage.py createsuperuser`. El API requiere un token de autenticación.
Tras crear un usuario, obtiene su token enviando sus credenciales:

```bash
curl -X POST http://127.0.0.1:8000/api/token-auth/ \
  -H "Content-Type: application/json" \
  -d '{"username":"USUARIO","password":"CONTRASENA"}'
```

Incluye el token recibido en las solicitudes al API:

```bash
curl http://127.0.0.1:8000/api/tareas/ \
  -H "Authorization: Token TOKEN_RECIBIDO"
```

Aplica las migraciones para crear la tabla de tokens:

```bash
python manage.py migrate
```

Mantén el token secreto y usa HTTPS fuera del entorno local.

Para crear un usuario desde la terminal, activa primero el entorno virtual y
ejecuta:

```bash
python manage.py createsuperuser
```

Luego inicia sesión con ese usuario en `/login/`. La página `/tareas/` exige
autenticación; el botón **Cerrar sesión** termina la sesión.

## Endpoints

| Metodo | Ruta | Accion |
|---|---|---|
| POST | `/api/token-auth/` | Obtiene un token enviando usuario y contraseña |
| GET | `/api/tareas/` | Lista las tareas |
| POST | `/api/tareas/` | Crea una tarea |
| GET | `/api/tareas/{id}/` | Consulta una tarea |
| PUT | `/api/tareas/{id}/` | Reemplaza una tarea |
| PATCH | `/api/tareas/{id}/` | Actualiza algunos campos |
| DELETE | `/api/tareas/{id}/` | Elimina una tarea |

En `/api/tareas/?format=api`, la interfaz navegable muestra controles **GET**,
**PUT** y **DELETE** para cada tarea. El formulario **POST** de DRF permite
crear una tarea desde esa misma página. Las solicitudes JSON siguen usando las
mismas rutas del API.

Las respuestas siguen los códigos HTTP REST: `200` al consultar o actualizar,
`201` al crear, `204` al eliminar (sin cuerpo, como exige HTTP), `400` ante
datos inválidos y `404` cuando no existe el recurso. Los errores y respuestas
con cuerpo se serializan como JSON cuando el cliente solicita JSON.

## Decisiones de seguridad y diseño

- El serializador valida los campos y estados permitidos de las tareas antes
  de guardarlas.
- Los títulos nuevos se normalizan para ignorar mayúsculas y diferencias de
  espacios; si ya existe uno equivalente, tanto el formulario como la API lo
  rechazan. La base de datos también impone unicidad.
- Las rutas describen el recurso de tareas (`/api/tareas/` y
  `/api/tareas/{id}/`); los verbos HTTP seleccionan la operación.
- No se devuelve un mensaje JSON con `204`: ese estado no permite cuerpo.
  Tampoco se convierte un error de validación o un recurso inexistente en una
  respuesta exitosa.
- Las credenciales y `SECRET_KEY` viven en `.env`, que no se versiona. No
  publiques valores secretos ni los copies al código.
- Django se conecta con un usuario MariaDB distinto de `root`, con privilegios
  limitados a la base del proyecto. Los puertos de MariaDB y phpMyAdmin están
  enlazados a `127.0.0.1`; para conexiones remotas se debe habilitar TLS y
  verificar el certificado CA.
- Los endpoints requieren autenticación, y las solicitudes anónimas y de token
  tienen límites de frecuencia. `createsuperuser` solicita la contraseña de
  forma interactiva; no se guardan credenciales de administrador en el código.

## Publicar el proyecto en GitHub con seguridad

Antes de publicar, sube únicamente el código fuente y la documentación; el
directorio de trabajo también puede contener datos locales o privados:

- `.env` contiene la clave de Django y las contraseñas locales. No lo agregues
  al repositorio ni lo adjuntes a incidencias. `.env.example` sí se puede
  publicar porque solo tiene marcadores de posición.
- `db.sqlite3` y cualquier archivo `*.sqlite3*` pueden contener usuarios,
  sesiones o datos reales. No publiques bases locales ni copias de seguridad.
- `certs/mariadb/` se reserva para certificados locales generados por Docker.
  La CA es pública, pero es específica de tu equipo; nunca guardes aquí ni
  publiques una clave privada.
- Los archivos `*.key`, `*.pem`, `*.p12` y `*.pfx` quedan excluidos como
  protección adicional ante certificados o claves locales. Revisa cualquier
  excepción antes de forzar su inclusión.
- `.venv/`, cachés y `.DS_Store` son archivos locales y quedan excluidos.
- Las credenciales de las pruebas son datos ficticios para pruebas; no las
  reutilices para cuentas reales ni para desplegar la aplicación.

Al preparar el primer commit, revisa el contenido que se va a incluir antes de
subirlo:

```bash
git status --short --ignored
git check-ignore -v .env db.sqlite3 .venv certs/mariadb/ca.pem
git diff --cached --name-only
```

Los primeros dos comandos permiten comprobar que los secretos y archivos
locales están ignorados; el último muestra exactamente los nombres de los
archivos preparados para el commit. Inspecciona el conjunto preparado y busca
credenciales, tokens, claves privadas, datos personales y copias de bases de
datos antes de hacer `git push`. No confíes solo en `.gitignore`: no evita que
se suban archivos añadidos explícitamente ni elimina archivos de commits
anteriores.

Si una clave o contraseña llegó a GitHub, considérala comprometida: revócala o
cámbiala de inmediato, incluso si luego borras el archivo o el commit. Para
este proyecto, rota `DJANGO_SECRET_KEY`, `DB_PASSWORD` y
`DB_ROOT_PASSWORD` si se expusieron; elimina también el secreto del historial
con las herramientas de GitHub/Git y verifica los forks y copias existentes.
Para desplegar desde GitHub Actions, guarda secretos de despliegue en GitHub
Actions Secrets, limita qué ramas y eventos pueden usarlos y no expongas
secretos a ejecuciones de pull requests no confiables.

Para un despliegue público, configura los valores del entorno del servidor
(nunca los del `.env` local): `DJANGO_DEBUG=False`, una lista explícita de
`DJANGO_ALLOWED_HOSTS` y los orígenes HTTPS de `DJANGO_CSRF_TRUSTED_ORIGINS`.
Termina TLS en un proxy confiable o servidor HTTPS y habilita
`DJANGO_SECURE_SSL_REDIRECT=True`. Si el proxy termina TLS, configura la
señalización HTTPS de Django solo para el proxy que controlas; no confíes en
cabeceras que el cliente pueda enviar directamente.

Activa HSTS únicamente después de verificar que todo el sitio funciona por
HTTPS: configura `DJANGO_SECURE_HSTS_SECONDS` con un valor de al menos
`31536000` (un año). Usa `DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS=True` solo si
cada subdominio también soporta HTTPS. Deja `DJANGO_SECURE_HSTS_PRELOAD=False`
a menos que hayas evaluado y solicitado conscientemente el registro preload;
los navegadores pueden mantener esa política durante mucho tiempo. Ejecuta
`python manage.py check --deploy` con la configuración del servidor antes de
publicar el servicio y revisa cada aviso.

En los ajustes del repositorio de GitHub, habilita autenticación de dos
factores para tu cuenta y, si el plan lo permite, secret scanning y alertas de
Dependabot. No subas `.env`, tokens ni certificados de producción como
variables de Actions o archivos de configuración: usa el almacén de secretos
de GitHub o el gestor de secretos del proveedor de despliegue.

Ejemplo de creacion:

```json
{
  "titulo": "Preparar entrega",
  "descripcion": "Terminar el proyecto de API",
  "estado": "pendiente",
  "fecha_vencimiento": "2026-12-01"
}
```

Los estados permitidos son `pendiente`, `en_progreso` y `completada`.
`fecha_vencimiento` puede omitirse o ser `null`.

## Conceptos principales

- **API REST:** interfaz HTTP donde los recursos (aqui, tareas) se identifican
  por URL y se manipulan con metodos como GET, POST, PUT, PATCH y DELETE.
- **Modelo:** define la estructura de una tarea. Django usa el modelo para
  crear y consultar filas en MariaDB. Los modelos están separados en
  `app_api/models/`.
- **MySQL/MariaDB:** base de datos relacional administrada localmente en Docker;
  phpMyAdmin también se ejecuta en Docker.
- **Migracion:** archivo versionado que describe cambios al esquema. `migrate`
  aplica esos cambios y crea las tablas necesarias.
- **Serializador:** convierte objetos Django a JSON y valida el JSON recibido
  antes de guardar tareas; están en `app_api/serializers/`.
- **Vistas:** conectan las operaciones HTTP con los modelos y serializadores.
  Las vistas web y API están separadas en `app_api/views/`.
- **Rutas:** `app_api/urls/` separa las rutas web y API; el router genera las
  rutas para la colección y cada tarea.
- **CRUD:** Create (crear), Read (leer), Update (actualizar) y Delete
  (eliminar); en esta API corresponden a POST, GET, PUT/PATCH y DELETE.
- **Validacion:** los tipos y opciones del modelo/serializador rechazan datos
  invalidos con HTTP 400. Una creacion correcta responde HTTP 201; una
  eliminacion correcta responde HTTP 204.

## Pruebas

```bash
python manage.py test
```
