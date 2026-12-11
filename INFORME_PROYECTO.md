# Informe del proyecto: Gestión de tareas

**Fecha:** 3 de diciembre de 2026  
**Proyecto:** `gestion_api`  
**Tecnologías verificadas:** Python 3.12.3, Django 6.1.3, Django REST Framework 3.18.3, MariaDB 10.11 en Docker.

## 1. Resumen

Se construyó una aplicación Django para administrar tareas mediante una API
REST y páginas web. La API ofrece operaciones CRUD, serialización y validación
JSON, autenticación por token o sesión, y una interfaz navegable de DRF.
MariaDB funciona en Docker y phpMyAdmin permite consultar la base local.

La aplicación tiene además una portada, inicio de sesión, formulario web de
tareas y panel de administración de Django. Las páginas HTML y la API usan los
mismos registros de tareas. El modelo y los registros existentes de Producto se
conservan en la base de datos, pero ya no están expuestos por la API REST.

### Cumplimiento de los requisitos

| Requisito | Estado y evidencia |
|---|---|
| Instalar y registrar Django REST Framework | Cumple: `djangorestframework` está en `requirements.txt`; `rest_framework` y `rest_framework.authtoken` están en `INSTALLED_APPS`. |
| Configurar `REST_FRAMEWORK` | Cumple: `settings.py` usa renderizadores y parsers oficiales, autenticación por token/sesión, permisos autenticados y límites de solicitudes. |
| Separar modelos, serializadores, vistas y rutas | Cumple: son paquetes separados en `app_api/models/`, `app_api/serializers/`, `app_api/views/` y `app_api/urls/`. |
| Autenticación, superusuario y administración | Cumple: se admiten sesiones y tokens; `createsuperuser` crea el administrador y los modelos están registrados en Django Admin. |
| Proteger la conexión a la base de datos | Cumple para MariaDB: el servidor exige TLS, Django verifica la CA y el nombre del servidor, las claves privadas no se guardan en el código y los puertos se enlazan a loopback. |
| Revisar sugerencias generadas por IA | Cumple: se contrastaron con el stack real, documentación oficial y ejecución. Se documentan las aceptadas, corregidas y descartadas en “Revisión crítica de sugerencias de IA”. |
| Serializar modelos y validar entradas | Cumple: `TareaSerializer` expone el modelo como JSON y valida títulos duplicados, estado y campos permitidos. |
| Responder JSON y usar códigos HTTP coherentes | Cumple: la API entrega JSON a clientes que lo solicitan; DRF maneja `200`, `201`, `204`, `400` y `404`. `204` no lleva cuerpo. |
| Rutas limpias orientadas a recursos | Cumple: CRUD en `/api/tareas/` y `/api/tareas/{id}/`; no se usan verbos en las rutas CRUD. |
| Implementar CRUD con métodos HTTP | Cumple: `GET`, `POST`, `PUT`, `PATCH` y `DELETE` son provistos por `ModelViewSet` y el router de DRF. |
| Integrar mejoras y comprobar endpoints | Cumple: la interfaz incluye acciones por tarea; las pruebas cubren creación, lectura, actualización, borrado, errores y prevención de duplicados. |

### Revisión crítica de sugerencias de IA

- **Se descartó migrar a PostgreSQL.** El proyecto ya usa MariaDB en Docker, que
  Django consume mediante su backend MySQL y cumple la alternativa MySQL del
  requisito. Añadir otro backend, dependencia y configuración no aportaba al
  objetivo; se retiró `psycopg` y la selección de motor no usado.
- **Se corrigió dejar TLS como opcional para desarrollo local.** En vez de
  considerar loopback una razón para omitir cifrado, MariaDB ahora exige
  transporte seguro y Django comprueba la CA y el hostname. phpMyAdmin también
  usa TLS. La conexión activa se verificó con `TLS_AES_256_GCM_SHA384`.
- **Se rechazó desactivar la verificación del certificado.** Cifrar sin validar
  la identidad del servidor no evita suplantación; la configuración falla si
  falta la CA o no existe el archivo.
- **Se limitó el alcance de los certificados autogenerados.** La CA creada por
  Compose sirve solo para desarrollo local. No se debe reutilizar en producción;
  allí se debe configurar una CA administrada. La clave privada del servidor
  permanece en un volumen Docker, y la CA privada temporal no se persiste.
- **Se conservaron los límites locales y los datos.** Los puertos se enlazan a
  `127.0.0.1`; no se publica la base en interfaces externas. No se recomienda
  `docker compose down -v` para regenerar certificados porque también borraría
  el volumen persistente con los datos.
