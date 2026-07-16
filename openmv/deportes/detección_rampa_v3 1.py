# OpenMV v5: Blob.cx/cy/rect/etc. son propiedades (sin parentesis).
# Si la IDE sigue fallando con blob.cx(), reabre este archivo (buffer viejo).
# NO usar serialtalk.auto: disable_repl() corta el USB de la IDE.
import sensor, image, time, pyb
from machine import UART
from serialtalk import SerialTalk

# =================== CONFIGURACIÓN DE VISIÓN ===================
sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QVGA)
sensor.set_vflip(True)
sensor.set_hmirror(True)

#=== INICIO DE CALIBRACIÓN ===
#ÁMETROS DE CÁMARA PARA PEGAR =====
sensor.set_auto_gain(False, gain_db=3.15)
sensor.set_auto_whitebal(False, rgb_gain_db=(63.07, 60.21, 61.88))
sensor.set_auto_exposure(False, exposure_us=21450)


#===== BLOQUE PARA PEGAR EN CÓDIGO DE DETECCIÓN =====
l_min_org = 10; l_max_org = 90
mean_a_org = 13; range_a_org = 15
mean_b_org = 46; range_b_org = 15

l_min_mag = 4; l_max_mag = 90
mean_a_mag = 20; range_a_mag = 15
mean_b_mag = -1; range_b_mag = 15
#===== FIN BLOQUE =====

naranja_thresh = (l_min_org, l_max_org,
                  mean_a_org - range_a_org, mean_a_org + range_a_org,
                  mean_b_org - range_b_org, mean_b_org + range_b_org)

morado_thresh  = (l_min_mag, l_max_mag,
                  mean_a_mag - range_a_mag, mean_a_mag + range_a_mag,
                  mean_b_mag - range_b_mag, mean_b_mag + range_b_mag)

# ===== FILTROS DE BLOBS =====
PIXELS_THRESH = 5
AREA_THRESH   = 15
MIN_ROUNDNESS = 0.10
MAX_ELONG     = 1.60
MIN_FILL      = 0.60
# IMPORTANTE: merge/margin se fijan EN CADA PASADA por color.
# OpenMV v5 ya NO acepta dilate=/erode= dentro de find_blobs. El efecto
# equivalente se hace a mano: binary(copy=True) -> erode -> dilate -> find_blobs
# sobre esa mascara (la img RGB del preview no se modifica).
PASS_MARGIN   = 2
PASS_DILATE   = 1
PASS_ERODE    = 1
# Umbral sobre la mascara ya binarizada (pixeles "encendidos" / blancos).
BINARY_BLOB_THRESH = (100, 255)

# ===== PARÁMETROS DE SECCIONES =====
W_IMG = 320
H_IMG = 240
NUM_SECCIONES = 8

# --- Rejilla (perspectiva) ---
Y_ZONA_ACTIVA = 25
H_LINE_MID    = 85

V0_BASE_X = -290
V1_BASE_X = 50
V2_BASE_X = 195

V3_BASE_X = 420
V4_BASE_X = 800

INCLINACION_L0 = 400
INCLINACION_L1 = 70
INCLINACION_L2 = -35
INCLINACION_L3 = -230
INCLINACION_L4 = -520

# --- Cálculo automático de líneas ---
P0_TOP = (V0_BASE_X + INCLINACION_L0, 0); P0_BOT = (V0_BASE_X, H_IMG)
P1_TOP = (V1_BASE_X + INCLINACION_L1, 0); P1_BOT = (V1_BASE_X, H_IMG)
P2_TOP = (V2_BASE_X + INCLINACION_L2, 0); P2_BOT = (V2_BASE_X, H_IMG)
P3_TOP = (V3_BASE_X + INCLINACION_L3, 0); P3_BOT = (V3_BASE_X, H_IMG)
P4_TOP = (V4_BASE_X + INCLINACION_L4, 0); P4_BOT = (V4_BASE_X, H_IMG)

PTOPS = [P0_TOP, P1_TOP, P2_TOP, P3_TOP, P4_TOP]
PBOTS = [P0_BOT, P1_BOT, P2_BOT, P3_BOT, P4_BOT]

# --- Utilidades de geometría ---
def get_x_on_line(y, p_top, p_bot):
    x_top, y_top = p_top
    x_bot, y_bot = p_bot
    if (y_bot - y_top) == 0:
        return x_top
    return int(x_top + (y - y_top) * (x_bot - x_top) / (y_bot - y_top))

def is_left_of_line(x, y, P_Top, P_Bot):
    # <0 => punto a la izquierda del vector P_Top->P_Bot
    return (x - P_Top[0]) * (P_Bot[1] - P_Top[1]) - (y - P_Top[1]) * (P_Bot[0] - P_Top[0]) < 0

def polygon_area(pts):
    s = 0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += (x1 * y2) - (x2 * y1)
    a = abs(s) / 2.0
    return a if a > 0 else 1.0  # evita división por 0

