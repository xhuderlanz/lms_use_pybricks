# deteccion_rampa_portF.py — mismo algoritmo de vision que deteccion_rampa_v5.py,
# pero conectada DIRECTO al hub por Port F (PUPRemote) en vez de a la LMS por UART.
# VERSION_MARKER: 2026-07-14-portF-v1
# USA ESTE ARCHIVO en la IDE (File -> Open) y subelo como main.py a la OpenMV.
#
# ARQUITECTURA (ver pruebas_camF_servo/README.md):
#   OpenMV --PUPRemote--> Hub Port F   (este archivo; camara alimentada por ese puerto)
#   LMS    --PUPRemote--> Hub Port A   (solo servo)
#   Motor LEGO          --> Hub Port B (oscila 90 <-> -90)
#
# NO SE TOCA la logica de deteccion (blobs, thresholds, secciones, score):
# es exactamente la misma que deteccion_rampa_v5.py. Solo cambia la capa de
# comunicacion: SerialTalk/UART -> PUPRemoteSensor (canal 'cam' hacia el hub).
import sensor, image, time, pyb
from pupremote import PUPRemoteSensor

print(">>> CARGADO deteccion_rampa_portF.py (OpenMV -> Hub Port F) <<<")

# =================== CONFIGURACIÓN DE VISIÓN ===================
sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QVGA)
sensor.set_vflip(True)
sensor.set_hmirror(True)

#=== INICIO DE CALIBRACIÓN ===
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
# OpenMV v5: dilate/erode ya no van dentro de find_blobs.
# Equivalente: binary(copy) -> erode -> dilate -> find_blobs sobre mascara.
PASS_MARGIN   = 2
PASS_DILATE   = 1
PASS_ERODE    = 1
BINARY_BLOB_THRESH = (100, 255)

# ===== PARÁMETROS DE SECCIONES =====
W_IMG = 320
H_IMG = 240
NUM_SECCIONES = 8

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

P0_TOP = (V0_BASE_X + INCLINACION_L0, 0); P0_BOT = (V0_BASE_X, H_IMG)
P1_TOP = (V1_BASE_X + INCLINACION_L1, 0); P1_BOT = (V1_BASE_X, H_IMG)
P2_TOP = (V2_BASE_X + INCLINACION_L2, 0); P2_BOT = (V2_BASE_X, H_IMG)
P3_TOP = (V3_BASE_X + INCLINACION_L3, 0); P3_BOT = (V3_BASE_X, H_IMG)
P4_TOP = (V4_BASE_X + INCLINACION_L4, 0); P4_BOT = (V4_BASE_X, H_IMG)

PTOPS = [P0_TOP, P1_TOP, P2_TOP, P3_TOP, P4_TOP]
PBOTS = [P0_BOT, P1_BOT, P2_BOT, P3_BOT, P4_BOT]


def get_x_on_line(y, p_top, p_bot):
    x_top, y_top = p_top
    x_bot, y_bot = p_bot
    if (y_bot - y_top) == 0:
        return x_top
    return int(x_top + (y - y_top) * (x_bot - x_top) / (y_bot - y_top))


def is_left_of_line(x, y, P_Top, P_Bot):
    return (x - P_Top[0]) * (P_Bot[1] - P_Top[1]) - (y - P_Top[1]) * (P_Bot[0] - P_Top[0]) < 0


def polygon_area(pts):
    s = 0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += (x1 * y2) - (x2 * y1)
    a = abs(s) / 2.0
    return a if a > 0 else 1.0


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

clock = time.clock()
last_print = time.ticks_ms()
DRAW_COL_ORANGE = (255, 160, 0)
DRAW_COL_PURPLE = (200, 0, 200)

# ===== CAPA DE COMUNICACION (PUPRemote, OpenMV -> Hub Port F) =====
# power=True: la OpenMV le pide 5V/8V al hub por Port F (ver README para el
# aviso de seguridad sobre el regulador que hace falta antes del VIN).
# Con power=True, PUPRemote exige nombres de canal <= 5 caracteres (mismo
# limite que ya nos rompio un comando de la LMS antes) -> por eso el canal
# se llama "cam" y NO "get_all".
print("Iniciando PUPRemoteSensor (Port F, power=True, canal 'cam')...")
p = PUPRemoteSensor(power=True)
p.add_channel('cam', to_hub_fmt="BBB")
datos_para_enviar = (0, 0, 0)
print("[OpenMV] Canal 'cam' listo y corriendo.")


