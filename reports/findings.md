# Retail Insights — resultados de la simulación

**Datos 100% sintéticos. No representan a una empresa ni acreditan impacto comercial real.**

Semilla: 2026. Período: 2026-08-03 a 2026-10-25.
Comparación: semana 2026-10-19–2026-10-25 frente a la semana anterior completa.

## Qué muestran los datos generados

- Ventas: **2,168 unidades**, frente a 2,159; variación **0.4%**.
- Cobertura de inventario: **280/300 pares tienda–SKU (93.3%)**.
- Disponibilidad observada: **257/280 (91.8%)** entre los pares observados. No mide presencia física en anaquel.
- Inventario bajo (0–1 unidades): **44 pares observados**.
- Observaciones con antigüedad superior a 3 días al domingo: **20**.

## Investigación propuesta dentro del caso

| Tienda ficticia | Unidades actuales | Semana anterior | Cambio en unidades |
| --- | ---: | ---: | ---: |
| Punto 14 | 222 | 250 | -28 |
| Punto 11 | 118 | 136 | -18 |
| Punto 15 | 88 | 104 | -16 |

1. Revisar estas caídas antes de generalizar el comportamiento de toda la red. El generador introduce un cambio de demanda en dos tiendas durante las últimas dos semanas; esta intención de simulación está documentada y no constituye una causa descubierta en datos reales.
2. Programar una nueva observación para **Punto 15**. La ausencia de visita es falta de información, no inventario cero. Tampoco se arrastra el inventario de semanas anteriores.
3. Revisar los 44 pares de inventario bajo y la frescura de la evidencia antes de decidir una reposición. El inventario y las ventas se simulan por separado: este caso no estima venta perdida, causalidad, reposición óptima ni balances físicos.

## Reproducibilidad y límites

Ejecutar `python src/retail_insights.py build` para regenerar datos, base SQLite y reportes. La misma semilla reproduce los CSV en el entorno probado. `data/generated/manifest.json` conserva hashes SHA-256.

La cobertura usa el surtido completo ficticio de 15 tiendas × 20 SKU. El denominador de disponibilidad incluye observaciones antiguas dentro de la semana; por eso se muestra su antigüedad por separado. Los patrones simulados no prueban desempeño predictivo o validez externa.
