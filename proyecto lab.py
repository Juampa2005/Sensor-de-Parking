
from machine import Pin, SPI
import utime
import framebuf
import network
import socket
import json

# ==================================================
# 1. CONFIGURACION WIFI
# ==================================================

SSID = "INFINITUM3E45_2.4_EXT"
PASSWORD = "DCT6R5fRc4"

wlan = network.WLAN(network.STA_IF)


def conectar_wifi():

    wlan.active(True)

    # Desconectar intentos anteriores
    if wlan.isconnected():
        wlan.disconnect()
        utime.sleep_ms(1000)

    print("Buscando redes WiFi...")

    redes = wlan.scan()

    for red in redes:
        nombre = red[0].decode()

        print(
            "Red:", nombre,
            "| Señal:", red[3],
            "| Seguridad:", red[4]
        )

    print("Conectando a:", SSID)

    wlan.connect(SSID, PASSWORD)

    intentos = 0

    while not wlan.isconnected():

        estado = wlan.status()

        print(
            "Intento:", intentos,
            "| Estado:", estado
        )

        # Errores de conexión
        if estado < 0:
            print("Error de conexion:", estado)

            wlan.disconnect()
            utime.sleep_ms(2000)

            intentos += 1

            if intentos >= 3:
                raise RuntimeError(
                    "No se pudo conectar. Revisa WiFi."
                )

            wlan.connect(SSID, PASSWORD)

        else:
            utime.sleep_ms(1000)

        intentos += 1

        if intentos >= 30:
            raise RuntimeError(
                "Tiempo agotado al conectar WiFi"
            )

    print("¡WIFI CONECTADO!")

    print("Configuracion de red:")
    print(wlan.ifconfig())

    return wlan.ifconfig()[0]


# ==================================================
# 2. CONFIGURACION DE PINES
# ==================================================

# Sensor HC-SR04
trigger = Pin(27, Pin.OUT)
echo = Pin(26, Pin.IN)

# LEDs
led_verde = Pin(16, Pin.OUT)
led_rojo = Pin(17, Pin.OUT)

# Pantalla ST7735
spi = SPI(
    0,
    baudrate=20000000,
    polarity=0,
    phase=0,
    sck=Pin(18),
    mosi=Pin(19)
)

cs = Pin(21, Pin.OUT)
dc = Pin(22, Pin.OUT)
rst = Pin(28, Pin.OUT)

cs.value(1)
dc.value(1)


# ==================================================
# 3. COLORES RGB565
# ==================================================

BLACK = 0x0000
WHITE = 0xFFFF
RED = 0xF800
GREEN = 0x07E0
BLUE = 0x001F
YELLOW = 0xFFE0
CYAN = 0x07FF
GRAY = 0x8410


# ==================================================
# 4. CONFIGURACION DE PANTALLA
# ==================================================

WIDTH = 128
HEIGHT = 160

XSTART = 0
YSTART = 0

buffer = bytearray(WIDTH * HEIGHT * 2)

fb = framebuf.FrameBuffer(
    buffer,
    WIDTH,
    HEIGHT,
    framebuf.RGB565
)


def command(cmd):

    cs.value(0)
    dc.value(0)
    spi.write(bytes([cmd]))
    cs.value(1)


def data(values):

    cs.value(0)
    dc.value(1)
    spi.write(values)
    cs.value(1)


