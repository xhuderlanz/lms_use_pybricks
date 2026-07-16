# Driver TCS3200 para LMS-ESP32 (MicroPython)
#
# ===== CABLEADO (colores de tus cables) =====
#   Pin sensor   Cable        LMS-ESP32
#   ---------    -----        ---------
#   VCC          ROJO         3.3V
#   GND          CHOCOLATE    GND
#   S0           AMARILLO     GPIO 22
#   S1           GRIS         GPIO 32   (GPIO 23 no está en el header)
#   S2           BLANCO       GPIO 26
#   S3           VERDE        GPIO 27
#   OUT          AZUL         GPIO 20
#
# GPIO 21 reservado para el servo.
#
# Filtros (S2 blanco, S3 verde):
#   (0, 0) = rojo   (1, 1) = verde   (0, 1) = azul   (1, 0) = clear

from machine import Pin
import time


class TCS3200:
  SCALING_2 = 2
  SCALING_20 = 20
  SCALING_100 = 100

  def __init__(self, s0=22, s1=32, s2=26, s3=27, out=20, sample_ms=50):
    self.sample_ms = sample_ms
    self.s0 = Pin(s0, Pin.OUT)
    self.s1 = Pin(s1, Pin.OUT)
    self.s2 = Pin(s2, Pin.OUT)
    self.s3 = Pin(s3, Pin.OUT)
    self.out = Pin(out, Pin.IN)
    self.set_scaling(self.SCALING_20)

  def set_scaling(self, percent):
    if percent == self.SCALING_2:
      self.s0.off()
      self.s1.on()
    elif percent == self.SCALING_20:
      self.s0.on()
      self.s1.off()
    elif percent == self.SCALING_100:
      self.s0.on()
      self.s1.on()
    else:
      self.s0.off()
      self.s1.off()

  def _select_filter(self, s2, s3):
    self.s2.value(s2)
    self.s3.value(s3)
    time.sleep_ms(10)

  def _count_pulses(self):
    count = 0
    end = time.ticks_add(time.ticks_ms(), self.sample_ms)
    last = self.out.value()
    while time.ticks_diff(end, time.ticks_ms()) > 0:
      val = self.out.value()
      if val and not last:
        count += 1
      last = val
    return count

  def read_channel(self, s2, s3):
    self._select_filter(s2, s3)
    return self._count_pulses()

  def read_rgb(self):
    r = self.read_channel(0, 0)
    g = self.read_channel(1, 1)
    b = self.read_channel(0, 1)
    return r, g, b

  def read_all(self):
    r = self.read_channel(0, 0)
    g = self.read_channel(1, 1)
    b = self.read_channel(0, 1)
    c = self.read_channel(1, 0)
    return r, g, b, c

  def ratios(self, r, g, b):
    total = r + g + b
    if total <= 0:
      return 0.0, 0.0, 0.0, 0
    return r / total, g / total, b / total, total
