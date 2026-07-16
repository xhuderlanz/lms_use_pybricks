from pybricks.hubs import PrimeHub
from pybricks.parameters import Color, Direction, Port, Stop
from pybricks.pupdevices import ColorSensor, Motor
from pybricks.robotics import DriveBase
from pybricks.tools import StopWatch, multitask, run_task, wait

from vision_remote import get_vision_data

# Set up.
prime_hub = PrimeHub()
vision_data = 0
Zona = 0
TotOrg = 0
TotMag = 0
rueda_izq = Motor(Port.E, Direction.COUNTERCLOCKWISE)
rueda_der = Motor(Port.A, Direction.CLOCKWISE)
Rodillo_abajo = Motor(Port.C, Direction.CLOCKWISE)
Rodillo_arriba = Motor(Port.D, Direction.COUNTERCLOCKWISE)
sensor_abajo = ColorSensor(Port.B)
drive_base = DriveBase(rueda_izq, rueda_der, 55, 145)
Tiempo_movimiento = StopWatch()
Tiempo_max_lanzar_naranja = StopWatch()
Tiempo_vuelta_normal = StopWatch()
Velocidad_movimiento = 700
Velocidad_giro = 170
Aceleraci_C3_B3n_movimiento = 4000
Modo_de_lanzamiento = 'IDLE'
Activar_disparo = 0
Modo_anterior = 'IDLE'
Color_detectado = 0
Path = 0
Previous_path = 0
Distancia_area_tiro = 220
Num_vuelta = 1
__Path_sin_pelota = -1
Angulo_corregido = 0

async def subtask():
    global Activar_disparo
    await wait(1200)
    Activar_disparo = 1

async def ir_por__centro_izquierda_continuo():
    global Activar_disparo
    await wait(0)
    await multitask(
        drive_base.straight(615, then=Stop.BRAKE),
        subtask(),
    )
    await Disparar_continuo(0.9)
    await Regresar_a_zona_de_detecci_C3_B3n_continuo()

async def subtask2():
    global Activar_disparo
    await wait(700)
    Activar_disparo = 1

async def ir_por__izquierda_continuo():
    global Activar_disparo
    await wait(0)
    await drive_base.straight(300, then=Stop.BRAKE)
    await drive_base.turn(-20)
    await multitask(
        Mover_por_tiempo(0.9, 0),
        subtask2(),
    )
    await drive_base.turn(10)
    await Disparar_continuo(0)
    await Regresar_a_zona_de_detecci_C3_B3n_continuo()

async def subtask3():
    await drive_base.turn(35, then=Stop.BRAKE)
    await Mover_por_tiempo(0.6, 0)
    await drive_base.turn(-25, then=Stop.BRAKE)
    await Mover_por_tiempo(1, 0)

async def subtask4():
    global Activar_disparo
    await wait(1300)
    Activar_disparo = 1

async def ir_por__centro_derecha__continuo():
    global Activar_disparo
    await wait(0)
    await multitask(
        subtask3(),
        subtask4(),
    )
    await Disparar_continuo(1.5)
    await Regresar_a_zona_de_detecci_C3_B3n_continuo()

async def Choose_path():
    await wait(0)
    print('path: ', Path)
    if Path == 1:
        print('ir por izquierda')
        await ir_por__izquierda_continuo()
    elif Path == 2:
        print('ir por centro izquierda')
        await ir_por__centro_izquierda_continuo()
    elif Path == 3:
        print('ir por centro derecha')
        await ir_por__centro_derecha__continuo()
    elif Path == 4:
        print('ir por derecha')
        await ir_por__derecha_continuo()
    else:
        print('No hay path')

async def subtask5():
    await drive_base.turn(120, then=Stop.BRAKE)
    await Mover_por_tiempo(1, 1)
    await drive_base.straight(-100)
    await drive_base.turn(-65, then=Stop.BRAKE)
    await Mover_sin_gyroscopio_por_tiempo(1.5, 0)

