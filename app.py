from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
from datetime import datetime
import gspread
from google.oauth2.service_account import Credentials
import os
import json
import re

app = Flask(__name__)

# ─── Google Sheets setup ───────────────────────────────────────────────────────
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

def get_sheet():
    creds_json = os.environ.get("GOOGLE_CREDENTIALS")
    creds_dict = json.loads(creds_json)
    creds = Credentials.from_service_account_info(creds_dict, scopes=SCOPES)
    client = gspread.authorize(creds)
    sheet_id = os.environ.get("SHEET_ID")
    return client.open_by_key(sheet_id)

CATEGORIAS_GASTO = {
    "alimentacion_casa": ["mercado", "casa", "supermercado", "alimentacion casa"],
    "alimentacion_calle": ["restaurante", "calle", "domicilio", "almuerzo", "comida"],
    "ocio": ["ocio", "entretenimiento", "cine", "bar", "fiesta", "salida"],
    "servicios": ["servicios", "luz", "agua", "gas", "internet", "telefono", "arriendo"],
    "gastos_personales": ["personal", "ropa", "salud", "farmacia", "gym", "barberia"],
    "proveedores": ["proveedor", "proveedores", "insumos", "materia"],
}

def detectar_categoria(texto):
    texto = texto.lower()
    for categoria, palabras in CATEGORIAS_GASTO.items():
        for palabra in palabras:
            if palabra in texto:
                return categoria
    return "otros"

def parsear_monto(texto):
    """Acepta: 50000, 50k, 50.000, $50000"""
    texto = texto.replace("$", "").replace(".", "").replace(",", "").strip()
    if texto.endswith("k") or texto.endswith("K"):
        return int(float(texto[:-1]) * 1000)
    return int(texto)

def get_or_create_hoja_mes(spreadsheet):
    mes = datetime.now().strftime("%Y-%m")
    try:
        return spreadsheet.worksheet(mes)
    except gspread.WorksheetNotFound:
        hoja = spreadsheet.add_worksheet(title=mes, rows=500, cols=6)
        hoja.append_row(["Fecha", "Tipo", "Categoría", "Descripción", "Monto", "Hora"])
        return hoja

def registrar_movimiento(tipo, monto, descripcion, categoria=None):
    ss = get_sheet()
    hoja = get_or_create_hoja_mes(ss)
    ahora = datetime.now()
    if not categoria:
        categoria = detectar_categoria(descripcion)
    hoja.append_row([
        ahora.strftime("%d/%m/%Y"),
        tipo.upper(),
        categoria,
        descripcion,
        monto,
        ahora.strftime("%H:%M")
    ])
    return categoria

def generar_balance():
    ss = get_sheet()
    mes = datetime.now().strftime("%Y-%m")
    try:
        hoja = ss.worksheet(mes)
    except gspread.WorksheetNotFound:
        return "No hay registros este mes todavía."

    registros = hoja.get_all_records()
    if not registros:
        return "No hay registros este mes todavía."

    ingresos_total = 0
    gastos_total = 0
    categorias = {}

    for r in registros:
        monto = int(r.get("Monto", 0))
        tipo = r.get("Tipo", "").upper()
        cat = r.get("Categoría", "otros")

        if tipo == "INGRESO":
            ingresos_total += monto
        elif tipo == "GASTO":
            gastos_total += monto
            categorias[cat] = categorias.get(cat, 0) + monto

    balance = ingresos_total - gastos_total
    emoji_balance = "✅" if balance >= 0 else "🔴"

    lineas = [f"📊 *Balance {datetime.now().strftime('%B %Y')}*\n"]
    lineas.append(f"💰 Ingresos: ${ingresos_total:,.0f}")
    lineas.append(f"💸 Gastos:   ${gastos_total:,.0f}")
    lineas.append(f"{emoji_balance} Balance:  ${balance:,.0f}\n")

    if categorias:
        lineas.append("*Gastos por categoría:*")
        for cat, val in sorted(categorias.items(), key=lambda x: -x[1]):
            pct = (val / gastos_total * 100) if gastos_total else 0
            lineas.append(f"  • {cat}: ${val:,.0f} ({pct:.0f}%)")

    return "\n".join(lineas)

def procesar_mensaje(msg):
    msg = msg.strip()
    lower = msg.lower()

    # ── /balance ──────────────────────────────────────────────────────────────
    if lower.startswith("/balance") or lower == "balance":
        return generar_balance()

    # ── /gasto <monto> <descripcion> ─────────────────────────────────────────
    m = re.match(r"^/gasto\s+([\d\.,kK\$]+)\s+(.+)$", msg, re.IGNORECASE)
    if m:
        try:
            monto = parsear_monto(m.group(1))
            desc = m.group(2)
            cat = registrar_movimiento("GASTO", monto, desc)
            return f"✅ Gasto registrado\n💸 ${monto:,.0f} — {desc}\n📂 Categoría: {cat}"
        except Exception as e:
            return f"❌ Error al registrar: {e}"

    # ── /ingreso <monto> <descripcion> ───────────────────────────────────────
    m = re.match(r"^/ingreso\s+([\d\.,kK\$]+)\s+(.+)$", msg, re.IGNORECASE)
    if m:
        try:
            monto = parsear_monto(m.group(1))
            desc = m.group(2)
            registrar_movimiento("INGRESO", monto, desc)
            return f"✅ Ingreso registrado\n💰 ${monto:,.0f} — {desc}"
        except Exception as e:
            return f"❌ Error al registrar: {e}"

    # ── /ayuda ────────────────────────────────────────────────────────────────
    if lower.startswith("/ayuda") or lower == "ayuda":
        return (
            "🤖 *Bot Finanzas — Comandos*\n\n"
            "*/gasto 50000 mercado*\n  Registra un gasto\n\n"
            "*/ingreso 2000000 ventas club pimienta*\n  Registra un ingreso\n\n"
            "*/balance*\n  Ver resumen del mes actual\n\n"
            "💡 Puedes usar _50k_ en lugar de _50000_\n"
            "📂 Categorías auto-detectadas:\n"
            "  mercado, restaurante, ocio, servicios,\n  personal, proveedores"
        )

    return (
        "No entendí ese comando 🤔\n"
        "Escribe */ayuda* para ver los comandos disponibles."
    )

@app.route("/whatsapp", methods=["POST"])
def whatsapp():
    incoming = request.form.get("Body", "")
    respuesta = procesar_mensaje(incoming)
    resp = MessagingResponse()
    resp.message(respuesta)
    return str(resp)

@app.route("/")
def index():
    return "Bot Finanzas activo ✅"

if __name__ == "__main__":
    app.run(debug=True)
