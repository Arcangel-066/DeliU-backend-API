from django.contrib.auth.models import User
from rest_framework import serializers

from .models import Categoria, Producto, Pedido, ItemPedido, Pago


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "is_staff", "is_active"]

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "email",
            "password"
        ]

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError(
                "Ese nombre de usuario ya existe."
            )
        return value

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "Ese correo ya está registrado."
            )
        return value

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)

class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ["id", "nombre", "descripcion"]


class ProductoSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.CharField(source="categoria.nombre", read_only=True)

    class Meta:
        model = Producto
        fields = [
            "id", "nombre", "descripcion", "precio", "categoria",
            "categoria_nombre", "disponible", "tiempo_preparacion"
        ]


class ItemPedidoSerializer(serializers.ModelSerializer):
    producto_nombre = serializers.CharField(source="producto.nombre", read_only=True)
    precio_unitario = serializers.DecimalField(
        source="producto.precio", max_digits=10, decimal_places=2, read_only=True
    )
    subtotal = serializers.SerializerMethodField()

    class Meta:
        model = ItemPedido
        fields = [
            "id", "producto", "producto_nombre", "precio_unitario",
            "cantidad", "subtotal"
        ]

    def get_subtotal(self, obj):
        return obj.subtotal()


class PedidoSerializer(serializers.ModelSerializer):
    estudiante_nombre = serializers.CharField(source="estudiante.username", read_only=True)
    items = ItemPedidoSerializer(many=True, read_only=True)

    class Meta:
        model = Pedido
        fields = [
            "id", "estudiante", "estudiante_nombre", "estado",
            "fecha_creacion", "fecha_actualizacion", "notas",
            "total", "items"
        ]
        read_only_fields = [
            "estudiante", "fecha_creacion", "fecha_actualizacion",
            "total", "items"
        ]


class AddItemSerializer(serializers.Serializer):
    producto_id = serializers.PrimaryKeyRelatedField(
        queryset=Producto.objects.filter(disponible=True),
        source="producto"
    )
    cantidad = serializers.IntegerField(min_value=1, max_value=100, default=1)


class UpdateItemSerializer(serializers.Serializer):
    cantidad = serializers.IntegerField(min_value=1, max_value=100)


class PagoSerializer(serializers.ModelSerializer):
    pedido = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Pago
        fields = [
            "id", "pedido", "metodo", "estado", "fecha", "referencia"
        ]
        read_only_fields = ["id", "pedido", "estado", "fecha", "referencia"]

    def create(self, validated_data):
        import uuid
        pedido = self.context["pedido"]
        return Pago.objects.create(
            pedido=pedido,
            metodo=validated_data["metodo"],
            estado="aprobado",
            referencia=str(uuid.uuid4()).replace("-", "")[:12].upper(),
        )
