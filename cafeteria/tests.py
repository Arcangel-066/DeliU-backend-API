from django.contrib.auth.models import User
from rest_framework.test import APITestCase
from rest_framework.authtoken.models import Token

from .models import Categoria, Producto


class AuthAndApiTests(APITestCase):
    def test_multiple_students_and_admins_can_register(self):
        users = [
            ("student1", "student"),
            ("student2", "student"),
            ("admin1", "admin"),
            ("admin2", "admin"),
        ]

        for username, role in users:
            response = self.client.post(
                "/api/auth/register/",
                {
                    "username": username,
                    "first_name": username,
                    "last_name": "Test",
                    "email": f"{username}@example.com",
                    "password": "Clave12345",
                    "role": role,
                },
                format="json",
            )
            self.assertEqual(response.status_code, 201)

        self.assertEqual(User.objects.filter(is_staff=False).count(), 2)
        self.assertEqual(User.objects.filter(is_staff=True).count(), 2)

    def test_student_can_login_and_view_products(self):
        User.objects.create_user(
            username="student",
            email="student@example.com",
            password="Clave12345",
        )
        Categoria.objects.create(nombre="Bebidas")
        Producto.objects.create(
            nombre="Café",
            precio=2500,
            categoria=Categoria.objects.first(),
        )

        response = self.client.post(
            "/api/auth/login/",
            {"username": "student", "password": "Clave12345"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {response.data['token']}")

        response = self.client.get("/api/productos/")
        self.assertEqual(response.status_code, 200)