def init_display():

    rst.value(1)
    utime.sleep_ms(50)

    rst.value(0)
    utime.sleep_ms(50)

    rst.value(1)
    utime.sleep_ms(150)

    command(0x01)
    utime.sleep_ms(150)

    command(0x11)
    utime.sleep_ms(120)

    command(0xB1)
    data(bytes([0x01, 0x2C, 0x2D]))

    command(0xB2)
    data(bytes([0x01, 0x2C, 0x2D]))

    command(0xB3)
    data(bytes([
        0x01, 0x2C, 0x2D,
        0x01, 0x2C, 0x2D
    ]))

    command(0xB4)
    data(bytes([0x07]))

    command(0xC0)
    data(bytes([0xA2, 0x02, 0x84]))

    command(0xC1)
    data(bytes([0xC5]))

    command(0xC2)
    data(bytes([0x0A, 0x00]))

    command(0xC3)
    data(bytes([0x8A, 0x2A]))

    command(0xC4)
    data(bytes([0x8A, 0xEE]))

    command(0xC5)
    data(bytes([0x0E]))

    command(0x20)

    command(0x36)
    data(bytes([0xC8]))

    command(0x3A)
    data(bytes([0x05]))

    command(0xE0)
    data(bytes([
        0x02, 0x1C, 0x07, 0x12,
        0x37, 0x32, 0x29, 0x2D,
        0x29, 0x25, 0x2B, 0x39,
        0x00, 0x01, 0x03, 0x10
    ]))

    command(0xE1)
    data(bytes([
        0x03, 0x1D, 0x07, 0x06,
        0x2E, 0x2C, 0x29, 0x2D,
        0x2E, 0x2E, 0x37, 0x3F,
        0x00, 0x00, 0x02, 0x10
    ]))

    command(0x13)
    utime.sleep_ms(10)

    command(0x29)
    utime.sleep_ms(100)


# ==================================================
# 5. ACTUALIZAR PANTALLA
# ==================================================

def mostrar_pantalla():

    command(0x2A)

    data(bytes([
        0x00, XSTART,
        0x00, WIDTH - 1 + XSTART
    ]))

    command(0x2B)

    data(bytes([
        0x00, YSTART,
        0x00, HEIGHT - 1 + YSTART
    ]))

    command(0x2C)

    # Convertir RGB565 little-endian a big-endian
    for i in range(0, len(buffer), 2):

        buffer[i], buffer[i + 1] = (
            buffer[i + 1],
            buffer[i]
        )

    cs.value(0)
    dc.value(1)

    spi.write(buffer)

    cs.value(1)

    # Restaurar buffer
    for i in range(0, len(buffer), 2):

        buffer[i], buffer[i + 1] = (
            buffer[i + 1],
            buffer[i]
        )


# ==================================================
# 6. SENSOR ULTRASONICO HC-SR04
# ==================================================

def ultra():

    trigger.value(0)
    utime.sleep_us(2)

    trigger.value(1)
    utime.sleep_us(10)

    trigger.value(0)

    timeout = utime.ticks_us()

    while echo.value() == 0:

        if utime.ticks_diff(
            utime.ticks_us(), timeout
        ) > 30000:

            return None

    signaloff = utime.ticks_us()

    while echo.value() == 1:

        if utime.ticks_diff(
            utime.ticks_us(), signaloff
        ) > 30000:

            return None

    signalon = utime.ticks_us()

    tiempo = utime.ticks_diff(
        signalon, signaloff
    )

    distancia = (tiempo * 0.0343) / 2

    return distancia


# ==================================================
# 7. INTERFAZ DE PANTALLA
# ==================================================

def actualizar_interfaz(distancia, ocupado):

    fb.fill(BLACK)

    fb.text("SMART PARKING", 8, 8, WHITE)

    fb.hline(5, 23, 118, CYAN)

    fb.text("DISTANCE:", 8, 38, WHITE)

    if distancia is None:

        fb.text("NO SIGNAL", 15, 65, YELLOW)
        fb.text("CHECK SENSOR", 8, 90, RED)

    else:

        valor = "{:.2f} cm".format(distancia)

        fb.text(valor, 15, 65, CYAN)

        if ocupado:

            fb.fill_rect(5, 95, 118, 35, RED)
            fb.text("CAR DETECTED", 12, 108, WHITE)

        else:

            fb.fill_rect(5, 95, 118, 35, GREEN)
            fb.text("SPACE FREE", 20, 108, BLACK)

    fb.hline(5, 143, 118, GRAY)

    fb.text("RANGE: 3 - 6 CM", 12, 148, WHITE)

    mostrar_pantalla()


# ==================================================
# 8. PAGINA WEB HTML
# ==================================================

