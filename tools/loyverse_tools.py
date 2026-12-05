import os
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Literal
import requests
from dotenv import load_dotenv
from langchain_core.tools import tool

load_dotenv()

LOYVERSE_BASE_URL = "https://api.loyverse.com/v1.0"
TZ_COLOMBIA = timezone(timedelta(hours=-5))


def _headers_loyverse() -> dict:
    token = os.getenv("LOYVERSE_API_TOKEN")
    if not token:
        raise ValueError("Falta LOYVERSE_API_TOKEN en el archivo .env.")
    return {"Authorization": f"Bearer {token}"}


def _get_paginado(endpoint: str, key: str, params: dict | None = None, max_paginas: int = 10) -> list:
    """Consulta endpoints paginados de Loyverse POS v1.0."""
    url = f"{LOYVERSE_BASE_URL}/{endpoint}"
    headers = _headers_loyverse()
    query = dict(params or {})
    query.setdefault("limit", 250)

    registros = []
    for _ in range(max_paginas):
        resp = requests.get(url, headers=headers, params=query, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        registros.extend(data.get(key, []))
        cursor = data.get("cursor")
        if not cursor:
            break
        query["cursor"] = cursor

    return registros


def _rango_fechas_utc(periodo: str) -> tuple[str, str, str]:
    """Calcula inicio y fin en UTC según hora local de Colombia (UTC-5)."""
    ahora_col = datetime.now(TZ_COLOMBIA)
    inicio_hoy = ahora_col.replace(hour=0, minute=0, second=0, microsecond=0)

    if periodo == "ayer":
        inicio = inicio_hoy - timedelta(days=1)
        fin = inicio_hoy - timedelta(microseconds=1)
        etiqueta = f"ayer ({inicio.strftime('%Y-%m-%d')})"
    elif periodo == "hoy":
        inicio = inicio_hoy
        fin = ahora_col
        etiqueta = f"hoy ({inicio.strftime('%Y-%m-%d')})"
    elif periodo == "semana":
        inicio = inicio_hoy - timedelta(days=7)
        fin = ahora_col
        etiqueta = f"últimos 7 días ({inicio.strftime('%Y-%m-%d')} a {fin.strftime('%Y-%m-%d')})"
    else:  # mes
        inicio = inicio_hoy - timedelta(days=30)
        fin = ahora_col
        etiqueta = f"últimos 30 días ({inicio.strftime('%Y-%m-%d')} a {fin.strftime('%Y-%m-%d')})"

    min_utc = inicio.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    max_utc = fin.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.999Z")
    return min_utc, max_utc, etiqueta


def _obtener_recibos_validos(periodo: str) -> tuple[list, str]:
    min_utc, max_utc, etiqueta = _rango_fechas_utc(periodo)
    recibos = _get_paginado(
        "receipts",
        "receipts",
        params={"created_at_min": min_utc, "created_at_max": max_utc},
    )
    validos = [
        r for r in recibos
        if r.get("receipt_type") == "SALE" and not r.get("cancelled_at")
    ]
    return validos, etiqueta


def _catalogo_variantes() -> dict:
    """Mapea variant_id -> nombre completo del producto."""
    items = _get_paginado("items", "items")
    mapa = {}
    for item in items:
        nombre_base = item.get("item_name", "Sin nombre")
        for var in item.get("variants", []):
            vid = var.get("variant_id")
            opt = var.get("option1_value")
            nombre = f"{nombre_base} ({opt})" if opt else nombre_base
            mapa[vid] = {
                "nombre": nombre,
                "precio": var.get("default_price", 0),
                "track_stock": item.get("track_stock", False),
            }
    return mapa


@tool
def consultar_loyverse_pos(
    consulta_tipo: Literal[
        "resumen_ventas",
        "top_vendidos",
        "menos_vendidos",
        "bajo_inventario",
    ],
    periodo: Literal["hoy", "ayer", "semana", "mes"] = "ayer",
    limite: int = 5,
) -> str:
    """Consulta datos operativos en tiempo real de la heladería Kremmo Ice Cream
    desde la API de Loyverse POS.

    Parámetros:
    - consulta_tipo:
        * 'resumen_ventas': total vendido, número de recibos, ticket promedio y métodos de pago.
        * 'top_vendidos': ranking de los productos más vendidos (unidades e ingresos).
        * 'menos_vendidos': productos con menor rotación o cero ventas en el periodo.
        * 'bajo_inventario': productos con menor existencia física en inventario.
    - periodo: 'hoy', 'ayer', 'semana' (7 días) o 'mes' (30 días).
    - limite: cantidad de productos a listar en rankings (por defecto 5).
    """
    try:
        if consulta_tipo == "resumen_ventas":
            recibos, etiqueta = _obtener_recibos_validos(periodo)
            if not recibos:
                return f"Fuente: API Loyverse POS (/receipts) | No se registraron ventas en {etiqueta}."

            total_ventas = sum(float(r.get("total_money", 0)) for r in recibos)
            num_tickets = len(recibos)
            ticket_promedio = total_ventas / num_tickets if num_tickets else 0

            pagos = defaultdict(float)
            for r in recibos:
                for p in r.get("payments", []):
                    pagos[p.get("name", "Otro")] += float(p.get("money_amount", 0))

            detalle_pagos = ", ".join(
                f"{metodo}: ${monto:,.0f}" for metodo, monto in sorted(pagos.items(), key=lambda x: -x[1])
            )
            return (
                f"Fuente: API Loyverse POS (/receipts) — Periodo: {etiqueta}\n"
                f"- Total vendido: ${total_ventas:,.0f} COP\n"
                f"- Cantidad de ventas (recibos): {num_tickets}\n"
                f"- Ticket promedio: ${ticket_promedio:,.0f} COP\n"
                f"- Desglose por método de pago: {detalle_pagos or 'Sin detalle'}"
            )

        elif consulta_tipo == "top_vendidos":
            recibos, etiqueta = _obtener_recibos_validos(periodo)
            if not recibos:
                return f"Fuente: API Loyverse POS (/receipts) | No hay ventas registradas en {etiqueta}."

            conteo = defaultdict(lambda: {"unidades": 0.0, "ingresos": 0.0})
            for r in recibos:
                for line in r.get("line_items", []):
                    nombre = line.get("item_name", "Producto")
                    var_name = line.get("variant_name")
                    etiqueta_prod = f"{nombre} ({var_name})" if var_name else nombre
                    conteo[etiqueta_prod]["unidades"] += float(line.get("quantity", 0))
                    conteo[etiqueta_prod]["ingresos"] += float(line.get("total_money", 0))

            ranking = sorted(conteo.items(), key=lambda x: (-x[1]["unidades"], -x[1]["ingresos"]))[:limite]
            lineas = [f"Fuente: API Loyverse POS (/receipts) — Top {len(ranking)} más vendidos ({etiqueta}):"]
            for i, (prod, datos) in enumerate(ranking, 1):
                lineas.append(
                    f"  {i}. {prod}: {datos['unidades']:.0f} unidades | Ingresos: ${datos['ingresos']:,.0f} COP"
                )
            return "\n".join(lineas)

        elif consulta_tipo == "menos_vendidos":
            recibos, etiqueta = _obtener_recibos_validos(periodo)
            catalogo = _catalogo_variantes()

            ventas_por_variante = defaultdict(float)
            ventas_por_nombre = defaultdict(float)
            for r in recibos:
                for line in r.get("line_items", []):
                    vid = line.get("variant_id")
                    qty = float(line.get("quantity", 0))
                    if vid:
                        ventas_por_variante[vid] += qty
                    ventas_por_nombre[line.get("item_name", "Producto")] += qty

            if catalogo:
                lista_productos = [
                    (info["nombre"], ventas_por_variante.get(vid, 0.0))
                    for vid, info in catalogo.items()
                ]
            else:
                lista_productos = list(ventas_por_nombre.items())

            if not lista_productos:
                return f"Fuente: API Loyverse POS (/items, /receipts) | No hay productos registrados."

            menos = sorted(lista_productos, key=lambda x: (x[1], x[0]))[:limite]
            lineas = [f"Fuente: API Loyverse POS (/items + /receipts) — Productos menos vendidos ({etiqueta}):"]
            for i, (prod, unidades) in enumerate(menos, 1):
                lineas.append(f"  {i}. {prod}: {unidades:.0f} unidades vendidas")
            return "\n".join(lineas)

        elif consulta_tipo == "bajo_inventario":
            catalogo = _catalogo_variantes()
            niveles = _get_paginado("inventory", "inventory_levels")

            if not niveles:
                return "Fuente: API Loyverse POS (/inventory) | No hay registros de inventario configurados."

            stock_por_variante = defaultdict(float)
            for niv in niveles:
                vid = niv.get("variant_id")
                stock_por_variante[vid] += float(niv.get("in_stock", 0))

            items_stock = []
            for vid, stock in stock_por_variante.items():
                info = catalogo.get(vid)
                if info:
                    items_stock.append((info["nombre"], stock))

            items_stock.sort(key=lambda x: (x[1], x[0]))
            seleccion = items_stock[:limite]
            lineas = [f"Fuente: API Loyverse POS (/inventory + /items) — Top {len(seleccion)} productos con menor existencia:"]
            for i, (prod, stock) in enumerate(seleccion, 1):
                lineas.append(f"  {i}. {prod}: {stock:g} unidades disponibles")
            return "\n".join(lineas)

        return "Tipo de consulta no soportado."
    except requests.HTTPError as e:
        if e.response is not None:
            return f"Error HTTP al consultar Loyverse POS ({e.response.status_code}): {e.response.text[:200]}"
        return f"Error HTTP al consultar Loyverse POS: {str(e)}"

    
    except Exception as e:
        return f"Error al consultar Loyverse POS: {str(e)}"