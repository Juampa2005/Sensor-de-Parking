
from machine import Pin, SPI
import utime
import framebuf

# ==========================================
# 1. CONFIGURACION DE PINES
# ==========================================

# HC-SR04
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

# ==========================================
# 2. COLORES RGB565
# ==========================================

BLACK = 0x0000
WHITE = 0xFFFF
RED = 0xF800
GREEN = 0x07E0
BLUE = 0x001F
YELLOW = 0xFFE0
CYAN = 0x07FF
GRAY = 0x8410

# ==========================================
# 3. CONFIGURACION ST7735
# ==========================================

WIDTH = 128
HEIGHT = 160

# Ajustar si la pantalla presenta desplazamiento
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

    command(0x01)  # SWRESET
    utime.sleep_ms(150)

    command(0x11)  # SLPOUT
    utime.sleep_ms(120)

    command(0xB1)
    data(bytes([0x01, 0x2C, 0x2D]))

    command(0xB2)
    data(bytes([0x01, 0x2C, 0x2D]))

    command(0xB3)
    data(bytes([0x01, 0x2C, 0x2D,
                0x01, 0x2C, 0x2D]))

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

    command(0x20)  # INVOFF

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

    command(0x13)  # NORON
    utime.sleep_ms(10)

    command(0x29)  # DISPON
    utime.sleep_ms(100)

# ==========================================
# 4. ACTUALIZAR PANTALLA
# ==========================================


def mostrar_pantalla():

    # Configurar ventana de escritura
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

    # FrameBuffer RGB565 es little-endian.
    # ST7735 recibe RGB565 big-endian.
    for i in range(0, len(buffer), 2):
        buffer[i], buffer[i + 1] = (
            buffer[i + 1], buffer[i]
        )

    cs.value(0)
    dc.value(1)
    spi.write(buffer)
    cs.value(1)

    # Restaurar buffer
    for i in range(0, len(buffer), 2):
        buffer[i], buffer[i + 1] = (
            buffer[i + 1], buffer[i]
        )

# ==========================================
# 5. SENSOR ULTRASONICO
# ==========================================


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

# ==========================================
# 6. INTERFAZ GRAFICA
# ==========================================


def actualizar_interfaz(distancia):

    fb.fill(BLACK)

    fb.text("PARKING SENSOR", 8, 8, WHITE)

    fb.hline(5, 23, 118, CYAN)

    fb.text("DISTANCE:", 8, 38, WHITE)

    if distancia is None:

        fb.text("NO SIGNAL", 15, 65, YELLOW)
        fb.text("CHECK SENSOR", 8, 90, RED)

    else:

        valor = "{:.2f} cm".format(distancia)

        fb.text(valor, 15, 65, CYAN)

        if 3 <= distancia <= 6:

            fb.fill_rect(5, 95, 118, 35, RED)
            fb.text("CAR DETECTED", 12, 108, WHITE)

        else:

            fb.fill_rect(5, 95, 118, 35, GREEN)
            fb.text("SAFE DISTANCE", 10, 108, BLACK)

    fb.hline(5, 143, 118, GRAY)
    fb.text("RANGE: 3 - 6 CM", 12, 148, WHITE)

    mostrar_pantalla()

# ==========================================
# 7. PROGRAMA PRINCIPAL
# ==========================================


init_display()

led_verde.value(0)
led_rojo.value(0)

print("PARKING SENSOR INICIADO")

while True:

    distancia = ultra()

    if distancia is not None:

        print("Distancia: {:.2f} cm".format(distancia))

        if 1 <= distancia <= 8:

            led_rojo.value(1)
            led_verde.value(0)

            print("COCHE DETECTADO")

        else:

            led_rojo.value(0)
            led_verde.value(1)

            print("ZONA SEGURA")

    else:

        led_rojo.value(0)
        led_verde.value(0)

        print("ERROR DE SENSOR")

    actualizar_interfaz(distancia)

    utime.sleep_ms(200)