- **Se conservó una cuenta de aplicación, no `root`.** Django rechaza el
  usuario `root`. La cuenta `gestion_api` tiene permisos sobre la base del
  proyecto, no privilegios administrativos globales; en un despliegue
  productivo conviene separar las credenciales de migración de las de ejecución.

## 2. Entorno y base de datos

- Se creó el entorno virtual `.venv` y se instalaron Django, Django REST
  Framework, PyMySQL y `python-dotenv`.
- La MariaDB 10.4 incluida con XAMPP no era compatible con la versión de Django
  seleccionada. Se mantuvo XAMPP sin modificar y se configuró MariaDB 10.11 en
  Docker.
- La base del proyecto es `gestion_tareas`. El contenedor publica MariaDB en
  `127.0.0.1:3307` y phpMyAdmin en `127.0.0.1:8081`; ambos puertos quedan
  limitados al equipo local.
- Docker conserva los datos en un volumen persistente. No se debe ejecutar
  `docker compose down -v` si se quiere conservarlos.
- Django se conecta mediante el usuario de aplicación `gestion_api`, no como
  `root`. Sus credenciales se guardan en `.env`; el archivo está excluido de Git
  y no se copian secretos en este informe.
- Se configuró PyMySQL como controlador compatible con Django. MariaDB exige
  TLS para todas las conexiones y Django verifica el certificado y el hostname.
- El servicio `tls-init` genera certificados de desarrollo antes de iniciar la
  base. La CA pública se guarda en `certs/mariadb/ca.pem` (ignorada por Git);
  la clave privada del servidor permanece en el volumen Docker `mariadb_tls`.
- Para producción se requiere una CA administrada; la CA autogenerada local no
  es una credencial de producción.

Archivos de configuración principales: [compose.yaml](./compose.yaml),
[settings.py](./gestion_api/settings.py), [.env.example](./.env.example) y
[.gitignore](./.gitignore).

## 3. Modelos y datos

### Tarea

El modelo `Tarea` contiene:

- `titulo` (máximo 150 caracteres)
- `descripcion` (opcional)
- `estado`: `pendiente`, `en_progreso` o `completada`
- `fecha_vencimiento` (opcional)
- `creado_en` y `actualizado_en` (marcas de tiempo)

Los títulos se normalizan ignorando mayúsculas y diferencias de espacios. El
formulario y la API rechazan títulos equivalentes, y una restricción única en
la base protege también contra inserciones concurrentes. Las tareas se ordenan
desde la más reciente. El formulario web muestra un resumen y las cinco tareas
más recientes; la API lista la colección completa.

El modelo `Producto` y sus registros existentes se conservan para evitar
eliminar datos; Producto continúa registrado en el panel de administración,
pero ya no tiene serializador, ViewSet ni endpoints REST.

Los modelos están separados en [app_api/models/](./app_api/models/); el
serializador está en [app_api/serializers/](./app_api/serializers/).

## 4. API y rutas

Los endpoints CRUD están protegidos: se requiere una sesión autenticada o un
token. Las respuestas JSON siguen los códigos HTTP apropiados.

| Recurso | Método | Ruta | Resultado |
|---|---|---|---|
| Tareas | GET | `/api/tareas/` | Lista las tareas |
| Tareas | POST | `/api/tareas/` | Valida y crea una tarea |
| Tarea | GET | `/api/tareas/{id}/` | Consulta una tarea |
| Tarea | PUT | `/api/tareas/{id}/` | Reemplaza una tarea |
| Tarea | PATCH | `/api/tareas/{id}/` | Actualiza campos parciales |
| Tarea | DELETE | `/api/tareas/{id}/` | Elimina una tarea |
| Token | POST | `/api/token-auth/` | Obtiene un token con usuario y contraseña |

Estados usados: `200` al consultar o actualizar, `201` al crear, `204` al
eliminar, `400` ante datos inválidos y `404` ante un recurso inexistente. Una
respuesta `204 No Content` no lleva cuerpo.

Las rutas web y API se separan en [app_api/urls/](./app_api/urls/); los
ViewSets y las vistas web están en [app_api/views/](./app_api/views/).

## 5. Páginas e interfaz

- `/`: portada con resumen de tareas y accesos.
- `/login/`: inicio de sesión para la aplicación web.
- `/tareas/`: formulario web protegido por sesión, resumen y acciones GET, PUT
  y DELETE por tarea.