async def subtask6():
    global Activar_disparo
    await wait(1400)
    Activar_disparo = 1

async def ir_por__derecha_continuo():
    global Activar_disparo
    await wait(0)
    await multitask(
        subtask5(),
        subtask6(),
    )
    await Disparar_continuo(1.2)
    await Regresar_a_zona_de_detecci_C3_B3n_continuo()

async def Init():
    await wait(0)
    drive_base.use_gyro(True)
    Tiempo_vuelta_normal.reset()
    # Velocidad maxima = 1135 mm/s
    # Aceleracion maxima = unknown
    drive_base.settings(straight_speed=Velocidad_movimiento)
    drive_base.settings(straight_acceleration=Aceleraci_C3_B3n_movimiento)
    drive_base.settings(turn_acceleration=800)
    drive_base.settings(turn_rate=Velocidad_giro)
    drive_base.reset(0, 0)

async def MODO__IDLE():
    global Modo_anterior, Modo_de_lanzamiento
    await wait(0)
    Modo_anterior = Modo_de_lanzamiento
    Modo_de_lanzamiento = 'IDLE'
    await Parar_rodillo_arriba()
    await mover_rodillo_abajo(50)

async def MODO__PMD():
    global Modo_de_lanzamiento, Modo_anterior
    await wait(0)
    Modo_de_lanzamiento = 'PMD'
    Tiempo_max_lanzar_naranja.reset()
    await Recojer()
    while not (Tiempo_max_lanzar_naranja.time() > 1500 or not Modo_de_lanzamiento == 'PMD'):
        await wait(0)
    Modo_anterior = Modo_de_lanzamiento
    await MODO__IDLE()

async def Read_data():
    global vision_data, Zona, TotOrg, TotMag
    await wait(0)
    while True:
        await wait(0)
        vision_data = await get_vision_data()
        Zona = vision_data[0]
        TotOrg = vision_data[1]
        TotMag = vision_data[2]
        print('Zona:', Zona, ', Total org:', TotOrg, ', Total mag:', TotMag, '| Tiempo: ', Tiempo_vuelta_normal.time() / 1000, '| Path:', Path, '| #_vuelta', Num_vuelta, '| angle: ', drive_base.angle())
        await wait(250)

async def subtask7():
    while True:
        await wait(0)
        if Modo_de_lanzamiento == 'IDLE':
            Tiempo_max_lanzar_naranja.pause()
            await MODO__IDLE()
        elif Modo_de_lanzamiento == 'SYD':
            Tiempo_max_lanzar_naranja.resume()
            await MODO__SYD()
        elif Modo_de_lanzamiento == 'PMD':
            Tiempo_max_lanzar_naranja.resume()
            await MODO__PMD()
        else:
            pass

async def subtask8():
    global Color_detectado, Modo_de_lanzamiento
    while True:
        await wait(0)
        Color_detectado = await sensor_abajo.hsv()
        if Color_detectado[0] > 300 and Color_detectado[2] > 9:
            Modo_de_lanzamiento = 'PMD'
        elif Color_detectado[0] > 15 and Color_detectado[0] < 50 and Color_detectado[2] > 9:
            if Modo_de_lanzamiento != 'PMD':
                Modo_de_lanzamiento = 'SYD'
            else:
                await wait(400)
                await Botar()
                await wait(700)
                await MODO__IDLE()
        else:
            pass

async def Logica_lanzamiento():
    global Color_detectado, Modo_de_lanzamiento
    await wait(0)
    await multitask(
        subtask7(),
        subtask8(),
    )

async def MODO__SYD():
    global Modo_de_lanzamiento, Modo_anterior
    await wait(0)
    Modo_de_lanzamiento = 'SYD'
    await Lanzar()
    Tiempo_max_lanzar_naranja.reset()
    while not (Tiempo_max_lanzar_naranja.time() > 2000 or not Modo_de_lanzamiento == 'SYD'):
        await wait(0)
    if Modo_de_lanzamiento == 'PMD':
        await Botar()
        await wait(500)
        await MODO__IDLE()
    else:
        Modo_anterior = Modo_de_lanzamiento
        await MODO__IDLE()