def build_section_areas():
    areas = {}
    for sec in range(1, NUM_SECCIONES + 1):
        row = 0 if sec <= 4 else 1
        col = (sec - 1) % 4
        y_top = Y_ZONA_ACTIVA if row == 0 else H_LINE_MID
        y_bot = H_LINE_MID if row == 0 else H_IMG

        xL_top = get_x_on_line(y_top, PTOPS[col],     PBOTS[col])
        xR_top = get_x_on_line(y_top, PTOPS[col + 1], PBOTS[col + 1])
        xR_bot = get_x_on_line(y_bot, PTOPS[col + 1], PBOTS[col + 1])
        xL_bot = get_x_on_line(y_bot, PTOPS[col],     PBOTS[col])

        poly = [(xL_top, y_top), (xR_top, y_top), (xR_bot, y_bot), (xL_bot, y_bot)]
        areas[sec] = polygon_area(poly)
    return areas

def calcular_centro_seccion(seccion, W, H):
    row = (seccion - 1) // 4
    col = (seccion - 1) % 4
    center_y = (Y_ZONA_ACTIVA + H_LINE_MID)//2 if row == 0 else (H_LINE_MID + H)//2
    x0 = get_x_on_line(center_y, P0_TOP, P0_BOT)
    x1 = get_x_on_line(center_y, P1_TOP, P1_BOT)
    x2 = get_x_on_line(center_y, P2_TOP, P2_BOT)
    x3 = get_x_on_line(center_y, P3_TOP, P3_BOT)
    x4 = get_x_on_line(center_y, P4_TOP, P4_BOT)
    if col == 0: center_x = (x0 + x1)//2
    elif col == 1: center_x = (x1 + x2)//2
    elif col == 2: center_x = (x2 + x3)//2
    else: center_x = (x3 + x4)//2
    return (center_x, center_y)

SECCION_AREAS = build_section_areas()
labels = {sec: calcular_centro_seccion(sec, W_IMG, H_IMG) for sec in range(1, NUM_SECCIONES + 1)}

# =================== INICIALIZACIÓN ===================
clock = time.clock()
last_print = time.ticks_ms()
DRAW_COL_ORANGE = (255, 160, 0)
DRAW_COL_PURPLE = (200, 0, 200)


# ===== CAPA DE COMUNICACION (SerialTalk por UART, OpenMV <-> LMS) =====
# La OpenMV esta conectada UNICAMENTE a la LMS-ESP32 (P4/P5), NUNCA al hub.
# Solo transporta lo que la deteccion ya calcula. No cambia la logica de vision.
# LMS: pruebas_servo_cam/lms/main_test_servo_cam.py (GPIO 33 TX / 19 RX del lado LMS)
# UART(3) en vez de serialtalk.auto: evita disable_repl() que tumba la IDE.
print("Iniciando SerialTalk (UART3 P4/P5, esperando llamadas de la LMS)...")
_cam_uart = UART(3, baudrate=115200, timeout_char=1)
st = SerialTalk(_cam_uart)
datos_para_enviar = (0, 0, 0)  # valor inicial hasta el primer frame


def get_all():
    # Devuelve SIEMPRE la ultima salida ya calculada por la deteccion.
    return datos_para_enviar


st.add_command(get_all, "BBB")
print("[OpenMV] Comando 'get_all' listo y corriendo.")



# ====== PROCESAMIENTO ROBUSTO EN DOS PASADAS (por color) ======
def procesa_color(img, thresh, cname, conteo, pix_stats, to_draw):
    # Equivalente a find_blobs(..., dilate=D, erode=E) del firmware antiguo:
    # 1) mascara binaria del color (copia; no pisa el RGB del preview)
    # 2) erode luego dilate (orden tipico del find_blobs antiguo = opening)
    # 3) find_blobs sobre la mascara ya morfologica
    mask = img.binary([thresh], copy=True)
    if PASS_ERODE:
        mask.erode(PASS_ERODE)
    if PASS_DILATE:
        mask.dilate(PASS_DILATE)

    for blob in mask.find_blobs([BINARY_BLOB_THRESH],
                                pixels_threshold=PIXELS_THRESH,
                                area_threshold=AREA_THRESH,
                                merge=True, margin=PASS_MARGIN):
        # OpenMV v5: Blob.cx/cy/rect/pixels/area/w/h/roundness/elongation
        # son PROPIEDADES (ints/floats), no metodos. Llamarlos con () da
        # TypeError: 'int' object isn't callable.
        cx, cy = blob.cx, blob.cy

        # recorte a zona activa
        if cy < Y_ZONA_ACTIVA: continue
        if is_left_of_line(cx, cy, P0_TOP, P0_BOT): continue
        if not is_left_of_line(cx, cy, P4_TOP, P4_BOT): continue

        # filtros de forma
        if blob.roundness < MIN_ROUNDNESS or blob.elongation > MAX_ELONG: continue
        if (blob.area / float(blob.w * blob.h)) < MIN_FILL: continue

        # sección
        row = 0 if cy < H_LINE_MID else 1
        if is_left_of_line(cx, cy, P1_TOP, P1_BOT): col = 0
        elif is_left_of_line(cx, cy, P2_TOP, P2_BOT): col = 1
        elif is_left_of_line(cx, cy, P3_TOP, P3_BOT): col = 2
        else: col = 3
        sec = (row * 4) + col + 1

        # acumular
        conteo[sec][cname] += 1
        pix = blob.pixels
        pix_stats[sec]['pix_total'] += pix
        if cname == 'Morado':
            pix_stats[sec]['pix_morado'] += pix
        else:
            pix_stats[sec]['pix_naranja'] += pix

        to_draw.append((blob.rect, (cx, cy), sec, cname))

