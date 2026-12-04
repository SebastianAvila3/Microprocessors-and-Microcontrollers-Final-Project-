# lcd driver for the i2c
from time import sleep_ms
RS   = 0x01
EN=0x04; BL = 0x08
# sends the lcd commands 4 bits at a time
class LCD:
  def __init__(self,i2c,addr=0x27):
       self.i2c=i2c; self.addr = addr
       sleep_ms(50)
       for _ in range(3):
           self._nibble(0x3, 0); sleep_ms(5)
       self._nibble(0x2, 0)
       self.command(0x28)
       self.command(0x0C); self.command(0x06)
       self.clear()
  def _nibble(self,nib,rs):
       b   = (nib << 4) | BL | rs

       self.i2c.writeto(
           self.addr,
           bytes([b | EN, b])
       )
  def _byte(self, value, rs):
       self._nibble(value >> 4, rs); self._nibble(value & 0x0F, rs)
  def command(self,cmd):
       self._byte(cmd, 0)
       if cmd <= 0x03: sleep_ms(2)
  # basic screen functions
  def clear(self):
       self.command(0x01)
  def move_to(self,col,row):
       self.command(
           0x80 | (col + 0x40 * row)
       )
  def putstr(self, text):

       for ch in text:
           self._byte(
                ord(ch),
                RS
           )
