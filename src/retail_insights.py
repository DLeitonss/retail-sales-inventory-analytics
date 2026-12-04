"""Synthetic retail case. Python standard library only; no enterprise inputs."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import sqlite3
import tempfile
from datetime import date, timedelta
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START = date(2026, 8, 3)  # Monday; 12 complete Monday-Sunday weeks.
SEED = 2026
WEEKS = 12


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def generate(output: Path, seed: int = SEED) -> dict:
    """Generate independent fictional stores, products and observations."""
    rng = random.Random(seed)
    stores = [dict(store_id=f'S{i:03}', store_name=f'Punto {i:02}',
                   region=f'Zona {chr(65 + (i-1)//3)}') for i in range(1, 16)]
    products = [dict(sku=f'P{i:03}', product_name=f'Equipo {i:02}',
                     category='Telefonía' if i <= 12 else 'Tablets') for i in range(1, 21)]
    sales, inventory = [], []
    for day in range(WEEKS * 7):
        current = START + timedelta(days=day)
        week = day // 7
        for si, store in enumerate(stores, 1):
            for pi, product in enumerate(products, 1):
                demand = (0.35 + (si % 5) * 0.19 + (pi % 4) * 0.13)
                demand *= 1.25 if current.weekday() >= 5 else 1
                demand *= 1 + week * 0.012
                # Deliberately planted scenarios, never business findings.
                if si in (3, 7) and week >= 10:
                    demand *= 0.40
                units = sum(rng.random() < min(demand / 4, 0.95) for _ in range(4))
                sales.append(dict(sale_date=current.isoformat(), store_id=store['store_id'],
                                  sku=product['sku'], units=units))
                visit = current.weekday() in (0, 2, 4)
                if si == 15 and week >= 10:
                    visit = False
                if si == 14 and week == 11:
                    visit = current.weekday() == 0
                if visit:
                    stock = rng.randint(0, 12)
                    if pi == 5 and week >= 10:
                        stock = rng.randint(0, 1)
                    inventory.append(dict(observed_date=current.isoformat(), store_id=store['store_id'],
                                          sku=product['sku'], stock_units=stock))
    tables = {'stores': stores, 'products': products, 'sales': sales, 'inventory': inventory}
    for name, rows in tables.items():
        write_csv(output / f'{name}.csv', list(rows[0]), rows)
    metadata = dict(synthetic=True, seed=seed, start_date=START.isoformat(),
                    end_date=(START+timedelta(days=WEEKS*7-1)).isoformat(),
                    weeks=WEEKS, rows={k: len(v) for k, v in tables.items()},
                    sha256={name: hashlib.sha256((output/f'{name}.csv').read_bytes()).hexdigest()
                            for name in tables})
    (output / 'manifest.json').write_text(json.dumps(metadata, indent=2)+'\n', encoding='utf-8')
    return metadata


SCHEMA = '''
CREATE TABLE stores(store_id TEXT PRIMARY KEY, store_name TEXT NOT NULL, region TEXT NOT NULL);
CREATE TABLE products(sku TEXT PRIMARY KEY, product_name TEXT NOT NULL, category TEXT NOT NULL);
CREATE TABLE sales(sale_date TEXT NOT NULL, store_id TEXT NOT NULL REFERENCES stores,
 sku TEXT NOT NULL REFERENCES products, units INTEGER NOT NULL CHECK(typeof(units)='integer' AND units>=0),
 PRIMARY KEY(sale_date,store_id,sku));
CREATE TABLE inventory(observed_date TEXT NOT NULL, store_id TEXT NOT NULL REFERENCES stores,
 sku TEXT NOT NULL REFERENCES products, stock_units INTEGER NOT NULL CHECK(typeof(stock_units)='integer' AND stock_units>=0),
 PRIMARY KEY(observed_date,store_id,sku));
'''
FIELDS = {
 'stores': ['store_id', 'store_name', 'region'],
 'products': ['sku', 'product_name', 'category'],
 'sales': ['sale_date', 'store_id', 'sku', 'units'],
 'inventory': ['observed_date', 'store_id', 'sku', 'stock_units'],
}


def load_database(folder: Path, database: Path) -> dict:
    """Validate all inputs and replace the known output only after success."""
    database.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=database.parent) as temp:
        candidate = Path(temp)/'candidate.sqlite'
        connection = sqlite3.connect(candidate)
        try:
            connection.execute('PRAGMA foreign_keys=ON')
            connection.executescript(SCHEMA)
            for table, fields in FIELDS.items():
                with (folder/f'{table}.csv').open(newline='', encoding='utf-8') as handle:
                    reader = csv.DictReader(handle)
                    if reader.fieldnames != fields:
                        raise ValueError(f'{table}: unexpected columns')
                    rows = []
                    for row in reader:
                        if set(row) != set(fields) or any(v is None or v == '' for v in row.values()):
                            raise ValueError(f'{table}: missing or extra fields')
                        if table in ('sales', 'inventory'):
                            day_field = 'sale_date' if table == 'sales' else 'observed_date'
                            parsed = date.fromisoformat(row[day_field])
                            if row[day_field] != parsed.isoformat():
                                raise ValueError('Dates must use YYYY-MM-DD')
                            quantity = 'units' if table == 'sales' else 'stock_units'
                            row[quantity] = int(row[quantity])
                        rows.append(tuple(row[f] for f in fields))
                    if not rows:
                        raise ValueError(f'{table}: empty input')
                    placeholders = ','.join('?' for _ in fields)
                    connection.executemany(f'INSERT INTO {table} VALUES ({placeholders})', rows)
            # This case requires every store-product-day combination, including zeros.
            first, last, days = connection.execute(
                'SELECT MIN(sale_date),MAX(sale_date),COUNT(DISTINCT sale_date) FROM sales').fetchone()
            span = (date.fromisoformat(last)-date.fromisoformat(first)).days+1
            if date.fromisoformat(first).weekday()!=0 or span % 7 or span!=days:
                raise ValueError('Sales must span complete consecutive Monday-Sunday weeks')
            expected = days*connection.execute('SELECT COUNT(*) FROM stores').fetchone()[0]
            expected *= connection.execute('SELECT COUNT(*) FROM products').fetchone()[0]
            received = connection.execute('SELECT COUNT(*) FROM sales').fetchone()[0]
            if received != expected:
                raise ValueError('Missing store-product-day sales rows; unknown is not zero')
            outside = connection.execute(
                'SELECT COUNT(*) FROM inventory WHERE observed_date < ? OR observed_date > ?', (first,last)).fetchone()[0]
            if outside:
                raise ValueError('Inventory date outside sales window')
            connection.executescript((ROOT/'sql/metrics.sql').read_text(encoding='utf-8'))
            source_units = connection.execute('SELECT SUM(units) FROM sales').fetchone()[0]
            weekly_units = connection.execute('SELECT SUM(units) FROM store_weekly').fetchone()[0]
            if source_units != weekly_units:
                raise ValueError('Sales totals do not reconcile')
            counts = {table: connection.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
                      for table in FIELDS}
            quality = dict(status='passed', synthetic=True, rows=counts, sales_units=source_units,
                           reconciled_weekly_units=weekly_units, first_date=first, last_date=last,
                           checks=['schemas', 'required_fields', 'primary_keys', 'foreign_keys',
                                   'nonnegative_integer_quantities', 'complete_sales_grid',
                                   'complete_weeks', 'inventory_date_range', 'sales_reconciliation'])
            connection.commit()
        finally:
            connection.close()
        candidate.replace(database)
    return quality


def percent(value: float | None) -> str:
    return 'Sin dato' if value is None else f'{value*100:.1f}%'


def analyze(database: Path, report_dir: Path, quality: dict, metadata: dict) -> dict:
    connection = sqlite3.connect(database)
    connection.row_factory = sqlite3.Row
    try:
        rows = [dict(r) for r in connection.execute('SELECT * FROM store_weekly ORDER BY week_start,store_id')]
        detail = [dict(r) for r in connection.execute('SELECT * FROM weekly_detail ORDER BY week_start,store_id,sku')]
    finally:
        connection.close()
    report_dir.mkdir(parents=True, exist_ok=True)
    latest = max(r['week_start'] for r in rows)
    current = [r for r in rows if r['week_start']==latest]
    expected = sum(r['expected_pairs'] for r in current)
    observed = sum(r['observed_pairs'] for r in current)
    available = sum(r['available_pairs'] for r in current)
    units = sum(r['units'] for r in current)
    previous = sum(r['previous_units'] or 0 for r in current)
    summary = dict(synthetic=True, seed=metadata['seed'], week_start=latest,
                   week_end=(date.fromisoformat(latest)+timedelta(days=6)).isoformat(),
                   units=units, previous_units=previous,
                   growth=(units/previous-1) if previous else None,
                   expected_pairs=expected, observed_pairs=observed,
                   coverage=observed/expected,
                   observed_availability=available/observed if observed else None,
                   low_stock_pairs=sum(r['low_stock_pairs'] for r in current),
                   stale_pairs=sum(r['stale_pairs'] for r in current))
    write_csv(report_dir/'store_weekly.csv', list(rows[0]), rows)
    write_csv(report_dir/'weekly_detail.csv', list(detail[0]), detail)
    (report_dir/'quality.json').write_text(json.dumps(quality, indent=2)+'\n', encoding='utf-8')
    (report_dir/'summary.json').write_text(json.dumps(summary, indent=2)+'\n', encoding='utf-8')
    declines = sorted(current, key=lambda r: r['gap_units'])[:3]
    missing = [r['store_name'] for r in current if r['observed_pairs']==0]
    findings = f'''# Retail Insights — resultados de la simulación

**Datos 100% sintéticos. No representan a una empresa ni acreditan impacto comercial real.**

Semilla: {metadata['seed']}. Período: {metadata['start_date']} a {metadata['end_date']}.
Comparación: semana {summary['week_start']}–{summary['week_end']} frente a la semana anterior completa.

## Qué muestran los datos generados

- Ventas: **{units:,} unidades**, frente a {previous:,}; variación **{percent(summary['growth'])}**.
- Cobertura de inventario: **{observed}/{expected} pares tienda–SKU ({percent(summary['coverage'])})**.
- Disponibilidad observada: **{available}/{observed} ({percent(summary['observed_availability'])})** entre los pares observados. No mide presencia física en anaquel.
- Inventario bajo (0–1 unidades): **{summary['low_stock_pairs']} pares observados**.
- Observaciones con antigüedad superior a 3 días al domingo: **{summary['stale_pairs']}**.

## Investigación propuesta dentro del caso

| Tienda ficticia | Unidades actuales | Semana anterior | Cambio en unidades |
| --- | ---: | ---: | ---: |
'''
    for row in declines:
        findings += f"| {row['store_name']} | {row['units']} | {row['previous_units']} | {row['gap_units']:+} |\n"
    findings += f'''
1. Revisar estas caídas antes de generalizar el comportamiento de toda la red. El generador introduce un cambio de demanda en dos tiendas durante las últimas dos semanas; esta intención de simulación está documentada y no constituye una causa descubierta en datos reales.
2. Programar una nueva observación para **{', '.join(missing) or 'las tiendas sin datos'}**. La ausencia de visita es falta de información, no inventario cero. Tampoco se arrastra el inventario de semanas anteriores.
3. Revisar los {summary['low_stock_pairs']} pares de inventario bajo y la frescura de la evidencia antes de decidir una reposición. El inventario y las ventas se simulan por separado: este caso no estima venta perdida, causalidad, reposición óptima ni balances físicos.

## Reproducibilidad y límites

Ejecutar `python src/retail_insights.py build` para regenerar datos, base SQLite y reportes. La misma semilla reproduce los CSV en el entorno probado. `data/generated/manifest.json` conserva hashes SHA-256.

La cobertura usa el surtido completo ficticio de 15 tiendas × 20 SKU. El denominador de disponibilidad incluye observaciones antiguas dentro de la semana; por eso se muestra su antigüedad por separado. Los patrones simulados no prueban desempeño predictivo o validez externa.
'''
    (report_dir/'findings.md').write_text(findings, encoding='utf-8')
    template = (ROOT/'src/dashboard.html').read_text(encoding='utf-8')
    payload = json.dumps(dict(rows=rows, summary=summary), ensure_ascii=False).replace('<', '\\u003c')
    (report_dir/'dashboard.html').write_text(template.replace('__PAYLOAD__',payload), encoding='utf-8')
    return summary


def build(seed: int = SEED) -> dict:
    folder = ROOT/'data/generated'
    metadata = generate(folder, seed)
    quality = load_database(folder, folder/'retail.sqlite')
    return analyze(folder/'retail.sqlite', ROOT/'reports', quality, metadata)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['build'])
    parser.add_argument('--seed', type=int, default=SEED)
    args = parser.parse_args()
    print(json.dumps(build(args.seed), ensure_ascii=False, indent=2))


if __name__=='__main__':
    main()
