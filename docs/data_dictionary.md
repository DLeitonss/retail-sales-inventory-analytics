# Diccionario de datos y modelo

Todos los registros son sintéticos. Fechas en formato ISO `YYYY-MM-DD`; semanas de lunes a domingo.

| Tabla | Grano / clave | Campos |
| --- | --- | --- |
| stores | Una fila por store_id | store_id: texto; store_name: nombre ficticio; region: zona ficticia |
| products | Una fila por sku | sku: texto; product_name: equipo ficticio; category: Telefonía o Tablets |
| sales | sale_date + store_id + sku | units: entero >=0; cero significa venta cero dentro de una captura completa |
| inventory | observed_date + store_id + sku | stock_units: entero >=0; no existe fila si no hubo observación |
| sales_weekly | week_start + store_id + sku | units: suma semanal |
| inventory_weekly | week_start + store_id + sku observado | observed_date y stock_units del último registro dentro de la semana |
| weekly_detail | week_start + store_id + sku | Ventas + observación; age_days al domingo; inventario y antigüedad NULL cuando no hay visita |
| store_weekly | week_start + store_id | Ventas, comparación previa, pares esperados/observados, disponibilidad, inventario bajo y antigüedad |

`sales` e `inventory` referencian `stores` y `products`. La lista de semanas se deriva de una parrilla completa de ventas; la carga rechaza datos faltantes en esa parrilla. No se infiere surtido a partir de visitas.

Los porcentajes de inventario se calculan después de agregar numeradores y denominadores. No usar el promedio simple de porcentajes al filtrar varias tiendas. La fecha de referencia para antigüedad es el domingo de la semana analizada, no la fecha en que se abre el dashboard.

El archivo `manifest.json` registra semilla, período, cantidad de filas y SHA-256 de los CSV. Las salidas se pueden reconstruir desde el código del repositorio.
