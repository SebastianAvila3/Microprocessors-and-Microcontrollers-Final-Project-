# imports needed for the pico
from machine import Pin, I2C, ADC, PWM, Timer; from time import ticks_ms, ticks_diff, ticks_add, sleep_ms
from random import randint; import micropython
from lcd_i2c import LCD; from mpu6050 import MPU6050
from leaderboard import start_leaderboard, service_leaderboard
micropython.alloc_emergency_exception_buf(100)
# pins
LCD_SDA=4
LCD_SCL   = 5
MPU_SDA=6
MPU_SCL   = 7
START_PIN=13
LEFT_PIN   = 14
RIGHT_PIN=15
BUZZER_PIN   = 16
POT_PIN=26
# lcd setup

i2c_lcd   = I2C(
  0,
  sda   = Pin(LCD_SDA),
  scl=Pin(LCD_SCL),
  freq   = 100000
)
lcd_devices   = i2c_lcd.scan()
if not lcd_devices: raise OSError("LCD not found")
lcd   = LCD(i2c_lcd, addr=lcd_devices[0])
# mpu is on the other i2c bus
i2c_mpu   = I2C(
  1,
  sda   = Pin(MPU_SDA),
  scl=Pin(MPU_SCL),
  freq   = 400000
)
mpu   = MPU6050(i2c_mpu)

pot   = ADC(POT_PIN)
# buttons
start_button   = Pin(
  START_PIN,
  Pin.IN,
  Pin.PULL_UP
)
left_button=Pin(
  LEFT_PIN,
  Pin.IN,
  Pin.PULL_UP
)
right_button   = Pin(
  RIGHT_PIN,
  Pin.IN,
  Pin.PULL_UP
)

# buzzer final hardware is active but this also worked
buzzer=PWM(Pin(BUZZER_PIN)); buzzer.duty_u16(0)
# game states
MENU=0; READY = 1
WAITING   = 2; REACT = 3
FALSE_START=4
RESULT   = 5
BUTTON_MODE=0
TILT_MODE   = 1
READY_TIME_MS=1000
FALSE_START_TIME_MS   = 1200
DEBOUNCE_MS=50
# tilt smoothing and the button timing fix from scope testing
EMA_ALPHA=0.25
REACTION_CALIBRATION_OFFSET_MS   = 33
left_event=False; right_event = False
left_event_time   = 0; right_event_time = 0

start_short_event   = False; start_long_event = False
start_down_time=None
last_left_irq   = 0
last_right_irq=0; last_start_fall = 0

# button interrupts

def left_irq(pin):
  global left_event
  global left_event_time
  global last_left_irq
  
  now=ticks_ms()
  
  if ticks_diff(now, last_left_irq) > DEBOUNCE_MS:
       left_event = True
       left_event_time = now
       last_left_irq = now
       
       
def right_irq(pin):
  global right_event
  global right_event_time
  global last_right_irq
  
  now   = ticks_ms()
  
  if ticks_diff(now,last_right_irq) > DEBOUNCE_MS:
       right_event   = True
       right_event_time = now
       last_right_irq   = now
       
       
def start_irq(pin):
  global start_down_time; global start_short_event
  global start_long_event; global last_start_fall
  now   = ticks_ms()
  if pin.value() == 0:
       if ticks_diff(now,last_start_fall) > DEBOUNCE_MS:
           start_down_time=now; last_start_fall = now
  else:
       if start_down_time is not None:
           held_time   = ticks_diff(
                now,
                start_down_time
           )
           if held_time >= 800:
                start_long_event=True
           elif held_time >= 30: start_short_event = True

           start_down_time   = None
left_button.irq(
  trigger   = Pin.IRQ_FALLING,
  handler=left_irq
)
right_button.irq(
  trigger   = Pin.IRQ_FALLING,
  handler=right_irq
)
start_button.irq(
  trigger   = Pin.IRQ_FALLING | Pin.IRQ_RISING,
  handler=start_irq
)

# timer tells main loop when it is time to read the sensor

sensor_tick=False


def sensor_timer_callback(timer):
    global sensor_tick

    sensor_tick = True
    
sensor_timer = Timer()

sensor_timer.init(
  mode=Timer.PERIODIC,
  period=10,
  callback=sensor_timer_callback
)


# lcd helper
def lcd_line(text):
  text=str(text)
  if len(text) > 16: text = text[:16]
  return text + (" " * (16 - len(text)))
def show_lcd(line1="", line2=""):
  lcd.clear()
  lcd.putstr(
       lcd_line(line1)
  )

  lcd.move_to(0,1)
  lcd.putstr(
       lcd_line(line2)
  )
