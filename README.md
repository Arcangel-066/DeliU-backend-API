# DeliU — Backend API

Backend de **DeliU**, una aplicación de gestión de cafetería universitaria, desarrollado con Django y Django REST Framework.

El backend proporciona una API REST para gestionar usuarios, autenticación, productos, categorías, pedidos y pagos simulados. Se integra con un frontend independiente desarrollado en Ionic y Angular.

---

## 1. Tecnologías utilizadas

- Python
- Django
- Django REST Framework
- Django REST Framework Token Authentication
- SQLite
- Gunicorn
- dj-database-url

## 2. Arquitectura del proyecto

El sistema utiliza una arquitectura cliente-servidor:

- **Frontend:** Ionic + Angular.
- **Backend:** Django REST Framework.
- **Base de datos:** SQLite para desarrollo local.
- **Autenticación:** tokens de acceso.
- **Comunicación:** API REST mediante JSON.

El backend administra la lógica de negocio y la persistencia de información, mientras que el frontend proporciona la interfaz de usuario.

## 3. Estructura de carpetas

```text
DeliU-backend-API/
│
├── cafeteria/
│   ├── migrations/
│   ├── models.py
│   ├── serializers.py
│   ├── permissions.py
│   ├── urls.py
│   └── views.py
│
├── deliu/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── .gitignore
├── manage.py
├── requirements.txt
├── runtime.txt
├── Procfile
├── README.md
└── setup_demo.py
```

## 4. Requisitos

- Python 3.10 o superior.
- pip.
- Git.
- Un entorno de desarrollo como Visual Studio Code.

## 5. Instalación y ejecución

Clonar el repositorio:

```bash
git clone URL_DEL_REPOSITORIO
cd DeliU-backend-API
```

Crear el entorno virtual:

```bash
python -m venv venv
```

Activarlo en Windows:

```powershell
venv\Scripts\activate
```

Instalar dependencias:

```bash
pip install -r requirements.txt
```

Aplicar migraciones:

```bash
python manage.py migrate
```

Cargar datos de demostración:

```bash
python setup_demo.py
```

Iniciar el servidor:

```bash
python manage.py runserver
```

La API estará disponible en:

```text
http://127.0.0.1:8000/api/
```

## 6. Configuración

El proyecto utiliza variables de entorno para algunos parámetros de configuración.

| Variable | Descripción |
|---|---|
| SECRET_KEY | Clave secreta de Django. |
| DEBUG | Activa o desactiva el modo de depuración. |
| ALLOWED_HOSTS | Lista de hosts permitidos. |
| DATABASE_URL | Configuración opcional de base de datos. |

Para desarrollo local, el proyecto utiliza SQLite y dispone de una clave predeterminada de desarrollo.

Para producción se deben configurar una clave secreta segura, `DEBUG=False`, hosts permitidos y una base de datos adecuada.

No se deben publicar archivos `.env`, contraseñas ni credenciales privadas.

## 7. Autenticación

DeliU utiliza **Token Authentication**.

Las peticiones protegidas deben incluir:

```http
Authorization: Token TU_TOKEN
```

### Endpoints de autenticación

| Método | Endpoint | Descripción |
|---|---|---|
| POST | `/api/auth/register/` | Registrar estudiante. |
| POST | `/api/auth/login/` | Iniciar sesión. |
| POST | `/api/auth/logout/` | Cerrar sesión. |
| GET | `/api/auth/me/` | Consultar usuario autenticado. |

### Registro

`POST /api/auth/register/`

Ejemplo:

```json
{
  "username": "estudiante1",
  "first_name": "Juan",
  "last_name": "Perez",
  "email": "juan@example.com",
  "password": "ClaveSegura123"
}
```

Validaciones:

- El nombre de usuario debe ser único.
- El correo electrónico debe ser único.
- La contraseña debe tener mínimo seis caracteres.
- El registro público no permite asignar permisos administrativos.

Los usuarios se crean inicialmente como usuarios estándar.

### Inicio de sesión

`POST /api/auth/login/`

```json
{
  "username": "estudiante1",
  "password": "ClaveSegura123"
}
```

La respuesta contiene el token y la información del usuario.

Las cuentas desactivadas reciben una respuesta HTTP 403 con un mensaje informativo.

### Cierre de sesión

`POST /api/auth/logout/`

Elimina el token de autenticación del usuario.

## 8. Gestión de categorías

Las categorías permiten organizar los productos de la cafetería.

| Método | Endpoint | Acceso |
|---|---|---|
| GET | `/api/categorias/` | Público |
| GET | `/api/categorias/{id}/` | Público |
| POST | `/api/categorias/` | Administrador |
| PUT | `/api/categorias/{id}/` | Administrador |
| PATCH | `/api/categorias/{id}/` | Administrador |
| DELETE | `/api/categorias/{id}/` | Administrador |

## 9. Gestión de productos

Permite consultar y administrar el catálogo de la cafetería.

| Método | Endpoint | Acceso |
|---|---|---|
| GET | `/api/productos/` | Público |
| GET | `/api/productos/{id}/` | Público |
| POST | `/api/productos/` | Administrador |
| PUT | `/api/productos/{id}/` | Administrador |
| PATCH | `/api/productos/{id}/` | Administrador |
| DELETE | `/api/productos/{id}/` | Administrador |

### Filtros disponibles

Buscar productos:

```text
/api/productos/?q=cafe
```

Filtrar por categoría:

```text
/api/productos/?categoria=1
```

Filtrar por disponibilidad:

```text
/api/productos/?disponible=true
```

Los usuarios que no son administradores solamente consultan productos disponibles.

## 10. Gestión de pedidos