- `/api/tareas/?format=api`: interfaz navegable de DRF con tareas en tarjetas,
  acciones por tarea y el formulario POST de DRF. El botón POST lleva al
  formulario de creación.
- `/api-auth/login/`: inicio de sesión de DRF para usar la interfaz navegable.
- `/admin/`: administración de Django; Tarea y Producto están registrados.
- `http://127.0.0.1:8081/`: phpMyAdmin, conectado al servicio MariaDB de Docker.

Las acciones de GET, PUT y DELETE de las páginas web llaman a la API mediante
JavaScript y usan la sesión y el token CSRF. El mismo archivo JavaScript se
comparte entre las dos interfaces. La personalización de la API navegable para
tareas está en [renderers.py](./app_api/renderers.py) y
[tareas_api.html](./app_api/templates/app_api/tareas_api.html).

## 6. Autenticación y medidas de seguridad

- DRF usa `TokenAuthentication` y `SessionAuthentication`; las vistas CRUD
  requieren un usuario autenticado.
- Las solicitudes de sesión que modifican datos están protegidas con CSRF.
- El cierre de sesión es solo por POST.
- El endpoint de tokens tiene un límite de 10 intentos por hora. También hay
  límites generales para solicitudes anónimas y autenticadas.
- La aplicación valida que se configure `DJANGO_SECRET_KEY` y una contraseña
  de base de datos; rechaza que Django se conecte como `root`.
- MariaDB exige TLS con `require_secure_transport=ON`; Django y phpMyAdmin
  verifican la CA. Los puertos de la base y phpMyAdmin quedan ligados a
  `127.0.0.1`.
- `.env` almacena secretos localmente. `.env.example` contiene solo valores de
  ejemplo.
- Las cookies seguras se activan al deshabilitar `DEBUG`. El modo de desarrollo
  local no equivale a una configuración de producción.
- Para un despliegue remoto se debe configurar HTTPS, hosts permitidos y una CA
  administrada para TLS de base de datos; la CA local autogenerada es solo para
  desarrollo.
- `createsuperuser` crea el administrador de forma interactiva; no hay
  credenciales de administrador guardadas en el código.

## 7. Migraciones y compatibilidad

- Las migraciones crean las tablas de tareas, productos y autenticación en
  MariaDB. La tabla de productos se conserva, aunque no hay endpoints REST para
  ese modelo.
- La migración `0003_producto_fecha` añadió la fecha obligatoria de producto y
  completó los registros existentes a partir de `creado_en` antes de imponer
  la restricción de campo requerido.
- La migración usa la conexión configurada por Django y no copia registros de
  una base SQLite antigua a MariaDB.

## 8. Errores y problemas corregidos en el proyecto

1. **Versión de MariaDB de XAMPP:** era demasiado antigua para la versión de
   Django elegida. Se dejó XAMPP intacto y se usó MariaDB 10.11 en Docker.
2. **Controlador MySQL:** `mysqlclient` no funcionó con el plugin de
   autenticación del entorno XAMPP. Se configuró PyMySQL para la conexión con
   Django.
3. **Servidor web detenido:** cuando `/api/tareas/` o `/admin/` no abrían, se
   comprobó que Django no estaba ejecutándose. Al iniciar `runserver`, las
   páginas respondieron. Una respuesta `401` sin autenticar era el control de
   acceso esperado, no un fallo de ruta.
4. **Interfaz CRUD incompleta:** la colección navegable de DRF muestra GET y
   POST, mientras que PUT y DELETE corresponden a una tarea individual. Se
   añadieron controles por tarea en `/tareas/` y luego en la misma página
   `/api/tareas/`, sin cambiar las rutas ni las respuestas JSON.
5. **Diseño confuso/estrecho de la interfaz navegable:** la primera versión
   del panel se veía angosta y mezclaba sus controles con los de DRF. Se amplió
   a todo el ancho, se ordenaron las acciones y se rotularon en español.
6. **Borrado HTTP:** se ajustó el borrado correcto a `204 No Content` sin
   cuerpo, según HTTP. Los errores que sí llevan contenido conservan su JSON.
7. **Fecha obligatoria del modelo histórico Producto:** los registros
   anteriores podían no tener fecha. La migración de datos los completa antes
   de exigir ese campo; el modelo y los datos se conservan, pero la API de
   productos se retiró.
8. **Credenciales de base de datos:** se dejó de usar `root` desde Django y se
   restringió el usuario de aplicación a la base del proyecto. Las
   contraseñas no se deben compartir por chat.