buzzer_stop_time   = None
# buzzer
def start_tone(freq,duration_ms):
  global buzzer_stop_time
  buzzer.freq(freq)
  buzzer.duty_u16(22000)
  buzzer_stop_time   = ticks_add(
       ticks_ms(),
       duration_ms
  )
def update_buzzer():
  global buzzer_stop_time
  if buzzer_stop_time is None: return

  if ticks_diff(
       ticks_ms(),
       buzzer_stop_time
  ) >= 0:
       buzzer.duty_u16(0); buzzer_stop_time = None
# pot decides the difficulty here
def difficulty_level():
  value=pot.read_u16()
  if value < 21845:
       return 1
  elif value < 43690:
       return 2
  else:
       return 3
def reaction_timeout():
  level=difficulty_level()
  if level == 1:

       return 2000
  elif level == 2:
       return 1500
  else:
       return 1000
def random_wait_time():
  level   = difficulty_level()
  if level == 1:
       return randint(2000, 4000)
  elif level == 2:
       return randint(1500, 3500)
  else:
       return randint(1000,3000)
def tilt_threshold():
  level   = difficulty_level()
  if level == 1:
       return 0.30

  elif level == 2:
       return 0.40
  else:
       return 0.50
show_lcd(
  "MPU Calibrate",
  "Hold Still"
)
baseline_total   = 0.0; CALIBRATION_SAMPLES = 100
for _ in range(CALIBRATION_SAMPLES):
  ax, ay, az = mpu.accel_g()
  baseline_total += ax
  sleep_ms(10)
baseline_x=(
  baseline_total /
  CALIBRATION_SAMPLES
)

filtered_tilt   = 0.0; last_sensor_time = ticks_ms()
# tilt. calibrate first then filter readings
def calibrate_tilt():
  global baseline_x; global filtered_tilt
  show_lcd(
       "Resetting Tilt",
       "Hold Still"
  )
  sleep_ms(300)
  total=0.0
  samples   = 50
  for _ in range(samples):
       ax,ay,az = mpu.accel_g()
       total += ax
       sleep_ms(10)
  baseline_x=total / samples
  filtered_tilt   = 0.0

def read_mpu():
    global filtered_tilt
    global last_sensor_time
  
    ax, ay, az = mpu.accel_g()
  
    raw_tilt = ax - baseline_x
  
    filtered_tilt   = (
        EMA_ALPHA * raw_tilt
        +
        (1.0 - EMA_ALPHA) * filtered_tilt
    )
  
    last_sensor_time=ticks_ms()
  
  
def get_tilt_direction():
  threshold=tilt_threshold()
  if filtered_tilt <= -threshold:
       return "LEFT"
  elif filtered_tilt >= threshold: return "RIGHT"
  return None
state   = MENU

game_mode   = BUTTON_MODE
target_direction=None
state_start_time   = ticks_ms()
wait_end_time=0
reaction_start_time   = 0
reaction_deadline=0
result_line1   = ""
result_line2=""
best_time   = None
total_time=0; successful_rounds = 0
LOG_FILE   = "scores.csv"
last_menu_mode=None
last_menu_difficulty   = None
# scores and saved attempts
def clear_reaction_events():
  global left_event; global right_event
  left_event   = False; right_event = False

def statistics_line():
  if successful_rounds == 0: return "No score yet"
  average   = total_time // successful_rounds
  return "B{} A{}".format(
       best_time,
       average
  )
def save_session_result(reaction_ms):
  global best_time; global total_time
  global successful_rounds
  successful_rounds += 1
  total_time += reaction_ms
  if best_time is None:
       best_time=reaction_ms
  elif reaction_ms < best_time: best_time = reaction_ms
def mode_name():
  if game_mode == BUTTON_MODE:

       return "BUTTON"
  else:
       return "TILT"
def log_attempt(result, reaction_ms="", response=""):
  difficulty   = difficulty_level()
  with open(LOG_FILE, "a") as file:
       file.write(
           "{},{},{},{},{},{}\n".format(
                mode_name(),
                difficulty,
                result,
                reaction_ms,
                target_direction,
                response
           )
       )
def update_menu_display():

  global last_menu_mode
  global last_menu_difficulty
  difficulty   = difficulty_level()
  if (
       game_mode == last_menu_mode
       and
       difficulty == last_menu_difficulty
  ):
       return
  if game_mode == BUTTON_MODE:
       mode_text   = "BUTTON"
  else:
       mode_text   = "TILT"
  show_lcd(
       "L=BTN R=TILT",
       "{} D{}".format(
           mode_text,

           difficulty
       )
  )
  last_menu_mode=game_mode; last_menu_difficulty = difficulty
