from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from app_api.models import Tarea


class TareaAPITests(APITestCase):
    username = "tarea_user"
    password = "ClaveSegura123!"

    def setUp(self):
        self.payload = {
            "titulo": "Preparar entrega",
            "descripcion": "Terminar el proyecto de API",
            "estado": "pendiente",
            "fecha_vencimiento": "2026-12-01",
        }

    def authenticate(self):
        user = get_user_model().objects.create_user(
            username=self.username,
            password=self.password,
        )
        self.client.force_login(user)

    def authenticate_api(self):
        user = get_user_model().objects.create_user(
            username=self.username,
            password=self.password,
        )
        token = Token.objects.create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def test_superuser_can_open_django_admin(self):
        get_user_model().objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password=self.password,
        )
        self.client.login(username="admin", password=self.password)

        response = self.client.get("/admin/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, "Administración de Gestión de tareas")

    def test_list_tareas(self):
        self.authenticate_api()
        Tarea.objects.create(**self.payload)

        response = self.client.get("/api/tareas/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["titulo"], self.payload["titulo"])

    def test_tarea_browsable_api_shows_create_form_to_authenticated_user(self):
        self.authenticate()

        response = self.client.get(
            "/api/tareas/?format=api",
            HTTP_ACCEPT="text/html",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, 'name="titulo"')
        self.assertContains(response, 'name="descripcion"')
        self.assertContains(response, 'name="estado"')
        self.assertContains(response, 'name="fecha_vencimiento"')

    def test_tarea_browsable_api_offers_get_put_and_delete_for_each_task(self):
        self.authenticate()
        tarea = Tarea.objects.create(**self.payload)

        response = self.client.get(
            "/api/tareas/?format=api",
            HTTP_ACCEPT="text/html",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, "En esta página")
        self.assertContains(response, "Operaciones por tarea")
        self.assertContains(response, 'href="#post-object-form"')
        self.assertContains(response, "GET Ver")
        self.assertContains(response, "PUT Editar")
        self.assertContains(response, "DELETE Eliminar")
        self.assertContains(
            response,
            f'data-api-url="/api/tareas/{tarea.id}/"',
        )

    def test_create_tarea(self):
        self.authenticate_api()
        response = self.client.post("/api/tareas/", self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(Tarea.objects.count(), 1)
        self.assertEqual(response.data["titulo"], self.payload["titulo"])

    def test_create_tarea_rejects_duplicate_title_ignoring_case_and_spaces(self):
        self.authenticate_api()
        Tarea.objects.create(**self.payload)
        payload = {**self.payload, "titulo": "  preparar   ENTREGA "}

        response = self.client.post("/api/tareas/", payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            response.data["titulo"][0],
            "Ya existe una tarea con ese título.",
        )
        self.assertEqual(Tarea.objects.count(), 1)

    def test_task_form_rejects_duplicate_title_ignoring_case_and_spaces(self):
        self.authenticate()
        Tarea.objects.create(**self.payload)
        payload = {**self.payload, "titulo": "  preparar   ENTREGA "}

        response = self.client.post("/tareas/", payload, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, "Ya existe una tarea con ese título.")
        self.assertEqual(Tarea.objects.count(), 1)

    def test_database_rejects_duplicate_normalized_title(self):
        Tarea.objects.create(**self.payload)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Tarea.objects.create(
                    **{**self.payload, "titulo": "PREPARAR   ENTREGA"}
                )

        self.assertEqual(Tarea.objects.count(), 1)

    def test_retrieve_tarea(self):
        self.authenticate_api()
        tarea = Tarea.objects.create(**self.payload)

        response = self.client.get(f"/api/tareas/{tarea.id}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], tarea.id)
        self.assertEqual(response.data["titulo"], self.payload["titulo"])

    def test_retrieve_missing_tarea_returns_json_404(self):
        self.authenticate_api()

        response = self.client.get(
            "/api/tareas/999999/",
            HTTP_ACCEPT="application/json",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(response["Content-Type"], "application/json")

    def test_update_tarea(self):
        self.authenticate_api()
        tarea = Tarea.objects.create(**self.payload)

        response = self.client.patch(
            f"/api/tareas/{tarea.id}/",
            {"estado": "completada"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        tarea.refresh_from_db()
        self.assertEqual(tarea.estado, Tarea.Estado.COMPLETADA)

    def test_put_replaces_tarea_with_complete_payload(self):
        self.authenticate_api()
        tarea = Tarea.objects.create(**self.payload)
        replacement = {
            "titulo": "Actualizar tarea completa",
            "descripcion": "Datos reemplazados por PUT",
            "estado": "en_progreso",
            "fecha_vencimiento": "2026-12-20",
        }

        response = self.client.put(
            f"/api/tareas/{tarea.id}/",
            replacement,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "application/json")
        tarea.refresh_from_db()
        self.assertEqual(tarea.titulo, replacement["titulo"])
        self.assertEqual(tarea.descripcion, replacement["descripcion"])
        self.assertEqual(tarea.estado, replacement["estado"])
        self.assertEqual(
            tarea.fecha_vencimiento.isoformat(),
            replacement["fecha_vencimiento"],
        )

    def test_update_tarea_keeps_its_own_title_without_false_duplicate(self):
        self.authenticate_api()
        tarea = Tarea.objects.create(**self.payload)

        response = self.client.patch(
            f"/api/tareas/{tarea.id}/",
            {"titulo": " preparar   ENTREGA "},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Tarea.objects.count(), 1)

    def test_delete_tarea(self):
        self.authenticate_api()
        tarea = Tarea.objects.create(**self.payload)

        response = self.client.delete(f"/api/tareas/{tarea.id}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(response.content, b"")
        self.assertFalse(Tarea.objects.filter(id=tarea.id).exists())

    def test_create_tarea_rejects_invalid_status(self):
        self.authenticate_api()
        payload = {**self.payload, "estado": "desconocido"}

        response = self.client.post("/api/tareas/", payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(Tarea.objects.count(), 0)

    def test_api_requires_token_authentication(self):
        response = self.client.get("/api/tareas/")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_token_authentication_endpoint_returns_user_token(self):
        get_user_model().objects.create_user(
            username=self.username,
            password=self.password,
        )

        response = self.client.post(
            "/api/token-auth/",
            {"username": self.username, "password": self.password},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(Token.objects.filter(key=response.data["token"]).exists())

    def test_productos_api_endpoints_are_not_available(self):
        for endpoint in ("/api/productos/", "/api/productos/1/"):
            with self.subTest(endpoint=endpoint):
                response = self.client.get(
                    endpoint,
                    HTTP_ACCEPT="application/json",
                )
                self.assertEqual(
                    response.status_code,
                    status.HTTP_404_NOT_FOUND,
                )

    def test_api_browser_login_enables_session_authentication(self):
        get_user_model().objects.create_user(
            username=self.username,
            password=self.password,
        )

        response = self.client.post(
            "/api-auth/login/",
            {
                "username": self.username,
                "password": self.password,
                "next": "/api/tareas/",
            },
            format="multipart",
        )
        self.assertRedirects(response, "/api/tareas/")

        response = self.client.get(
            "/api/tareas/",
            HTTP_ACCEPT="text/html",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, 'name="titulo"')

    def test_home_page_displays_task_summary_and_links(self):
        Tarea.objects.create(**self.payload)

        response = self.client.get("/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, "Gestión de tareas")
        self.assertContains(response, "tarea registrada")
        self.assertContains(response, 'href="/tareas/"')
        self.assertContains(response, 'href="http://127.0.0.1:8081/"')

    def test_task_page_displays_bootstrap_form(self):
        self.authenticate()

        response = self.client.get("/tareas/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, "Nueva tarea")
        self.assertContains(response, 'name="titulo"')
        self.assertContains(response, 'name="descripcion"')
        self.assertContains(response, 'name="estado"')
        self.assertContains(response, 'name="fecha_vencimiento"')
        self.assertContains(response, "bootstrap/4.5.2")

    def test_task_page_offers_get_put_and_delete_for_each_task(self):
        self.authenticate()
        tarea = Tarea.objects.create(**self.payload)

        response = self.client.get("/tareas/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, "GET Ver")
        self.assertContains(response, "PUT Editar")
        self.assertContains(response, "DELETE Eliminar")
        self.assertContains(
            response,
            f'data-api-url="/api/tareas/{tarea.id}/"',
        )

    def test_task_page_saves_valid_form(self):
        self.authenticate()

        response = self.client.post(
            "/tareas/",
            self.payload,
            format="multipart",
        )

        self.assertRedirects(response, "/tareas/")
        self.assertEqual(Tarea.objects.count(), 1)
        self.assertEqual(Tarea.objects.get().titulo, self.payload["titulo"])

    def test_task_page_rejects_empty_title(self):
        self.authenticate()
        payload = {**self.payload, "titulo": ""}

        response = self.client.post("/tareas/", payload, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, "Este campo es obligatorio.")
        self.assertEqual(Tarea.objects.count(), 0)

    def test_task_page_redirects_anonymous_user_to_login(self):
        response = self.client.get("/tareas/")

        self.assertRedirects(response, "/login/?next=/tareas/")

    def test_login_page_is_available_and_login_authenticates(self):
        get_user_model().objects.create_user(
            username=self.username,
            password=self.password,
        )

        response = self.client.get("/login/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, "Iniciar sesión")

        response = self.client.post(
            "/login/",
            {"username": self.username, "password": self.password},
            format="multipart",
        )

        self.assertRedirects(response, "/tareas/")
        self.assertEqual(self.client.get("/tareas/").status_code, status.HTTP_200_OK)

    def test_login_rejects_invalid_credentials(self):
        response = self.client.post(
            "/login/",
            {"username": self.username, "password": "incorrecta"},
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, "El usuario o la contraseña no son correctos.")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_does_not_redirect_to_another_host(self):
        get_user_model().objects.create_user(
            username=self.username,
            password=self.password,
        )

        response = self.client.post(
            "/login/?next=https://example.com/",
            {
                "username": self.username,
                "password": self.password,
                "next": "https://example.com/",
            },
            format="multipart",
        )

        self.assertRedirects(response, "/tareas/")

    def test_logout_requires_post_and_ends_session(self):
        self.authenticate()

        response = self.client.get("/logout/")

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        response = self.client.post("/logout/")

        self.assertRedirects(response, "/login/")
        self.assertRedirects(self.client.get("/tareas/"), "/login/?next=/tareas/")
