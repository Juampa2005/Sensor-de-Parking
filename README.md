# 🚗 Parking Sensor

Sensor de estacionamiento con **Raspberry Pi Pico** y **MicroPython**. Mide la distancia con un sensor ultrasónico **HC-SR04**, muestra la información en una pantalla **TFT ST7735** (128×160) y avisa con **LEDs** verde y rojo cuando hay un objeto o "coche" cerca.

<!-- Reemplaza con una foto o GIF de tu proyecto -->
<!-- ![Demo del proyecto](docs/demo.gif) -->

## ✨ Características

- Medición de distancia en centímetros con el HC-SR04.
- Interfaz gráfica en pantalla ST7735 con `framebuf` (sin librerías externas).
- Indicador visual en pantalla: **CAR DETECTED** (rojo) / **SAFE DISTANCE** (verde).
- LED rojo = objeto detectado, LED verde = zona segura, ambos apagados = error de sensor.
- Mensajes de estado por consola serial (UART/USB).
- Manejo de *timeout* cuando el sensor no recibe eco ("NO SIGNAL").

## 🧰 Componentes

| Cantidad | Componente |
|----------|------------|
| 1 | Raspberry Pi Pico (o Pico 2) con MicroPython |
| 1 | Sensor ultrasónico HC-SR04 |
| 1 | Pantalla TFT ST7735 128×160 (SPI) |
| 1 | LED verde + resistencia (220 Ω – 330 Ω) |
| 1 | LED rojo + resistencia (220 Ω – 330 Ω) |
| 2 | Resistencias para divisor de voltaje del pin ECHO (ver nota) |
| – | Protoboard y cables jumper |

## 🔌 Conexiones

### HC-SR04

| HC-SR04 | Pico |
|---------|------|
| VCC | VBUS (5 V) |
| GND | GND |
| TRIG | GP27 |
| ECHO | GP26 (**con divisor de voltaje**) |

> ⚠️ **Importante:** el pin ECHO del HC-SR04 entrega 5 V, pero los GPIO del Pico trabajan a 3.3 V. Usa un divisor de voltaje (por ejemplo 1 kΩ + 2 kΩ) entre ECHO y GP26 para proteger la placa.

### Pantalla ST7735 (SPI0)

| ST7735 | Pico |
|--------|------|
| SCK | GP18 |
| MOSI (SDA) | GP19 |
| CS | GP21 |
| DC (A0) | GP22 |
| RST | GP28 |
| VCC | 3V3 |
| GND | GND |
| LED / BL | 3V3 |

### LEDs

| LED | Pico |
|-----|------|
| Verde | GP16 (con resistencia a GND) |
| Rojo | GP17 (con resistencia a GND) |

## 🚀 Instalación y uso

1. Instala [MicroPython](https://micropython.org/download/rp2-pico/) en tu Raspberry Pi Pico.
2. Clona este repositorio:
   ```bash
   git clone https://github.com/<tu-usuario>/<tu-repositorio>.git
   ```
3. Copia el archivo principal a la Pico como `main.py` usando [Thonny](https://thonny.org/), `mpremote` o `rshell`:
   ```bash
   mpremote cp main.py :main.py
   ```
4. Reinicia la placa. El programa arranca solo.

No se necesitan librerías externas: solo se usan módulos incluidos en MicroPython (`machine`, `utime`, `framebuf`).

## ⚙️ Cómo funciona

1. **Medición:** se envía un pulso de 10 µs por `TRIG` y se mide el ancho del pulso en `ECHO`. La distancia es `tiempo × 0.0343 / 2` (cm).
2. **Lógica de LEDs:**
   - Distancia entre **1 y 8 cm** → LED rojo encendido, consola: `COCHE DETECTADO`.
   - Fuera de ese rango → LED verde encendido, consola: `ZONA SEGURA`.
   - Sin lectura válida → ambos LEDs apagados, consola: `ERROR DE SENSOR`.
3. **Pantalla:** se dibuja la interfaz en un `FrameBuffer` RGB565 y se envía por SPI a la ST7735 cada 200 ms. Los bytes se intercambian a big-endian antes del envío, ya que `framebuf` es little-endian y la ST7735 espera big-endian.

### Ejemplo de salida por consola

```
PARKING SENSOR INICIADO
Distancia: 12.45 cm
ZONA SEGURA
Distancia: 5.10 cm
COCHE DETECTADO
ERROR DE SENSOR
```

## 🛠️ Personalización

| Qué cambiar | Dónde |
|-------------|-------|
| Pines | Sección `1. CONFIGURACION DE PINES` |
| Desplazamiento de la imagen en pantalla | `XSTART` y `YSTART` |
| Umbrales de detección (LEDs) | Condición `if 1 <= distancia <= 8` en el programa principal |
| Umbrales de la interfaz | Condición `if 3 <= distancia <= 6` en `actualizar_interfaz()` |
| Velocidad de refresco | `utime.sleep_ms(200)` |

## 🩺 Solución de problemas

- **La pantalla se ve en blanco:** revisa VCC, el pin de retroiluminación (LED/BL) y las conexiones CS/DC/RST.
- **La imagen está corrida o con una línea de ruido:** ajusta `XSTART` / `YSTART`.
- **Los colores se ven invertidos:** cambia `command(0x20)` (INVOFF) por `command(0x21)` (INVON) en `init_display()`.
- **Siempre muestra `NO SIGNAL`:** verifica el cableado de TRIG/ECHO y la alimentación de 5 V del HC-SR04.
- **Lecturas inestables:** mantén el objeto de frente al sensor y evita superficies muy inclinadas o suaves que absorban el sonido.

## 👤 Autor

Hecho por **Marco, Gabriel y Juampa>** 
