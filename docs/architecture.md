# ControlTaller — Arquitectura técnica

## Objetivo
Sistema liviano de gestión de taller: portal mayorista de clientes, pedidos, inventario de insumos y productos terminados, órdenes de producción y registro diario por empleado.

## Decisiones funcionales
- Inventario dual: materias primas/insumos y productos terminados.
- Producción informada mediante partes diarios por empleado y variante.
- Portal de clientes con usuario y contraseña.
- Productos con variantes; cada variante tiene SKU, atributos y stock propio.
- Pedidos se agrupan para planificar producción, sin perder la relación con el cliente y el pedido original.

## Arquitectura propuesta
Monolito modular, API REST:
- Frontend: React + TypeScript + Vite + Tailwind.
- Backend: Python 3.12 + FastAPI + Pydantic 2 + SQLAlchemy 2.
- Base de datos: PostgreSQL.
- Migraciones: Alembic.
- Autenticación: JWT de acceso corto + refresh token revocable; contraseñas con Argon2id.
- Despliegue: Docker Compose (web, api, postgres, proxy). No incorporar Redis/Celery hasta que exista una necesidad real.

## Aplicaciones / roles
1. Portal cliente: catálogo, variantes, carrito, confirmar pedido, historial y estado.
2. Panel administración: dashboard, clientes, catálogo, pedidos, acumulación, órdenes, inventario, empleados y reportes.
3. Panel empleado: órdenes asignadas, registro de unidades terminadas por jornada y consulta de historial propio.

Roles: ADMIN, SUPERVISOR, EMPLOYEE, CUSTOMER. El backend aplica autorización por rol y propiedad del recurso; ocultar botones en frontend no es seguridad.

## Modelo de dominio
- users: credenciales, rol, activo, último acceso.
- customers: datos comerciales asociados a users.
- employees: perfil laboral asociado a users.
- products: producto base, nombre, descripción, categoría, activo.
- product_variants: SKU único, atributos JSONB (ej. color/modelo/tamaño), precio, activo.
- materials: insumos y materias primas, unidad de medida y stock mínimo.
- inventory_locations: depósitos/ubicaciones.
- inventory_movements: movimientos inmutables con tipo, artículo, cantidad, ubicación, referencia, usuario y fecha. Tipos separados para variante de producto y material.
- orders / order_items: pedido, cliente, estado, variante, cantidad, precio congelado al confirmar y cantidad entregada.
- production_orders / production_order_items: lote/orden, estado, variante, cantidad requerida, cantidad objetivo y cantidad aprobada.
- production_assignments: asignación de orden/variante a empleado.
- daily_production_entries: fecha, empleado, asignación, variante, cantidad informada, cantidad aprobada/rechazada, observaciones y usuario que valida.
- audit_logs: cambios sensibles y eventos relevantes.

Relaciones principales:
- Un producto tiene muchas variantes.
- Un pedido tiene muchos renglones; cada renglón referencia una variante.
- Una orden de producción agrupa cantidades por variante y puede cubrir varios pedidos.
- Una orden puede tener asignaciones a varios empleados.
- Cada parte diario corresponde a un empleado y una asignación.
- Los movimientos de inventario son el libro de movimientos; el saldo se calcula o mantiene como proyección transaccional.

## Reglas de negocio críticas
1. SKU único por variante.
2. El precio y descripción comercial relevantes se copian al renglón del pedido al confirmar, para conservar el historial aunque cambie el catálogo.
3. Los pedidos confirmados no se editan silenciosamente: se cancelan/revisan con trazabilidad.
4. La planificación calcula necesidad por variante: demanda abierta menos stock terminado disponible no reservado.
5. Los pedidos conservan su detalle y asignación de cantidades; una orden de producción puede consolidar varios pedidos.
6. Registrar producción diaria no equivale automáticamente a aprobarla. Supervisor valida unidades buenas/rechazadas.
7. Al aprobar unidades terminadas, se registra entrada de producto terminado y, cuando corresponda, consumo de materiales.
8. Materias primas se controlan por movimientos. El descuento automático requiere receta/lista de materiales (BOM) por variante; si no existe, el consumo se registra manualmente. No inventar consumos.
9. Las entregas descuentan stock terminado y actualizan cantidades entregadas por renglón.
10. Todas las operaciones que cambian saldos se ejecutan en transacciones de base de datos con bloqueo/consistencia para evitar stock negativo por pedidos concurrentes.
11. Cantidades se guardan como NUMERIC/DECIMAL; nunca float para cantidades o dinero.
12. Fechas de producción se guardan como DATE y timestamps en UTC.

## Estados sugeridos
Pedido: PENDING_REVIEW, CONFIRMED, PLANNED, IN_PRODUCTION, READY, PARTIALLY_DELIVERED, DELIVERED, CANCELLED.
Orden de producción: DRAFT, RELEASED, IN_PROGRESS, COMPLETED, CANCELLED.
Parte diario: SUBMITTED, APPROVED, PARTIALLY_APPROVED, REJECTED.

## Flujos
### Pedido
Cliente inicia sesión -> consulta catálogo -> selecciona variante/cantidad -> confirma -> backend valida usuario, catálogo y reglas -> pedido aparece en administración.

### Planificación
Supervisor selecciona pedidos confirmados aún no cubiertos -> sistema agrupa cantidades por variante -> resta stock terminado disponible no reservado -> supervisor ajusta y libera orden -> cantidades quedan vinculadas a los pedidos de origen.

### Producción diaria
Empleado abre asignación -> informa unidades terminadas del día y observaciones -> supervisor aprueba/rechaza -> aprobación genera movimiento de entrada de producto terminado y actualiza avance.

