# ControlTaller

Sistema web para talleres y pequeños fabricantes: pedidos de clientes, catálogo con variantes, inventario de insumos y productos terminados, y registro diario de producción por empleado.

## Estado actual

Primera base técnica en construcción. Ya están preparados:
- API FastAPI y configuración Docker Compose con PostgreSQL.
- Modelo inicial de usuarios y roles: `ADMIN`, `SUPERVISOR`, `EMPLOYEE`, `CUSTOMER`.
- Autenticación con contraseñas hasheadas (Argon2) y tokens JWT.
- Creación inicial del administrador mediante variables de entorno.
- Endpoint para que un administrador cree usuarios.
- Interfaz inicial del panel (todavía estática).

Todavía no están implementados los módulos operativos de pedidos, variantes, inventario ni producción. La API aún necesita migraciones Alembic y pruebas automatizadas antes de considerarse lista para producción.

## Inicio local

1. Copiar `.env.example` a `.env`.
2. Cambiar obligatoriamente `POSTGRES_PASSWORD`, `JWT_SECRET` e `INITIAL_ADMIN_PASSWORD`.
3. Ejecutar:

```bash
docker compose up --build
```

4. API: http://localhost:8000
5. Documentación interactiva: http://localhost:8000/docs
6. Salud: http://localhost:8000/health

En entorno `development`, las tablas iniciales se crean automáticamente al iniciar la API. En producción se deben gestionar con migraciones, no con `create_all`.

## Primeros endpoints

- `POST /api/v1/auth/login`: inicia sesión y devuelve un JWT.
- `GET /api/v1/auth/me`: devuelve el usuario autenticado.
- `POST /api/v1/auth/users`: crea usuarios internos; requiere rol `ADMIN`.
- `GET /api/v1/catalog`: catálogo público de productos y variantes activos.
- `GET/POST /api/v1/products`: consulta y alta de productos; requiere `ADMIN` o `SUPERVISOR`.
- `POST /api/v1/products/{id}/variants`: alta de variante con SKU único.
- `PATCH /api/v1/variants/{id}`: actualización de variante.
- `GET/POST /api/v1/customers`: listado y alta de clientes; requiere `ADMIN` o `SUPERVISOR`.
- `GET /api/v1/customers/me`: perfil del cliente autenticado.
- `POST /api/v1/customer/orders`: crea un pedido desde la cuenta del cliente.
- `GET /api/v1/customer/orders`: historial privado del cliente.
- `GET /api/v1/orders`: listado administrativo (últimos 200); requiere `ADMIN` o `SUPERVISOR`.
- `GET /api/v1/orders/{id}`: detalle con control de propiedad para clientes.
- `PATCH /api/v1/orders/{id}/status`: confirma o cancela pedidos; requiere `ADMIN` o `SUPERVISOR`.

Ejemplo de inicio de sesión:

```json
{
  "email": "admin@example.com",
  "password": "cambiar-esta-clave"
}
```

## Documentación

Ver [arquitectura y alcance](docs/architecture.md).
