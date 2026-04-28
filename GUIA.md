# 🤖 Bot Finanzas WhatsApp — Guía de instalación

## Qué hace este bot
Registra tus ingresos y gastos por WhatsApp y los guarda en Google Sheets.
A fin de mes escribe `/balance` y ves tu resumen completo.

---

## Comandos del bot
| Comando | Ejemplo | Qué hace |
|---|---|---|
| `/gasto <monto> <desc>` | `/gasto 50000 mercado` | Registra un gasto |
| `/ingreso <monto> <desc>` | `/ingreso 2000000 ventas` | Registra un ingreso |
| `/balance` | `/balance` | Muestra el resumen del mes |
| `/ayuda` | `/ayuda` | Lista todos los comandos |

💡 Puedes escribir `50k` en lugar de `50000`

---

## Paso 1 — Google Sheets y credenciales

1. Ve a [console.cloud.google.com](https://console.cloud.google.com)
2. Crea un proyecto nuevo (ej: "bot-finanzas")
3. Activa la API **Google Sheets** y **Google Drive**
4. Ve a **Credenciales → Crear credencial → Cuenta de servicio**
5. Descarga el archivo JSON de credenciales
6. Crea un Google Sheet en blanco y copia su **ID** de la URL:
   `https://docs.google.com/spreadsheets/d/ESTE_ES_EL_ID/edit`
7. Comparte el Sheet con el email de tu cuenta de servicio (termina en `@...gserviceaccount.com`) con permisos de **editor**

---

## Paso 2 — Subir el código a GitHub

1. Crea una cuenta en [github.com](https://github.com) si no tienes
2. Crea un repositorio nuevo llamado `bot-finanzas`
3. Sube los 3 archivos: `app.py`, `requirements.txt`, `render.yaml`

---

## Paso 3 — Deploy en Render (gratis)

1. Ve a [render.com](https://render.com) y crea cuenta
2. **New → Web Service → conecta tu repo de GitHub**
3. Render detecta automáticamente el `render.yaml`
4. En **Environment Variables** agrega:
   - `GOOGLE_CREDENTIALS` → pega el contenido **completo** del JSON de credenciales
   - `SHEET_ID` → el ID de tu Google Sheet
5. Haz deploy. Render te dará una URL como: `https://bot-finanzas.onrender.com`

---

## Paso 4 — Configurar Twilio + WhatsApp

1. Crea cuenta en [twilio.com](https://twilio.com)
2. Ve a **Messaging → Try it out → Send a WhatsApp message**
3. Sigue las instrucciones para activar el Sandbox (envías un mensaje al número de Twilio)
4. En **Sandbox Settings**, pon tu URL de Render en el campo **"When a message comes in"**:
   `https://bot-finanzas.onrender.com/whatsapp`
5. Método: **HTTP POST**

---

## Paso 5 — ¡Listo! Prueba el bot

Desde WhatsApp, envía al número de Twilio:
```
/gasto 15000 almuerzo
/ingreso 500000 ventas semana
/balance
```

---

## Estructura del Google Sheet

Cada mes se crea una hoja nueva automáticamente con el formato `YYYY-MM`.
Columnas: `Fecha | Tipo | Categoría | Descripción | Monto | Hora`

### Categorías auto-detectadas
- `alimentacion_casa` → mercado, supermercado, casa
- `alimentacion_calle` → restaurante, domicilio, almuerzo
- `ocio` → cine, bar, entretenimiento
- `servicios` → luz, agua, internet, arriendo
- `gastos_personales` → ropa, salud, gym, barbería
- `proveedores` → proveedor, insumos, materia prima

---

## ¿Dudas?
Si algo no funciona, comparte el error y lo resolvemos juntos.