Los pedidos permiten registrar productos, cantidades, notas y estados.

| Método | Endpoint | Descripción |
|---|---|---|
| GET | `/api/pedidos/` | Consultar pedidos. |
| GET | `/api/pedidos/{id}/` | Consultar pedido específico. |
| POST | `/api/pedidos/crear/` | Crear pedido vacío. |
| POST | `/api/pedidos/confirmar/` | Crear pedido con productos. |
| POST | `/api/pedidos/{id}/items/` | Agregar producto. |
| PATCH | `/api/pedidos/{id}/items/{item_id}/` | Actualizar cantidad. |
| DELETE | `/api/pedidos/{id}/items/{item_id}/` | Eliminar producto. |
| PATCH | `/api/pedidos/{id}/notas/` | Actualizar notas. |
| POST | `/api/pedidos/{id}/pagar/` | Registrar pago. |
| PATCH | `/api/pedidos/{id}/estado/` | Cambiar estado. |

### Confirmar pedido

`POST /api/pedidos/confirmar/`

Ejemplo:

```json
{
  "items": [
    {
      "producto_id": 1,
      "cantidad": 2
    },
    {
      "producto_id": 2,
      "cantidad": 1
    }
  ]
}
```

El backend valida los productos, registra los elementos del pedido y calcula el total.

### Agregar productos

`POST /api/pedidos/{id}/items/`

```json
{
  "producto_id": 1,
  "cantidad": 2
}
```

### Actualizar cantidad

`PATCH /api/pedidos/{id}/items/{item_id}/`

```json
{
  "cantidad": 3
}
```

### Eliminar producto

`DELETE /api/pedidos/{id}/items/{item_id}/`

### Actualizar notas

`PATCH /api/pedidos/{id}/notas/`

```json
{
  "notas": "Sin cebolla"
}
```

Los pedidos solamente pueden modificarse mientras están pendientes.

## 11. Sistema de pagos

DeliU implementa un sistema de **pagos simulados con fines académicos**.

No existe conexión con entidades bancarias ni pasarelas de pago reales.

`POST /api/pedidos/{id}/pagar/`

Ejemplo:

```json
{
  "metodo": "efectivo"
}
```

El backend:

1. Comprueba que el pedido tenga productos.
2. Verifica que no exista un pago anterior.
3. Registra el método de pago.
4. Genera una referencia de pago.
5. Establece el pago como aprobado.
6. Cambia el estado del pedido a `en_preparacion`.

La respuesta contiene la información del pago y del pedido actualizado.

## 12. Estados de los pedidos

Los estados utilizados son:

| Estado | Descripción |
|---|---|
| pendiente | Pedido creado, pendiente de pago. |
| en_preparacion | Pago registrado y pedido en preparación. |
| listo | Pedido preparado. |
| entregado | Pedido entregado al estudiante. |
| cancelado | Pedido cancelado. |

Los administradores pueden actualizar los estados mediante:

`PATCH /api/pedidos/{id}/estado/`

Ejemplo:

```json
{
  "estado": "listo"
}
```

## 13. Administración de usuarios

Los endpoints administrativos permiten consultar usuarios y gestionar sus permisos.

| Método | Endpoint | Descripción |
|---|---|---|
| GET | `/api/usuarios/` | Listar usuarios. |
| GET | `/api/usuarios/{id}/` | Consultar usuario. |
| PATCH | `/api/usuarios/{id}/estado/` | Activar o desactivar cuenta. |
| PATCH | `/api/usuarios/{id}/rol/` | Cambiar permisos administrativos. |

Las operaciones están protegidas para administradores.

El backend incluye restricciones para evitar:

- Desactivar la propia cuenta.
- Quitar los propios permisos administrativos.
- Desactivar al último administrador activo.
- Retirar los permisos del último administrador activo.

## 14. Datos de demostración

El archivo `setup_demo.py` permite preparar datos iniciales para pruebas académicas.

Crea categorías, productos y una cuenta administrativa de demostración.

Credenciales locales de demostración:

```text
Usuario: admin
Contraseña: admin123
```

Estas credenciales son exclusivamente para desarrollo y demostración. No deben utilizarse en producción.

Se recomienda cambiar la contraseña inmediatamente después de instalar los datos de demostración.

## 15. Base de datos

Para desarrollo local se utiliza SQLite.

El proyecto también contempla una variable `DATABASE_URL` para configurar otra base de datos mediante `dj-database-url`.

El archivo `db.sqlite3` no debe incluirse en el repositorio.

Las migraciones se encuentran en:

```text
cafeteria/migrations/
```

## 16. Pruebas de la API

Se puede utilizar Postman o Thunder Client para comprobar los endpoints.

Procedimiento:

1. Ejecutar el servidor Django.
2. Registrar un estudiante.
3. Iniciar sesión.
4. Copiar el token recibido.
5. Configurar el encabezado de autenticación.
6. Consultar categorías y productos.
7. Crear y confirmar un pedido.
8. Realizar el pago simulado.
9. Consultar el historial de pedidos.
10. Iniciar sesión como administrador y probar la gestión de usuarios y pedidos.

Encabezado para peticiones protegidas:

```http
Authorization: Token TU_TOKEN
```

## 17. Consideraciones de seguridad

- No publicar claves secretas ni contraseñas.
- No subir la base de datos local.
- Desactivar `DEBUG` en producción.
- Configurar `ALLOWED_HOSTS` correctamente.
- Utilizar credenciales seguras para los administradores.
- Proteger los endpoints administrativos.
- No utilizar las credenciales de demostración en producción.

---

**DeliU — Sistema de gestión de cafetería universitaria.**

Proyecto académico desarrollado con Django REST Framework e Ionic + Angular.