def procesa_color(img, thresh, cname, conteo, pix_stats, to_draw):
    mask = img.binary([thresh], copy=True)
    if PASS_ERODE:
        mask.erode(PASS_ERODE)
    if PASS_DILATE:
        mask.dilate(PASS_DILATE)

    for blob in mask.find_blobs([BINARY_BLOB_THRESH],
                                pixels_threshold=PIXELS_THRESH,
                                area_threshold=AREA_THRESH,
                                merge=True, margin=PASS_MARGIN):
        # OpenMV v5: propiedades (NO usar blob.cx() — da TypeError).
        cx = blob.cx
        cy = blob.cy
        br = blob.rect
        bp = blob.pixels
        ba = blob.area
        bw = blob.w
        bh = blob.h
        brou = blob.roundness
        belo = blob.elongation

        if cy < Y_ZONA_ACTIVA: continue
        if is_left_of_line(cx, cy, P0_TOP, P0_BOT): continue
        if not is_left_of_line(cx, cy, P4_TOP, P4_BOT): continue

        if brou < MIN_ROUNDNESS or belo > MAX_ELONG: continue
        if (ba / float(bw * bh)) < MIN_FILL: continue

        row = 0 if cy < H_LINE_MID else 1
        if is_left_of_line(cx, cy, P1_TOP, P1_BOT): col = 0
        elif is_left_of_line(cx, cy, P2_TOP, P2_BOT): col = 1
        elif is_left_of_line(cx, cy, P3_TOP, P3_BOT): col = 2
        else: col = 3
        sec = (row * 4) + col + 1

        conteo[sec][cname] += 1
        pix_stats[sec]['pix_total'] += bp
        if cname == 'Morado':
            pix_stats[sec]['pix_morado'] += bp
        else:
            pix_stats[sec]['pix_naranja'] += bp

        to_draw.append((br, (cx, cy), sec, cname))


while True:
    clock.tick()
    img = sensor.snapshot()

    conteo = {sec: {'Naranja':0, 'Morado':0} for sec in range(1, NUM_SECCIONES + 1)}
    pix_stats = {sec: {'pix_total':0, 'pix_morado':0, 'pix_naranja':0} for sec in range(1, NUM_SECCIONES + 1)}
    to_draw = []

    procesa_color(img, morado_thresh,  'Morado',  conteo, pix_stats, to_draw)
    procesa_color(img, naranja_thresh, 'Naranja', conteo, pix_stats, to_draw)

    seccion_prioritaria = 0
    total_naranja_ct = sum(conteo[sec]['Naranja'] for sec in range(1, NUM_SECCIONES + 1))
    total_morado_ct  = sum(conteo[sec]['Morado']  for sec in range(1, NUM_SECCIONES + 1))
    total_morado_pix = sum(pix_stats[sec]['pix_morado'] for sec in range(1, NUM_SECCIONES + 1))

    best_score = -1.0
    if total_morado_pix > 0:
        for sec in range(1, NUM_SECCIONES + 1):
            score = pix_stats[sec]['pix_morado'] / SECCION_AREAS[sec]
            if score > best_score:
                best_score = score
                seccion_prioritaria = sec
    else:
        for sec in range(1, NUM_SECCIONES + 1):
            score = pix_stats[sec]['pix_total'] / SECCION_AREAS[sec]
            if score > best_score:
                best_score = score
                seccion_prioritaria = sec
        if best_score == 0:
            seccion_prioritaria = 0

    datos_para_enviar = (seccion_prioritaria, min(total_naranja_ct, 255), min(total_morado_ct, 255))
    p.update_channel('cam', *datos_para_enviar)
    p.process()

    for rect, (cx, cy), sec, cname in to_draw:
        draw_color = DRAW_COL_ORANGE if cname == 'Naranja' else DRAW_COL_PURPLE
        img.draw_rectangle(rect, color=draw_color, thickness=2)
        # OpenMV v5: draw_string pide posicion como tupla (x, y)
        img.draw_string((cx - 8, cy - 8), str(sec), color=(255, 255, 255), scale=2)

    # OpenMV v5: draw_line exige UNA tupla (x1,y1,x2,y2), no 4 ints sueltos.
    img.draw_line((0, Y_ZONA_ACTIVA, W_IMG, Y_ZONA_ACTIVA), color=(0, 255, 0), thickness=2)
    img.draw_line((0, H_LINE_MID, W_IMG, H_LINE_MID), color=(255, 0, 0), thickness=2)
    img.draw_line((P0_TOP[0], P0_TOP[1], P0_BOT[0], P0_BOT[1]), color=(255, 0, 0), thickness=2)
    img.draw_line((P1_TOP[0], P1_TOP[1], P1_BOT[0], P1_BOT[1]), color=(255, 0, 0), thickness=2)
    img.draw_line((P2_TOP[0], P2_TOP[1], P2_BOT[0], P2_BOT[1]), color=(255, 0, 0), thickness=2)
    img.draw_line((P3_TOP[0], P3_TOP[1], P3_BOT[0], P3_BOT[1]), color=(255, 0, 0), thickness=2)
    img.draw_line((P4_TOP[0], P4_TOP[1], P4_BOT[0], P4_BOT[1]), color=(255, 0, 0), thickness=2)

    for sec, (px, py) in labels.items():
        img.draw_string((px, py), str(sec), color=(255, 255, 0), scale=3)

    now = time.ticks_ms()
    if time.ticks_diff(now, last_print) >= 2000:
        print("VALORES PUBLICADOS: Prio=%d, TotN=%d, TotM=%d" %
              (datos_para_enviar[0], datos_para_enviar[1], datos_para_enviar[2]))
        last_print = now