# =================== BUCLE PRINCIPAL ===================
while True:
    clock.tick()
    img = sensor.snapshot()

    conteo = {sec: {'Naranja':0, 'Morado':0} for sec in range(1, NUM_SECCIONES + 1)}
    pix_stats = {sec: {'pix_total':0, 'pix_morado':0, 'pix_naranja':0} for sec in range(1, NUM_SECCIONES + 1)}
    to_draw = []

    # --- PASADA 1: MORADO (prioridad) ---
    procesa_color(img, morado_thresh,  'Morado',  conteo, pix_stats, to_draw)
    # --- PASADA 2: NARANJA ---
    procesa_color(img, naranja_thresh, 'Naranja', conteo, pix_stats, to_draw)

    # ===== LÓGICA DE ANÁLISIS (prioriza morado; si no, densidad total) =====
    seccion_prioritaria = 0
    total_naranja_ct = sum(conteo[sec]['Naranja'] for sec in range(1, NUM_SECCIONES + 1))
    total_morado_ct  = sum(conteo[sec]['Morado']  for sec in range(1, NUM_SECCIONES + 1))
    total_morado_pix = sum(pix_stats[sec]['pix_morado'] for sec in range(1, NUM_SECCIONES + 1))

    best_score = -1.0
    if total_morado_pix > 0:
        # max de pix_morado normalizado por área de la sección
        for sec in range(1, NUM_SECCIONES + 1):
            score = pix_stats[sec]['pix_morado'] / SECCION_AREAS[sec]
            if score > best_score:
                best_score = score
                seccion_prioritaria = sec
    else:
        # si no hay moradas: max de pix_total normalizado
        for sec in range(1, NUM_SECCIONES + 1):
            score = pix_stats[sec]['pix_total'] / SECCION_AREAS[sec]
            if score > best_score:
                best_score = score
                seccion_prioritaria = sec

        if best_score == 0:
            seccion_prioritaria = 0



    # ===== PUBLICAR DATOS (capa de comunicacion, no toca la deteccion) =====
    datos_para_enviar = (seccion_prioritaria, min(total_naranja_ct, 255), min(total_morado_ct, 255))
    st.process_uart()  # atiende get_all() si la LMS esta preguntando

    # ===== DIBUJO =====
    for rect, (cx, cy), sec, cname in to_draw:
        draw_color = DRAW_COL_ORANGE if cname == 'Naranja' else DRAW_COL_PURPLE
        img.draw_rectangle(rect, color=draw_color, thickness=2)
        # OpenMV v5: draw_string pide posicion como tupla (x, y)
        img.draw_string((cx - 8, cy - 8), str(sec), color=(255,255,255), scale=2)

    # OpenMV v5: draw_line exige UNA tupla (x1,y1,x2,y2), no 4 ints sueltos.
    img.draw_line((0, Y_ZONA_ACTIVA, W_IMG, Y_ZONA_ACTIVA), color=(0,255,0), thickness=2)
    img.draw_line((0, H_LINE_MID, W_IMG, H_LINE_MID), color=(255,0,0), thickness=2)
    img.draw_line((P0_TOP[0], P0_TOP[1], P0_BOT[0], P0_BOT[1]), color=(255,0,0), thickness=2)
    img.draw_line((P1_TOP[0], P1_TOP[1], P1_BOT[0], P1_BOT[1]), color=(255,0,0), thickness=2)
    img.draw_line((P2_TOP[0], P2_TOP[1], P2_BOT[0], P2_BOT[1]), color=(255,0,0), thickness=2)
    img.draw_line((P3_TOP[0], P3_TOP[1], P3_BOT[0], P3_BOT[1]), color=(255,0,0), thickness=2)
    img.draw_line((P4_TOP[0], P4_TOP[1], P4_BOT[0], P4_BOT[1]), color=(255,0,0), thickness=2)

    for sec, (px, py) in labels.items():
        img.draw_string((px, py), str(sec), color=(255,255,0), scale=3)

    # ===== LOGS =====
    now = time.ticks_ms()
    if time.ticks_diff(now, last_print) >= 2000:
        print("VALORES PUBLICADOS: Prio=%d, TotN=%d, TotM=%d" %
              (datos_para_enviar[0], datos_para_enviar[1], datos_para_enviar[2]))
        last_print = now
