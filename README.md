# ControlTaller

Sistema liviano para talleres: catálogo web para clientes, pedidos, inventario de materiales y productos terminados, y control diario de producción por empleado.

## Documentación
Ver [Arquitectura técnica](docs/architecture.md) para alcance, reglas de negocio, modelo de dominio, API y fases.

## Estado
En etapa de diseño e implementación inicial. Las decisiones de producto están documentadas; no hay aún un MVP funcional.

## Principios
- Monolito modular, API REST.
- PostgreSQL como fuente de verdad.
- Trazabilidad de pedidos, producción y movimientos de inventario.
- Variantes con SKU propio.
- Seguridad y permisos aplicados en backend.