HTML = """<!DOCTYPE html>
<html lang="es">

<head>

<meta charset="UTF-8">

<meta name="viewport"
content="width=device-width, initial-scale=1.0">

<title>Smart Parking</title>

<style>

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: #101827;
    color: white;
}

header {
    background: #182438;
    padding: 25px;
    text-align: center;
}

header h1 {
    margin: 0;
    color: #38bdf8;
    letter-spacing: 2px;
}

header p {
    color: #aab8ca;
}

.container {
    max-width: 950px;
    margin: auto;
    padding: 25px;
}

.resumen {
    display: flex;
    gap: 15px;
    margin-bottom: 25px;
}

.resumen div {
    flex: 1;
    padding: 20px;
    background: #1e293b;
    border-radius: 12px;
    text-align: center;
}

.resumen h2 {
    font-size: 30px;
}

.grid {
    display: grid;
    grid-template-columns:
        repeat(auto-fit, minmax(190px, 1fr));
    gap: 18px;
}

.parking {
    background: #1e293b;
    border-radius: 15px;
    padding: 25px;
    text-align: center;
    border: 2px solid #334155;
}

.parking h2 {
    margin-top: 0;
    font-size: 20px;
}

.estado {
    padding: 12px;
    border-radius: 8px;
    font-weight: bold;
    margin-top: 15px;
}

.libre {
    background: #14532d;
    color: #4ade80;
}

.ocupado {
    background: #7f1d1d;
    color: #fca5a5;
}

.error {
    background: #713f12;
    color: #fde68a;
}

.simulado {
    color: #94a3b8;
    font-size: 12px;
}

.info {
    color: #94a3b8;
    font-size: 13px;
}

footer {
    text-align: center;
    color: #94a3b8;
    padding: 25px;
}

@media(max-width: 500px) {

    .resumen {
        flex-direction: column;
    }

}

</style>

</head>

<body>

<header>

    <h1>SMART PARKING</h1>

    <p>Sistema inteligente de monitoreo</p>

</header>

<div class="container">

    <div class="resumen">

        <div>
            <h2 id="disponibles">3</h2>
            <p>Disponibles</p>
        </div>

        <div>
            <h2 id="ocupados">1</h2>
            <p>Ocupados</p>
        </div>

    </div>

    <div class="grid">

        <div class="parking">

            <h2>Estacionamiento 01</h2>

            <p class="info">Raspberry Pi Pico W</p>

            <div id="estado1"
            class="estado libre">

                DISPONIBLE

            </div>

            <p id="distancia">
                Distancia: -- cm
            </p>

            <small>Sensor HC-SR04</small>

        </div>

        <div class="parking">

            <h2>Estacionamiento 02</h2>

            <p class="simulado">ESPACIO SIMULADO</p>

            <div class="estado libre">
                DISPONIBLE
            </div>

        </div>

        <div class="parking">

            <h2>Estacionamiento 03</h2>

            <p class="simulado">ESPACIO SIMULADO</p>

            <div class="estado libre">
                DISPONIBLE
            </div>

        </div>

        <div class="parking">

            <h2>Estacionamiento 04</h2>

            <p class="simulado">ESPACIO SIMULADO</p>

            <div class="estado libre">
                DISPONIBLE
            </div>

        </div>

    </div>

</div>

<footer>

    SMART PARKING | IBERO PUEBLA

    <p id="conexion">
        Conectando con Raspberry...
    </p>

</footer>

<script>

async function actualizar() {

    try {

        const respuesta = await fetch('/estado');

        if (!respuesta.ok) {
            throw new Error('Error HTTP');
        }

        const datos = await respuesta.json();

        const espacio =
            document.getElementById('estado1');

        if (!datos.sensor_ok) {

            espacio.className = 'estado error';

            espacio.textContent = 'SIN SEÑAL';

        }

        else if (datos.ocupado) {

            espacio.className = 'estado ocupado';

            espacio.textContent = 'OCUPADO';

        }

        else {

            espacio.className = 'estado libre';

            espacio.textContent = 'DISPONIBLE';

        }

        document.getElementById('distancia').textContent =
            datos.distancia === null
            ? 'Distancia: Sin señal'
            : 'Distancia: ' + datos.distancia + ' cm';

        const ocupados = datos.ocupado ? 1 : 0;

        document.getElementById('ocupados').textContent =
            ocupados;

        document.getElementById('disponibles').textContent =
            4 - ocupados;

        document.getElementById('conexion').textContent =
            'Raspberry conectada | Actualizacion automatica';

    }

    catch(error) {

        document.getElementById('conexion').textContent =
            'Sin conexion con Raspberry';

    }

}

actualizar();

setInterval(actualizar, 1000);

</script>

</body>

</html>
"""


