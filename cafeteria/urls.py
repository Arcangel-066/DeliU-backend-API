from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    RegisterView, LoginView, LogoutView, MeView,
    CategoriaViewSet, ProductoViewSet, PedidoViewSet, UsuarioViewSet,
)

router = DefaultRouter()
router.register(r"categorias", CategoriaViewSet, basename="categoria")
router.register(r"productos", ProductoViewSet, basename="producto")
router.register(r"pedidos", PedidoViewSet, basename="pedido")
router.register(r"usuarios", UsuarioViewSet, basename="usuario")

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/me/", MeView.as_view(), name="me"),
    path("", include(router.urls)),
]
