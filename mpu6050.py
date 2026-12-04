# mpu6050
from time import sleep_ms
# wake it up then read acceleration values
class MPU6050:
  PWR_MGMT_1   = 0x6B; ACCEL_CONFIG = 0x1C
  ACCEL_XOUT_H=0x3B
  def __init__(self,i2c,addr=0x68):
       self.i2c=i2c; self.addr = addr
       self.i2c.writeto_mem(
           self.addr,
           self.PWR_MGMT_1,
           b"\x00"
       )
       sleep_ms(100)
       self.i2c.writeto_mem(
           self.addr,
           self.ACCEL_CONFIG,

           b"\x00"
       )
  # sensor gives 2 bytes so put them back together
  def _signed16(self,high,low):
       value   = (high << 8) | low
       if value & 0x8000: value -= 65536
       return value
  # returns x y z in g instead of raw numbers
  def accel_g(self):
       data=self.i2c.readfrom_mem(
           self.addr,
           self.ACCEL_XOUT_H,
           6
       )
       ax   = self._signed16(
           data[0],
           data[1]

       ) / 16384.0
       ay=self._signed16(
           data[2],
           data[3]
       ) / 16384.0
       az=self._signed16(
           data[4],
           data[5]
       ) / 16384.0
       return ax, ay, az