9. **XAMPP phpMyAdmin:** no se pudo editar su configuración por permisos. Se
   puso un phpMyAdmin separado en Docker, conectado directamente al contenedor
   MariaDB.
10. **Migraciones ya aplicadas:** el mensaje “No migrations to apply” solo
    indicaba que no había migraciones pendientes en esa base; no era un error.

## 9. Tropiezos míos durante la implementación

Estos fueron errores de ejecución o presentación, no defectos persistentes de
la aplicación:

- En un primer intento de ejecutar la suite con SQLite pasé el módulo
  `gestion_api.settings` al selector de test runner. Produjo
  `AttributeError: module 'gestion_api.settings' has no attribute
  'TEST_RUNNER'`. Corregí el comando para pasar el objeto de
  `django.conf.settings`.
- El comprobador de sintaxis de Pylance no encontró el archivo recién creado
  `renderers.py`. No se cambió código por ese resultado; Django importó el
  renderer y las pruebas de renderizado pasaron.
- Al abrir la URL de la API en el navegador integrado, inicialmente se reutilizó
  la pestaña de `/tareas/`. Navegué explícitamente a `/api/tareas/` y confirmé
  la interfaz correcta.
- La primera composición visual de los controles del API quedó angosta y poco
  clara. Se corrigió después de la observación del usuario, y se verificó de
  nuevo en el navegador.
- Intentar ejecutar pruebas usando la cuenta MariaDB limitada no permite crear
  la base de datos de pruebas. Para validar sin ampliar privilegios se usó
  SQLite en memoria, sustituyendo la configuración antes de inicializar Django.

## 10. Verificación realizada

- Tras retirar los endpoints REST de productos y añadir la prevención de
  títulos duplicados, se ejecutaron las pruebas del proyecto con SQLite en
  memoria: **26 pruebas aprobadas**.
- Las pruebas verifican CRUD de tareas, autenticación, errores de validación,
  rechazo de duplicados en API y formulario, y que las rutas antiguas de
  productos respondan `404`.
- Se comprobó también que la restricción única rechaza títulos equivalentes
  directamente en MariaDB, dentro de una transacción de prueba revertida.
- `python manage.py check`: sin problemas identificados.
- `python manage.py makemigrations --check --dry-run`: sin cambios de
  migración pendientes.
- La migración `0004_tarea_unique_titulo` se aplicó correctamente en MariaDB.
- `node --check app_api/static/app_api/task_actions.js`: sin errores de
  sintaxis.
- Se inició el servidor y se confirmó que la portada responde HTTP `200`.
- Se comprobó que MariaDB está saludable, que exige TLS y que la sesión de
  Django negocia `TLS_AES_256_GCM_SHA384`; OpenSSL verificó la cadena y el SAN
  del certificado para `127.0.0.1`.
- phpMyAdmin respondió HTTP `200`; su configuración PHP TLS pasó la validación
  de sintaxis y el contenedor ve la CA.
- Una verificación de endpoints contra MariaDB confirmó GET de colección y
  detalle `200`, POST `201`, PUT `200`, DELETE `204` sin cuerpo, datos inválidos
  o título faltante `400`, recurso inexistente `404` y acceso anónimo `401`.
  Las escrituras de esa comprobación se revirtieron en una transacción.

Para repetir la suite en este entorno, se usó una base SQLite temporal en
memoria, porque el usuario limitado de MariaDB no debe recibir privilegios para
crear bases de pruebas. La configuración de producción/desarrollo normal sigue
siendo MariaDB.

## 11. Estado actual y alcance pendiente

- La API está implementada con `ModelViewSet` y `DefaultRouter`, que generan
  las acciones CRUD y las rutas de colección/detalle.
- Se conversó sobre vistas genéricas (`ListCreateAPIView` y
  `RetrieveUpdateDestroyAPIView`), pero **no se realizó esa conversión**. El
  código actual continúa usando ViewSets.
- La base configurada y soportada por este Compose es MariaDB usando el backend
  MySQL de Django. PostgreSQL se descartó por no ser necesario para el requisito.
- Los endpoints CRUD requieren autenticación; para usar la interfaz del
  navegador se necesita una sesión iniciada.

## 12. Inicio rápido

Desde la raíz del proyecto:

```bash
docker compose up -d
source .venv/bin/activate
python manage.py migrate
python manage.py runserver
```

La primera vez, crea un usuario administrador con `python manage.py
createsuperuser`. Las credenciales de phpMyAdmin son las configuradas en `.env`:
usuario `gestion_api` y contraseña `DB_PASSWORD`; no se incluyen los valores
secretos en este informe.