# ==================================================
# 9. SERVIDOR WEB
# ==================================================

def iniciar_servidor():

    servidor = socket.socket()

    servidor.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    servidor.bind(("0.0.0.0", 80))

    servidor.listen(2)

    servidor.setblocking(False)

    print("SERVIDOR WEB INICIADO")

    return servidor


def atender_servidor(servidor, distancia, ocupado):

    try:

        cliente, direccion = servidor.accept()

    except OSError:

        return

    try:

        cliente.settimeout(1)

        solicitud = cliente.recv(1024).decode()

        if not solicitud:
            return

        primera_linea = solicitud.split("\r\n")[0]

        partes = primera_linea.split(" ")

        if len(partes) < 2:
            return

        ruta = partes[1]

        if ruta.split("?")[0] == "/estado":

            datos = {
                "ocupado": ocupado,
                "sensor_ok": distancia is not None,
                "distancia": (
                    round(distancia, 2)
                    if distancia is not None
                    else None
                )
            }

            contenido = json.dumps(datos)

            tipo = "application/json"

        else:

            contenido = HTML

            tipo = "text/html; charset=utf-8"

        cuerpo = contenido.encode("utf-8")

        encabezado = (
            "HTTP/1.1 200 OK\r\n"
            "Content-Type: " + tipo + "\r\n"
            "Content-Length: " + str(len(cuerpo)) + "\r\n"
            "Connection: close\r\n"
            "Cache-Control: no-cache\r\n"
            "\r\n"
        )

        cliente.sendall(encabezado.encode())

        cliente.sendall(cuerpo)

    except Exception as e:

        print("Error web:", e)

    finally:

        cliente.close()


# ==================================================
# 10. PROGRAMA PRINCIPAL
# ==================================================

print("INICIANDO SMART PARKING...")

# Inicializar pantalla
init_display()

# Inicializar LEDs
led_verde.value(0)
led_rojo.value(0)

# Conectar WiFi
ip = conectar_wifi()

# Iniciar servidor
servidor = iniciar_servidor()

print("--------------------------------")
print("SMART PARKING INICIADO")
print("Abre esta direccion en tu navegador:")
print("http://" + ip)
print("--------------------------------")

# Variables iniciales
distancia = None
ocupado = False

# Bucle principal
while True:

    # Leer sensor
    distancia = ultra()

    # Detectar automóvil entre 3 y 6 cm
    ocupado = (
        distancia is not None
        and 1 <= distancia <= 7
    )

    # Controlar LEDs
    if distancia is None:

        led_rojo.value(0)
        led_verde.value(0)

        print("ERROR DE SENSOR")

    elif ocupado:

        led_rojo.value(1)
        led_verde.value(0)

        print("ESTACIONAMIENTO OCUPADO")

    else:

        led_rojo.value(0)
        led_verde.value(1)

        print("ESTACIONAMIENTO DISPONIBLE")

    # Mostrar distancia
    if distancia is not None:

        print(
            "Distancia: {:.2f} cm".format(distancia)
        )

    # Actualizar pantalla
    actualizar_interfaz(distancia, ocupado)

    # Atender solicitudes web
    atender_servidor(
        servidor,
        distancia,
        ocupado
    )

    # Pequeña pausa
    utime.sleep_ms(200)
