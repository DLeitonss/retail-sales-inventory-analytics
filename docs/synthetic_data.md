# Procedencia y límites de los datos

El proyecto se construyó desde cero para un portafolio público. No usa exportaciones, credenciales, catálogos, nombres, capturas ni código de sistemas empresariales. No es una anonimización de datos reales.

## Algoritmo

- Se usan 15 identificadores de tienda y 20 identificadores de producto inventados.
- Se generan 84 días a partir del lunes 3 de agosto de 2026.
- Las ventas se muestrean con cuatro ensayos Bernoulli; la demanda cambia por tienda, SKU, fin de semana y un factor semanal.
- En S003 y S007 la demanda simulada se multiplica por 0,40 en las semanas 11 y 12.
- El stock se muestrea uniformemente entre 0 y 12 cuando hay visita. Para P005 se limita a 0–1 en las semanas 11 y 12.
- S015 no se visita en las semanas 11 y 12. S014 solo se visita el lunes en la semana 12.

Las reglas se aplican al generador; el análisis SQL trata los datos como observaciones y no consulta las reglas para calcular las métricas.

## Límites

La simulación no calibra distribuciones de una empresa, no reproduce una operación real y no acredita generalización estadística. Ventas e inventario se simulan por separado: no estimar ventas perdidas, causalidad ni recomendaciones de compra cuantificadas con este conjunto.

Los porcentajes, volúmenes y hallazgos deben citarse siempre como resultados de una simulación. Un caso sintético demuestra implementación y razonamiento metodológico; la validación con datos reales requeriría autorización y un proceso independiente.