async def Comportamiento_sin_pelota():
    global __Path_sin_pelota, Path
    await wait(0)
    await drive_base.straight(70)
    await drive_base.turn(100)
    await drive_base.straight(-70)
    await drive_base.turn(10)
    await Mover_sin_gyroscopio_por_tiempo(0.6, 1)
    await Sacar_pelota_de_esquina()
    await Regresar_a_zona_inicial()
    await __reiniciar_gyro_en_pared()
    __Path_sin_pelota = __Path_sin_pelota + 1
    await Objetivo()
    if Path == 0:
        __Path_sin_pelota = 0
        Path = 4

async def subtask9():
    prime_hub.display.number(67)
    await prime_hub.speaker.beep(250, 150)
    await wait(100)
    await prime_hub.speaker.beep(250, 200)
    await wait(100)
    await prime_hub.speaker.beep(100, 200)

async def subtask10():
    global Path, Previous_path
    await wait(500)
    Path = 0
    Previous_path = Path
    await Objetivo()

async def my_67():
    global Path, Previous_path
    await wait(0)
    print('Bateria =', prime_hub.battery.voltage())
    await multitask(
        subtask9(),
        subtask10(),
    )

async def subtask11():
    await drive_base.straight(100)
    await drive_base.straight(-150)
    await wait(6500)
    await my_67()
    await Vueltas()

async def Disparar_continuo(tiempo):
    await wait(0)
    await Disparar(3000)
    if tiempo > 0:
        await drive_base.turn(-88, then=Stop.BRAKE)
        await Mover_por_tiempo(tiempo, 0)
        await drive_base.straight(-30)
        await drive_base.turn(-70)
    else:
        await drive_base.turn(190, then=Stop.BRAKE)

async def Regresar_a_zona_de_detecci_C3_B3n_continuo():
    await wait(0)
    await Regreso_por_derecha_continuo()
    await Sacar_pelota_de_esquina()
    await Regresar_a_zona_inicial()
    await __reiniciar_gyro_en_pared()

async def Vueltas():
    global Num_vuelta, Path, Previous_path, __Path_sin_pelota
    await wait(0)
    Num_vuelta = 1
    prime_hub.light.on(Color.GREEN)
    while not (Tiempo_vuelta_normal.time() / 1000 >= 120 or Num_vuelta == 12):
        await wait(0)
        Path = 0
        Previous_path = Path
        await Objetivo()
        if Path == 0:
            await Comportamiento_sin_pelota()
        await Choose_path()
        Num_vuelta = Num_vuelta + 1
        print('Termina vuelta')
        __Path_sin_pelota = -1
    print('Vueltas finalizada')
    for count in range(5):
        await wait(0)
        prime_hub.light.on(Color.RED)
        await wait(500)
        prime_hub.light.on(Color.GREEN)
        await wait(500)

async def Sacar_pelota_de_esquina():
    await wait(0)
    await Mover_sin_gyroscopio_por_tiempo(0.7, 0)
    await drive_base.straight(-70)
    await drive_base.turn(-40, then=Stop.NONE)
    await drive_base.turn(40, then=Stop.NONE)
    await Mover_sin_gyroscopio_por_tiempo(0.7, 0)

async def Regreso_por_derecha_continuo():
    await wait(0)
    await Mover_por_tiempo(1.8, 1)
    await drive_base.straight(-30, then=Stop.BRAKE)
    await drive_base.turn(-80, then=Stop.BRAKE)
    await Mover_sin_gyroscopio_por_tiempo(0.7, 0)

