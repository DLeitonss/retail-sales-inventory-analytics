# Retail Insights

**Análisis reproducible de ventas e inventario con Python y SQL.**

Un caso de portafolio para decidir dónde investigar caídas de ventas, inventario bajo y falta de observación.

> **Datos 100% sintéticos, generados desde cero.** Las tiendas, productos, cantidades y patrones son ficticios. No se utilizaron datos ni código de proyectos empresariales. Los resultados ilustran una metodología y no acreditan impacto real.

## Ver el resultado

- [Hallazgos medidos y límites](reports/findings.md).
- [Tabla semanal por tienda](reports/store_weekly.csv).
- [Reporte de calidad](reports/quality.json).
- [Notebook del caso](notebooks/retail_analysis.ipynb).
- Dashboard interactivo: descargar o clonar y abrir `reports/dashboard.html` en el navegador. GitHub muestra el código HTML; no ejecuta el dashboard en la vista de archivos.

## La pregunta de negocio

¿Qué tiendas y productos requieren atención por caída de ventas o inventario observado bajo? Antes de recomendar una intervención hay que separar tres situaciones: ventas menores, existencias bajas y ausencia de una visita que permita conocer el inventario.

La audiencia del caso es una persona encargada de operaciones comerciales. Las acciones propuestas son investigar cambios, revisar los SKU señalados y actualizar observaciones antiguas o faltantes. No se calcula reposición óptima ni venta perdida.

## Ejecutar en menos de un minuto

Requiere **Python 3.11 o superior** con SQLite que soporte funciones de ventana. Se probó en Python 3.11.9. No necesita paquetes externos, cuenta, servidor, clave de API ni acceso a Internet.

```sh
python src/retail_insights.py build
python -m unittest discover -s tests -v
```

El primer comando genera cuatro CSV, un manifiesto con semilla y hashes, una base SQLite y los reportes. Después, abrir `reports/dashboard.html`. Los comandos funcionan desde la raíz del repositorio; el script resuelve sus rutas desde su propio archivo.

```sh
python src/retail_insights.py build --seed 2026
```

Cambiar la semilla produce otra simulación. Se conservan los mismos escenarios intencionales. La ejecución reemplaza únicamente los archivos generados del proyecto y no acepta archivos empresariales como entrada por la CLI.

## Datos y escenarios

| Elemento | Tamaño / período |
| --- | --- |
| Tiendas | 15 puntos ficticios en 5 zonas ficticias |
| Productos | 20 equipos ficticios de telefonía y tablets |
| Período | 3 de agosto a 25 de octubre de 2026; 12 semanas completas |
| Ventas diarias | 25.200 filas; incluye días con cero unidades |
| Inventario | Observaciones los lunes, miércoles y viernes, con excepciones deliberadas |
| Semilla predeterminada | 2026 |

El generador introduce un descenso de demanda en dos tiendas durante las últimas dos semanas, inventario de 0–1 unidades en un SKU, una tienda sin visitas durante dos semanas y otra con inventario antiguo al final del período. Son escenarios sembrados para evaluar la solución; no son descubrimientos acerca de una empresa.

Las ventas y las existencias se simulan por separado. No existe un balance físico de entradas, salidas y reposiciones; por tanto, no se puede atribuir causalidad entre stock y ventas.

## Método y decisiones

1. Generar datos deterministas con `random.Random(seed)` y registrar su procedencia.
2. Validar esquemas, campos requeridos, claves, fechas, cantidades y cobertura completa de ventas. Una fila de ventas faltante detiene la carga; no se convierte en cero.
3. Cargar en una base SQLite temporal. Reemplazar la salida válida solo si la nueva carga pasa los controles.
4. Calcular en SQL el último inventario **dentro de cada semana** con `ROW_NUMBER`. No arrastrar observaciones de semanas anteriores.
5. Agregar indicadores y reconciliar unidades desde ventas diarias hasta el nivel tienda–semana.
6. Construir el reporte y un dashboard sin conexiones externas. El filtro por tienda recalcula los cocientes con sus numeradores y denominadores; no promedia porcentajes de tiendas.

| Indicador | Definición |
| --- | --- |
| Ventas | Suma de unidades de la semana completa |
| Cambio en unidades | Ventas actuales menos ventas de la semana previa |
| Variación | Cambio / ventas previas; sin dato si la base es cero o no existe |
| Cobertura | Pares tienda–SKU observados dentro de la semana / surtido esperado |
| Disponibilidad observada | Pares con último inventario >0 / pares observados |
| Inventario bajo | Pares observados con 0 o 1 unidades |
| Observación antigua | Último registro con más de 3 días de antigüedad al domingo |

La disponibilidad observada no mide presencia física en anaquel. Incluye registros antiguos de la semana; se muestran por separado para que esa limitación sea visible. `NULL` representa desconocimiento; cero representa una cantidad observada de cero unidades. El universo esperado es el surtido completo ficticio de 15 × 20.

## Resultados de la ejecución predeterminada

Última semana: **2.168 unidades**, variación **+0,4%**, cobertura **280/300 (93,3%)**, disponibilidad observada **257/280 (91,8%)**, **44** pares con inventario bajo y **20** observaciones antiguas. Estos valores se refieren exclusivamente a la simulación con semilla 2026. El dashboard y `reports/summary.json` se regeneran al cambiarla.

## Validación

Siete pruebas cubren la diferencia entre inventario cero y ausente, selección del último registro, antigüedad al cierre semanal, ausencia de arrastre entre semanas, base de comparación cero, reproducibilidad de la semilla, reejecución sin duplicados, rechazo de ventas incompletas y conservación de una base válida ante una entrada inválida. Algunas pruebas verifican más de un comportamiento.

## Organización

| Ruta | Responsabilidad |
| --- | --- |
| `src/retail_insights.py` | Generador, carga validada y reportes |
| `sql/metrics.sql` | Vistas analíticas y definiciones de métricas |
| `src/dashboard.html` | Plantilla de visualización y filtro |
| `tests/` | Pruebas de comportamiento y datos |
| `notebooks/` | Narrativa y consultas del análisis |
| `docs/` | Diccionario y procedencia |
| `data/generated/` | CSV y SQLite reproducibles; no versionados |
| `reports/` | Resultados de muestra versionados |

## Próximas mejoras

- Modelo de Power BI con las mismas definiciones y reconciliación de totales.
- Historial por versión del generador y pruebas con otras semillas.
- Análisis por SKU y simulación de un surtido que cambie con el tiempo.

## Autoría y elaboración

Portafolio de [Diego / DLeitonss](https://github.com/DLeitonss). Caso construido con asistencia de IA; el código, supuestos, datos sintéticos y validaciones se incluyen para facilitar su revisión. La explicación profesional debe distinguir las decisiones comprendidas y revisadas personalmente del código generado con asistencia.