### Materiales
Alta de materiales, unidades, stock mínimo y movimientos de entrada/salida/ajuste. La receta de fabricación se agrega como fase posterior para automatizar consumo.

### Entrega
Supervisor prepara entrega total o parcial -> valida disponibilidad -> registra salida -> actualiza estado del pedido.

## API inicial
Auth:
- POST /api/v1/auth/login
- POST /api/v1/auth/refresh
- POST /api/v1/auth/logout
- GET /api/v1/auth/me

Catálogo y variantes:
- GET /api/v1/catalog
- GET /api/v1/products
- POST /api/v1/products
- POST /api/v1/products/{id}/variants
- PATCH /api/v1/variants/{id}

Clientes y usuarios:
- GET/POST /api/v1/customers
- GET/PATCH /api/v1/customers/{id}
- GET/POST /api/v1/employees

Pedidos:
- POST /api/v1/customer/orders
- GET /api/v1/customer/orders
- GET /api/v1/orders
- GET /api/v1/orders/{id}
- POST /api/v1/orders/{id}/confirm
- POST /api/v1/orders/{id}/cancel

Producción:
- GET /api/v1/production/planning
- POST /api/v1/production/orders
- GET /api/v1/production/orders
- POST /api/v1/production/orders/{id}/release
- POST /api/v1/production/assignments
- POST /api/v1/production/daily-entries
- POST /api/v1/production/daily-entries/{id}/approve

Inventario:
- GET /api/v1/inventory/finished
- GET /api/v1/inventory/materials
- POST /api/v1/inventory/material-movements
- POST /api/v1/inventory/finished-adjustments
- GET /api/v1/inventory/movements

Entregas:
- POST /api/v1/orders/{id}/deliveries

## Pantallas MVP
Cliente: login, catálogo, detalle de variante, carrito, confirmación, mis pedidos.
Administración: resumen, pedidos, planificación acumulada, órdenes de producción, stock terminado, materiales, clientes, empleados.
Empleado: mis asignaciones, cargar producción del día, historial.
Supervisor: revisión y aprobación de partes diarios.

## Seguridad y calidad
- Contraseñas con Argon2id; tokens revocables y expiración.
- Validación de permisos en backend en cada endpoint.
- Rate limiting en login, CORS restringido, secretos por variables de entorno.
- Validación de cantidades positivas y stock bajo transacción.
- Auditoría de ajustes, aprobaciones, cancelaciones y entregas.
- Backups de PostgreSQL y migraciones versionadas.
- Tests para pedidos concurrentes, reserva/entrega, producción aprobada y permisos entre clientes.

## Pedidos — primera implementación

La API ya contempla el alta de pedidos autenticados desde el portal y la administración básica:
- El cliente solo puede crear pedidos para su propio perfil.
- Se agrupan renglones repetidos de una misma variante.
- Se rechazan variantes inactivas o inexistentes.
- El precio, SKU y nombres del producto/variante se copian al renglón para conservar el historial comercial.
- El historial del cliente queda limitado a sus propios pedidos.
- Administración y supervisión pueden consultar pedidos y confirmar o cancelar los que estén pendientes.
- Las transiciones posteriores (planificación, producción, entrega) quedan reservadas a los siguientes módulos.
- Todavía no se reserva ni descuenta stock al crear o confirmar pedidos; ese control se incorporará junto al módulo de inventario.

## Fases de implementación
1. Base del proyecto, configuración, Docker, DB, migraciones y autenticación.
2. Catálogo, variantes, clientes y portal.
3. Pedidos y planificación/acumulación por variante.
4. Inventario de materiales y productos terminados.
5. Órdenes, asignaciones y partes diarios.
6. Aprobación, entregas, reportes, pruebas y despliegue.

## Fuera del MVP
Facturación AFIP, contabilidad, compras/proveedores, costos completos, nómina, CRM, multiempresa, automatizaciones complejas y aplicación móvil nativa.


## Implementación añadida: inventario, producción y portal

### Inventario
- Materiales con código, nombre y unidad.
- Saldos separados para materiales y variantes terminadas.
- Libro de movimientos con delta firmado, tipo, referencia, observación, usuario y fecha.
- Entradas y salidas reciben cantidad positiva; el backend aplica el signo. Ajustes usan diferencia positiva o negativa explícita.
- Se rechazan saldos negativos y se serializan escrituras por artículo mediante bloqueo transaccional.

### Producción
- Órdenes con código y renglones de variante/cantidad objetivo.
- Asignaciones a usuarios EMPLOYEE y partes diarios por asignación/fecha.
- El empleado solo puede informar su propia asignación.
- ADMIN/SUPERVISOR aprueba cada parte una sola vez. La cantidad aprobada no puede superar la informada y genera movimiento PRODUCTION_IN al stock terminado.

### Portal web
- Login JWT, persistencia local del token y cierre de sesión.
- Panel para administración/supervisión, catálogo y pedidos del cliente, e interfaz de empleado para asignaciones y parte diario.
- Es una primera interfaz operativa; algunas operaciones aún requieren IDs y los permisos siempre se validan en backend.

### Pendientes explícitos
- Migraciones Alembic para tablas y ENUM nuevos.
- Planificación automática de demanda confirmada menos stock disponible y relación entre órdenes de producción y pedidos originales.
- Reserva de stock y entregas.
- Recetas/BOM para consumo automático de materiales.
- Carrito multiartículo y administración de clientes/empleados desde UI.
- Pruebas automatizadas y despliegue validado.