async def Regresar_a_zona_inicial():
    await wait(0)
    await prime_hub.speaker.beep(500, 200)
    drive_base.settings(straight_speed=300)
    drive_base.settings(turn_rate=140)
    await drive_base.turn(7)
    await drive_base.straight(-335, then=Stop.BRAKE)
    await drive_base.straight(130, then=Stop.BRAKE)
    await drive_base.turn(-85, then=Stop.BRAKE)
    drive_base.settings(straight_speed=120)
    await Mover_sin_gyroscopio_por_tiempo(-0.7, 0)
    drive_base.settings(turn_rate=Velocidad_giro)
    drive_base.settings(straight_speed=Velocidad_movimiento)

async def Objetivo():
    global Path
    await wait(0)
    if Zona == 1:
        Path = 1
        prime_hub.display.char('1')
    elif Zona == 2:
        Path = 2
        prime_hub.display.char('2')
    elif Zona == 3:
        Path = 3
        prime_hub.display.char('3')
    elif Zona == 4:
        Path = 4
        prime_hub.display.char('4')
    elif Zona == 5:
        Path = 1
        prime_hub.display.char('5')
    elif Zona == 6:
        Path = 2
        prime_hub.display.char('6')
    elif Zona == 7:
        Path = 3
        prime_hub.display.char('7')
    elif Zona == 8:
        Path = 4
        prime_hub.display.char('8')
    else:
        prime_hub.display.char('0')
        Path = 0
    await wait(100)

async def Mover_sin_gyroscopio(distancia, Continue):
    await wait(0)
    drive_base.use_gyro(False)
    if Continue == 0:
        await drive_base.straight(distancia)
    else:
        await drive_base.straight(distancia, then=Stop.NONE)
    drive_base.use_gyro(True)

async def Recojer():
    await wait(0)
    await mover_rodillo_arriba_(50)
    await mover_rodillo_abajo(50)

async def Parar_lanzamiento():
    await wait(0)
    await Parar_rodillo_arriba()
    await para_rodillo_abajo()

async def Parar_rodillo_arriba():
    await wait(0)
    Rodillo_arriba.hold()

async def mover_rodillo_arriba_(speed):
    await wait(0)
    Rodillo_arriba.dc(speed)

async def Disparar(tiempo):
    global Activar_disparo
    await wait(0)
    await wait(0)
    prime_hub.display.char('S')
    await drive_base.straight(170)
    await drive_base.turn(-10)
    Activar_disparo = 1
    await wait(tiempo)
    Activar_disparo = 0
    await drive_base.turn(20)
    await drive_base.straight(-160)
    prime_hub.display.char('X')

async def Botar():
    await wait(0)
    await mover_rodillo_arriba_(-70)
    await mover_rodillo_abajo(-40)

async def Botar_lento():
    await wait(0)
    await mover_rodillo_arriba_(-30)
    await mover_rodillo_abajo(-30)

async def Mover_sin_gyroscopio_por_tiempo(tiempo, Continue):
    await wait(0)
    drive_base.use_gyro(False)
    await Mover_por_tiempo(tiempo, Continue)
    drive_base.use_gyro(True)

async def para_rodillo_abajo():
    await wait(0)
    Rodillo_abajo.hold()

async def mover_rodillo_abajo(speed):
    await wait(0)
    Rodillo_abajo.dc(speed)

async def Mover_por_tiempo(tiempo, Continue):
    await wait(0)
    Tiempo_movimiento.reset()
    while not abs(tiempo * 1000) < Tiempo_movimiento.time():
        await wait(0)
        if tiempo > 0:
            drive_base.drive(Velocidad_movimiento, 0)
        else:
            drive_base.drive(-1 * Velocidad_movimiento, 0)
    if Continue == 0:
        drive_base.stop()
    else:
        pass

async def Lanzar():
    await wait(0)
    if Activar_disparo == 1:
        await mover_rodillo_arriba_(-65)
        await mover_rodillo_abajo(70)
    else:
        await Botar_lento()

async def __reiniciar_gyro_en_pared():
    await wait(0)
    drive_base.reset(0, 0)

async def main():
    await Init()
    await multitask(
        subtask11(),
        Read_data(),
        Logica_lanzamiento(),
    )


run_task(main())