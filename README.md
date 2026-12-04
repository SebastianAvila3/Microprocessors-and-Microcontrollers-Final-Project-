Reaction Challenge
Raspberry Pi Pico 2 W Reaction-Time Game
Sam Brooks and Sebastian Avila | EEEN 3418

Project Description
Reaction Challenge is a reaction-time game built around a Raspberry Pi Pico 2 W. The player waits
for a random LEFT or RIGHT cue and then responds either by pressing the matching button or by
tilting the controller in the correct direction, depending on the selected game mode. The game
measures the response time in milliseconds, shows the result on a 16x2 LCD, saves each attempt to
a CSV file, and makes the results available on a Wi-Fi leaderboard hosted by the Pico itself.

Program Files
The project uses four Python files, main.py, lcd_i2c.py, mpu6050.py, and leaderboard.py. All four files
should be saved in the root directory of the Raspberry Pi Pico 2 W, and the filenames should stay
exactly the same because main.py imports the other three files. The scores.csv file does not have to
be created manually because the program creates and updates it automatically as attempts are saved.

Hardware and Connections
The main hardware includes a Raspberry Pi Pico 2 W, a 16x2 LCD with an I2C backpack, an MPU6050
accelerometer, a potentiometer, three push buttons, an active buzzer, two PN2222 transistors used
as a Darlington driver, a 1 kOhm resistor, a breadboard, jumper wires, and USB power. The LCD uses
I2C0 with SDA on GP4 and SCL on GP5. The MPU6050 uses I2C1 with SDA on GP6 and SCL on GP7.
The potentiometer wiper connects to GP26/ADC0. The Start/Menu button uses GP13, the Left button
uses GP14, and the Right button uses GP15. The buzzer is controlled from GP16 through the
transistor driver. The LCD is powered from VBUS 5 V, while the MPU6050 and other 3.3 V devices
use 3V3_OUT. Every compnenet is grounded using the Pico ground pin.

Setup and Running the Game
To run the project, connect the hardware using the pin connections above and connect the Pico 2 W
to a computer with USB. In Thonny, select the MicroPython Raspberry Pi Pico interpreter and save
main.py, lcd_i2c.py, mpu6050.py, and leaderboard.py directly onto the Pico. Once main.py is saved
with that exact filename, MicroPython will run it automatically whenever the Pico is restarted or
powered on; this allows the game to operate independently. After startup, the LCD displays the game
menu. The potentiometer selects Difficulty 1, 2, or 3. Press the left button on the menu for Button
Mode or the right button for Tilt Mode, then press the Start/Menu button to begin a round. After each
round, a short press of the start button starts another round and a long press paired with pressing
the left or right button returns to the main menu.

Button Mode, Tilt Mode, and Difficulty
In Button Mode, the LCD displays either LEFT or RIGHT and the player presses the matching button
as quickly as possible. In Tilt Mode, the game first asks the player to hold the controller still so the
MPU6050 can establish a neutral position. The program then uses the sensor's X-axis acceleration
along with an EMA filter to smooth small movements and noise before deciding whether the player
tilted left or right. The potentiometer acts as the difficulty selector. The Pico reads its analog voltage
through GP26/ADC0 and splits the ADC range into three sections. Higher difficulty changes the
reaction timeout, the random wait time before the cue, and the tilt threshold.

Wi-Fi Leaderboard and Data Logging
The Pico 2 W creates its own local Wi-Fi network named ReactionChallenge with the password
reaction123. After connecting a phone or laptop to that network, open a browser and go to
http://192.168.4.1. The leaderboard refreshes every 2 seconds and does not require an internet
connection because the webpage is hosted directly by the Pico. Each game attempt is saved in
scores.csv with the mode, difficulty, result, reaction time, target direction, and player response. The
leaderboard reads this file to calculate the best reaction time, average reaction time, total attempts,
false starts, and the top 10 scores.

Reaction-Time Calibration
Button Mode includes a 33 ms reaction-time calibration correction. During testing, the Pico's
reported timing was compared with an oscilloscope over 10 calibration trials. The average measured
offset was 32.6 ms, so the program uses a 33 ms correction. A separate group of 20 validation trials
produced an average absolute error of 1.1 ms. This correction is only applied to Button Mode because
the oscilloscope validation used the physical button input.

Important Notes
Keep all four Python files in the root directory of the Pico and do not rename the imported files. Hold
the controller still whenever Tilt Mode is calibrating. The scores.csv file can be deleted if the saved
leaderboard data needs to be reset. After the files are installed correctly, the project is designed to
run by itself from USB power without needing Thonny connected.