# FSM
def enter_state(new_state):
  global state; global state_start_time
  global wait_end_time; global reaction_start_time; global reaction_deadline
  global target_direction
  now=ticks_ms()
  state   = new_state
  state_start_time=now
  clear_reaction_events()
  if state == MENU:
       update_menu_display()
  elif state == READY:
       if game_mode == BUTTON_MODE:

           mode_text   = "Button Mode"
       else:
           mode_text   = "Tilt Mode"
           calibrate_tilt()
           state_start_time   = ticks_ms()
       show_lcd(
           "Get Ready",
           mode_text
       )
       start_tone(
           800,
           80
       )
  elif state == WAITING:
       wait_end_time   = ticks_add(
           now,
           random_wait_time()

       )
       show_lcd(
           "WAIT...",
           "Do not react"
       )
  elif state == REACT:
       if randint(0,1) == 0:
           target_direction="LEFT"
       else:
           target_direction="RIGHT"
       reaction_start_time   = ticks_ms()
       reaction_deadline=ticks_add(
           reaction_start_time,
           reaction_timeout()
       )
       show_lcd(
           target_direction,

           "GO!"
       )
       start_tone(
           1500,
           80
       )
  elif state == FALSE_START:
       show_lcd(
           "FALSE START",
           "Too Early"
       )
       start_tone(
           300,
           300
       )
  elif state == RESULT:
       show_lcd(

           result_line1,
           result_line2
       )
# start the wifi page
leaderboard_ip   = start_leaderboard()
enter_state(MENU)
while True:
  now=ticks_ms()
  update_buzzer()
  service_leaderboard()
  if sensor_tick:
       sensor_tick=False
       read_mpu()
  if state == MENU:
       update_menu_display()
       if left_event:
           left_event   = False

           game_mode   = BUTTON_MODE
           last_menu_mode=None
       if right_event:
           right_event=False
           game_mode   = TILT_MODE
           last_menu_mode=None
       if start_short_event:
           start_short_event=False
           enter_state(READY)
       if start_long_event:
           start_long_event   = False
           enter_state(READY)
  elif state == READY:
       if ticks_diff(
           now,
           state_start_time
       ) >= READY_TIME_MS:

           enter_state(WAITING)
  elif state == WAITING:
       false_start   = False
       if game_mode == BUTTON_MODE:
           if left_event or right_event:
                left_event=False; right_event = False
                false_start   = True
       else:
           direction   = get_tilt_direction()
           if direction is not None:
                false_start   = True
       if false_start:
           log_attempt(
                "FALSE_START"
           )
           result_line1="False Start"; result_line2 = "Too Early"
           enter_state(

                FALSE_START
           )
       elif ticks_diff(
           now,
           wait_end_time
       ) >= 0:
           enter_state(
                REACT
           )
  elif state == FALSE_START:
       if ticks_diff(
           now,
           state_start_time
       ) >= FALSE_START_TIME_MS:
           enter_state(
                RESULT
           )

  elif state == REACT:
       response=None; response_time = None
       if game_mode == BUTTON_MODE:
           if left_event:
                response   = "LEFT"; response_time = left_event_time
                left_event=False
           elif right_event:
                response="RIGHT"; response_time = right_event_time
                right_event   = False
       else:
           direction   = get_tilt_direction()
           if direction is not None:
                response   = direction; response_time = last_sensor_time
       if response is not None:
           raw_reaction_ms   = ticks_diff(
                response_time,
                reaction_start_time

           )
           if game_mode == BUTTON_MODE:
                reaction_ms   = raw_reaction_ms - REACTION_CALIBRATION_OFFSET_MS
           else:
                reaction_ms   = raw_reaction_ms
           if reaction_ms < 0: reaction_ms = 0
           if response == target_direction:
                save_session_result(
                   reaction_ms
                )
                log_attempt(
                   "CORRECT",
                   reaction_ms,
                   response
                )
                result_line1="Correct {}ms".format(
                   reaction_ms

                )
                result_line2=statistics_line()
                start_tone(
                   1800,
                   120
                )
           else:
                log_attempt(
                   "WRONG",
                   reaction_ms,
                   response
                )
                result_line1   = "Wrong {}ms".format(
                   reaction_ms
                )
                result_line2="Was " + target_direction
                start_tone(

                   250,
                   250
                )
           enter_state(
                RESULT
           )
       elif ticks_diff(
           now,
           reaction_deadline
       ) >= 0:
           log_attempt(
                "TOO_SLOW"
           )
           result_line1="Too Slow"; result_line2 = "Try Again"
           start_tone(
                250,
                250

           )
           enter_state(
                RESULT
           )
  elif state == RESULT:
       if start_short_event:
           start_short_event   = False
           enter_state(
                READY
           )
       if start_long_event:
           start_long_event=False
           enter_state(
                MENU
           )
  sleep_ms(1)
