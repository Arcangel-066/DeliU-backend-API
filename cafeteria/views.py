from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Q
from rest_framework import status, viewsets
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Categoria, Producto, Pedido, ItemPedido, Pago
from .permissions import IsAdmin
from .serializers import (
    UserSerializer, RegisterSerializer, LoginSerializer,
    CategoriaSerializer, ProductoSerializer, PedidoSerializer,
    AddItemSerializer, UpdateItemSerializer, PagoSerializer,
)


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token = Token.objects.create(user=user)
        return Response({
            "message": "Usuario registrado correctamente.",
            "user": UserSerializer(user).data,
            "token": token.key,
        }, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        username = serializer.validated_data["username"]
        password = serializer.validated_data["password"]

        # Buscar el usuario por nombre de usuario
        try:
            usuario = User.objects.get(username=username)
        except User.DoesNotExist:
            usuario = None

        # Comprobar si existe pero está desactivado
        if usuario and not usuario.is_active:
            return Response(
                {
                    "detail": "Tu cuenta se encuentra desactivada. Contacta con el administrador para obtener ayuda."
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        # Validar credenciales
        user = authenticate(
            username=username,
            password=password,
        )

        if not user:
            return Response(
                {"detail": "Usuario o contraseña incorrectos."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        token, _ = Token.objects.get_or_create(user=user)

        return Response({
            "message": "Inicio de sesión correcto.",
            "token": token.key,
            "user": UserSerializer(user).data,
        })


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]
    authentication_classes = [TokenAuthentication]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response({"message": "Sesión cerrada correctamente."})


class MeView(APIView):
    permission_classes = [IsAuthenticated]
    authentication_classes = [TokenAuthentication]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class CategoriaViewSet(viewsets.ModelViewSet):
    queryset = Categoria.objects.all().order_by("nombre")
    serializer_class = CategoriaSerializer
    authentication_classes = [TokenAuthentication]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [AllowAny()]
        return [IsAdmin()]


class ProductoViewSet(viewsets.ModelViewSet):
    queryset = Producto.objects.select_related("categoria").all().order_by("nombre")
    serializer_class = ProductoSerializer
    authentication_classes = [TokenAuthentication]

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.query_params.get("q")
        categoria = self.request.query_params.get("categoria")
        disponible = self.request.query_params.get("disponible")

        if q:
            qs = qs.filter(Q(nombre__icontains=q) | Q(descripcion__icontains=q))
        if categoria:
            qs = qs.filter(categoria_id=categoria)
        if disponible is not None and disponible.lower() in ["true", "false"]:
            qs = qs.filter(disponible=disponible.lower() == "true")
        elif not self.request.user.is_staff:
            qs = qs.filter(disponible=True)
        return qs

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [AllowAny()]
        return [IsAdmin()]


class PedidoViewSet(viewsets.ModelViewSet):
    serializer_class = PedidoSerializer
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Pedido.objects.prefetch_related("items__producto").select_related("estudiante")
        if self.request.user.is_staff:
            return qs.all()
        return qs.filter(estudiante=self.request.user)

    def perform_create(self, serializer):
        serializer.save(estudiante=self.request.user)

    @action(detail=False, methods=["post"], url_path="crear")
    def crear(self, request):
        pedido = Pedido.objects.create(estudiante=request.user)
        return Response(
            PedidoSerializer(pedido).data,
            status=status.HTTP_201_CREATED
        )
    
    @action(detail=False, methods=["post"], url_path="confirmar")
    def confirmar(self, request):
        items = request.data.get("items", [])

        if not items:
            return Response(
                {"detail": "El pedido debe contener al menos un producto."},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            pedido = Pedido.objects.create(estudiante=request.user)

            for item_data in items:
                serializer = AddItemSerializer(data=item_data)
                serializer.is_valid(raise_exception=True)

                producto = serializer.validated_data["producto"]
                cantidad = serializer.validated_data["cantidad"]

                ItemPedido.objects.create(
                    pedido=pedido,
                    producto=producto,
                    cantidad=cantidad
                )

            pedido.calcular_total()

        return Response(
            PedidoSerializer(pedido).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=["post"], url_path="items")
    def agregar_item(self, request, pk=None):
        pedido = self.get_object()
        if pedido.estudiante_id != request.user.id and not request.user.is_staff:
            return Response({"detail": "No autorizado."}, status=403)
        if pedido.estado != "pendiente":
            return Response(
                {"detail": "Solo se pueden modificar pedidos pendientes."},
                status=400,
            )

        serializer = AddItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        producto = serializer.validated_data["producto"]
        cantidad = serializer.validated_data["cantidad"]

        with transaction.atomic():
            item, created = ItemPedido.objects.get_or_create(
                pedido=pedido, producto=producto
            )
            if not created:
                item.cantidad += cantidad
            else:
                item.cantidad = cantidad
            item.save()
            pedido.calcular_total()

        return Response(PedidoSerializer(pedido).data)

    @action(detail=True, methods=["patch"], url_path=r"items/(?P<item_id>[^/.]+)")
    def actualizar_item(self, request, pk=None, item_id=None):
        pedido = self.get_object()
        if pedido.estudiante_id != request.user.id and not request.user.is_staff:
            return Response({"detail": "No autorizado."}, status=403)
        if pedido.estado != "pendiente":
            return Response({"detail": "El pedido ya no está pendiente."}, status=400)

        item = ItemPedido.objects.filter(pk=item_id, pedido=pedido).first()
        if not item:
            return Response({"detail": "Ítem no encontrado."}, status=404)

        serializer = UpdateItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item.cantidad = serializer.validated_data["cantidad"]
        item.save()
        pedido.calcular_total()
        return Response(PedidoSerializer(pedido).data)

    @action(detail=True, methods=["delete"], url_path=r"items/(?P<item_id>[^/.]+)")
    def eliminar_item(self, request, pk=None, item_id=None):
        pedido = self.get_object()
        if pedido.estudiante_id != request.user.id and not request.user.is_staff:
            return Response({"detail": "No autorizado."}, status=403)
        if pedido.estado != "pendiente":
            return Response({"detail": "El pedido ya no está pendiente."}, status=400)

        deleted, _ = ItemPedido.objects.filter(pk=item_id, pedido=pedido).delete()
        if not deleted:
            return Response({"detail": "Ítem no encontrado."}, status=404)
        pedido.calcular_total()
        return Response(PedidoSerializer(pedido).data)

    @action(detail=True, methods=["patch"], url_path="notas")
    def actualizar_notas(self, request, pk=None):
        pedido = self.get_object()
        if pedido.estudiante_id != request.user.id and not request.user.is_staff:
            return Response({"detail": "No autorizado."}, status=403)
        pedido.notas = request.data.get("notas", "")
        pedido.save(update_fields=["notas", "fecha_actualizacion"])
        return Response(PedidoSerializer(pedido).data)

    @action(detail=True, methods=["post"], url_path="pagar")
    def pagar(self, request, pk=None):
        pedido = self.get_object()
        if pedido.estudiante_id != request.user.id and not request.user.is_staff:
            return Response({"detail": "No autorizado."}, status=403)
        if not pedido.items.exists():
            return Response({"detail": "El pedido no tiene productos."}, status=400)
        if hasattr(pedido, "pago"):
            return Response({"detail": "El pedido ya tiene un pago."}, status=400)

        serializer = PagoSerializer(data=request.data, context={"pedido": pedido})
        serializer.is_valid(raise_exception=True)
        pago = serializer.save()
        pedido.estado = "en_preparacion"
        pedido.save(update_fields=["estado", "fecha_actualizacion"])

        return Response(
            {
                "message": "Pago registrado correctamente.",
                "pago": PagoSerializer(pago).data,
                "pedido": PedidoSerializer(pedido).data,
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["patch"], url_path="estado")
    def actualizar_estado(self, request, pk=None):
        if not request.user.is_staff:
            return Response({"detail": "Se requieren permisos de administrador."}, status=403)

        pedido = self.get_object()
        estado = request.data.get("estado")
        validos = dict(Pedido.ESTADO_CHOICES)
        if estado not in validos:
            return Response(
                {"detail": f"Estado inválido. Valores permitidos: {list(validos.keys())}"},
                status=400,
            )
        pedido.estado = estado
        pedido.save(update_fields=["estado", "fecha_actualizacion"])
        return Response(PedidoSerializer(pedido).data)
    

class UsuarioViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = User.objects.all().order_by("username")
    serializer_class = UserSerializer
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAdmin]

    @action(detail=True, methods=["patch"], url_path="estado")
    def cambiar_estado(self, request, pk=None):
        usuario = self.get_object()

        is_active = request.data.get("is_active")

        if not isinstance(is_active, bool):
            return Response(
                {"error": "Debes enviar is_active como true o false."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if usuario.id == request.user.id and not is_active:
            return Response(
                {"error": "No puedes desactivar tu propia cuenta."},
                status=status.HTTP_400_BAD_REQUEST
            )
        if not is_active and usuario.is_staff:
            administradores_activos = User.objects.filter(
                is_staff=True,
                is_active=True
            ).count()

            if administradores_activos <= 1:
                return Response(
                    {"error": "No puedes desactivar al último administrador activo."},
                    status=status.HTTP_400_BAD_REQUEST
                )

        usuario.is_active = is_active
        usuario.save(update_fields=["is_active"])

        return Response(self.get_serializer(usuario).data)

    @action(detail=True, methods=["patch"], url_path="rol")
    def cambiar_rol(self, request, pk=None):
        usuario = self.get_object()

        is_staff = request.data.get("is_staff")

        if not isinstance(is_staff, bool):
            return Response(
                {"error": "Debes enviar is_staff como true o false."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if usuario.id == request.user.id and not is_staff:
            return Response(
                {"error": "No puedes quitarte tus propios permisos de administrador."},
                status=status.HTTP_400_BAD_REQUEST
            )
        if not is_staff and usuario.is_staff:
            administradores_activos = User.objects.filter(
                is_staff=True,
                is_active=True
            ).count()
        
            if usuario.is_active and administradores_activos <= 1:
                return Response(
                    {"error": "No puedes quitar los permisos del último administrador activo."},
                    status=status.HTTP_400_BAD_REQUEST
                )

        usuario.is_staff = is_staff
        usuario.save(update_fields=["is_staff"])

        return Response(self.get_serializer(usuario).data)

