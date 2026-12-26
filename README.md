# ControlTaller

Sistema web para talleres y pequeños fabricantes: catálogo con variantes, clientes y pedidos, inventario de insumos/productos terminados y registro diario de producción por empleado.

## Estado de implementación

Implementado en la API:
- Base técnica FastAPI + PostgreSQL, usuarios y roles ADMIN, SUPERVISOR, EMPLOYEE, CUSTOMER, autenticación JWT y hash Argon2.
- Catálogo de productos y variantes con SKU.
- Clientes y pedidos comerciales, con precio y datos del artículo congelados en cada renglón.
- Inventario de materiales e insumos y de productos terminados por variante.
- Movimientos de entrada, salida, ajuste y entrada por producción aprobada, con usuario, fecha, referencia y observación.
- Órdenes de producción, asignaciones a empleados y partes diarios; la supervisión aprueba cantidades y la aprobación acredita stock terminado.
- Portal web con inicio de sesión, panel de gestión, catálogo y pedidos del cliente, vistas de pedidos, inventario y producción.

## Reglas y límites actuales
- Los pedidos no reservan ni descuentan stock al crearse o confirmarse. La reserva y la planificación automática de faltantes quedan pendientes.
- La creación de órdenes de producción todavía es manual y no consolida automáticamente la demanda de varios pedidos.
- La producción aprobada suma unidades al inventario de la variante. La carga diaria no mueve stock hasta la aprobación.
- No se descuenta automáticamente materia prima: todavía no existe receta/BOM por variante. Las salidas de materiales se cargan manualmente.
- No están implementadas entregas, devoluciones, ubicaciones múltiples ni compras/proveedores.
- El portal permite al cliente consultar catálogo, generar pedidos de una unidad por variante y ver su historial. El carrito de múltiples artículos y edición de cuenta quedan pendientes.
- Algunas operaciones administrativas avanzadas (por ejemplo, ajustes con diferencia explícita y alta de usuarios internos) se realizan mediante API.

## Inicio local
1. Copiar .env.example a .env.
2. Cambiar obligatoriamente POSTGRES_PASSWORD, JWT_SECRET e INITIAL_ADMIN_PASSWORD.
3. Ejecutar: docker compose up --build
4. API: http://localhost:8000
5. Documentación interactiva: http://localhost:8000/docs
6. Salud: http://localhost:8000/health
7. Frontend Vite: http://localhost:5173

En entorno development, las tablas se crean automáticamente al iniciar la API. En Vercel (Preview/Production) la API no ejecuta migraciones ni crea usuarios durante el arranque: las instancias serverless pueden iniciar en paralelo y repetidamente. Las migraciones se ejecutan como paso operativo independiente desde `backend` con `alembic upgrade head`. Después, el administrador inicial se crea una sola vez con `python scripts/bootstrap_admin.py`, usando `INITIAL_ADMIN_EMAIL` e `INITIAL_ADMIN_PASSWORD`. El endpoint `/health` comprueba que la API responde; `/ready` comprueba la conexión y la existencia de la tabla `users`. Los cambios de modelos requieren migraciones versionadas antes de desplegar.

## Endpoints principales
- Auth: POST /api/v1/auth/login, GET /api/v1/auth/me, POST /api/v1/auth/users.
- Catálogo: GET /api/v1/catalog, operaciones de productos y variantes.
- Clientes: GET/POST /api/v1/customers, GET /api/v1/customers/me.
- Pedidos: POST /api/v1/customer/orders, GET /api/v1/customer/orders, GET /api/v1/orders, GET /api/v1/orders/{id}, PATCH /api/v1/orders/{id}/status.
- Inventario: GET /api/v1/inventory/materials, POST /api/v1/inventory/materials, GET /api/v1/inventory/balances, GET /api/v1/inventory/movements, movimientos y ajustes por material o variante.
- Producción: POST/GET /api/v1/production/orders, POST /api/v1/production/orders/{id}/release, POST/GET /api/v1/production/assignments, POST/GET /api/v1/production/daily-entries, POST /api/v1/production/daily-entries/{id}/review.

## Validación pendiente
Los cambios se subieron al repositorio, pero todavía no se ejecutaron Docker Compose, migraciones, pruebas automatizadas ni compilación TypeScript. No considerar esta versión validada ni lista para producción hasta completar esas verificaciones.