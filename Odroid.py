import cv2
import csv
from pyzbar.pyzbar import decode
import os
from datetime import datetime
import serial
import time
import odroid_wiringpi as wpi
from RPLCD.i2c import CharLCD
import smbus
import urllib
import requests

# DS1307 I2C address
DS1307_ADDR = 0x68

# Convert BCD to decimal
def bcd_to_dec(bcd):
    return (bcd // 16) * 10 + (bcd % 16)

# Function to read time from DS1307
def read_rtc_time():
    bus = smbus.SMBus(1)
    second = bcd_to_dec(bus.read_byte_data(DS1307_ADDR, 0x00))
    minute = bcd_to_dec(bus.read_byte_data(DS1307_ADDR, 0x01))
    hour = bcd_to_dec(bus.read_byte_data(DS1307_ADDR, 0x02))
    day = bcd_to_dec(bus.read_byte_data(DS1307_ADDR, 0x03))
    date = bcd_to_dec(bus.read_byte_data(DS1307_ADDR, 0x04))
    month = bcd_to_dec(bus.read_byte_data(DS1307_ADDR, 0x05))
    year = bcd_to_dec(bus.read_byte_data(DS1307_ADDR, 0x06)) + 2000
    return datetime(year, month, date, hour, minute, second)

# Define I2C address and LCD size
I2C_ADDR = 0x27  
lcd = CharLCD(i2c_expander='PCF8574', address=I2C_ADDR, port=1, cols=16, rows=2)

# Define pin numbers for LEDs
red_led_pin = 0
green_led_pin = 1

# Initialize GPIO pins for LED control using wiringPi
wpi.wiringPiSetup()
wpi.pinMode(red_led_pin, 1)
wpi.pinMode(green_led_pin, 1)

# Define CSV filename
csv_filename = 'project_log.csv'

# Create CSV file if it does not exist
if not os.path.isfile(csv_filename):
    with open(csv_filename, mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(["Student ID", "Check-In Time", "Check-Out Time", "Duration", "Cost"])

# Initialize UART communication for payment system
try:
    uart = serial.Serial('/dev/ttyS1', baudrate=115200, timeout=1)
except serial.SerialException as e:
    print(f"Error opening serial port: {e}")
    exit()

# Open the webcam for barcode scanning
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Cannot open webcam")
    exit()

# Variables for student status and scan timing
student_status = {}
last_scan_time = time.time()
scan_interval = 3
current_count = 0

# Base URL for sending data to ThingSpeak for people count
baseURL = 'https://api.thingspeak.com/update?api_key=BM9C2WQ42WFMGLC4&field1=0'
f = urllib.request.urlopen(baseURL + str(current_count))
f.read()
f.close()

# Display "Ready to Scan" message 
print("Ready to Scan !")
lcd.clear()
lcd.write_string("Ready to Scan !")
lcd.crlf()
lcd.write_string(f"People Count: {current_count}")

# Turn on Green LED for Ready to Scan Status
wpi.digitalWrite(green_led_pin, 1) 
wpi.digitalWrite(red_led_pin, 0)

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to grab frame")
            break

        # Check elapsed time
        if time.time() - last_scan_time > scan_interval:
            # Decode barcode
            decoded_objects = decode(frame)
            for obj in decoded_objects:
                barcode_data = obj.data.decode('utf-8')

                if barcode_data.isdigit() and len(barcode_data) == 10:
                    # Get the current time from RTC
                    current_time = read_rtc_time()

                    if barcode_data not in student_status or student_status[barcode_data]["status"] == "checked_out":
                        # Check-In
                        print(f"ID: {barcode_data}")
                        print(f"Check-In Time: {current_time.strftime('%Y-%m-%d %H:%M:%S')}")
                        student_status[barcode_data] = {
                            "status": "checked_in",
                            "check_in_time": current_time
                        }
                        current_count += 1  

                        # Display ID and check-in time on the LCD
                        lcd.clear()
                        lcd.write_string(f"ID: {barcode_data}")
                        lcd.crlf()
                        lcd.write_string(f"Time: {current_time.strftime('%H:%M:%S')}")

                        time.sleep(3)
                        lcd.clear()
                        lcd.write_string("Ready to Scan !")
                        lcd.crlf()
                        lcd.write_string(f"People Count: {current_count}")

                        # Send the updated people count to ThingSpeak
                        f = urllib.request.urlopen(baseURL + str(current_count))
                        f.read()
                        f.close()

                    elif student_status[barcode_data]["status"] == "checked_in":
                        # Check-Out
                        check_in_time = student_status[barcode_data]["check_in_time"]
                        duration_seconds = (current_time - check_in_time).total_seconds()
                        duration = duration_seconds / 3600
                        duration_hours, remainder = divmod(duration_seconds, 3600)
                        duration_minutes, duration_seconds = divmod(remainder, 60)

                        # Calculate cost based on duration
                        cost = int(round(duration * 100)) 

                        # Display check-out info on terminal
                        print(f"ID: {barcode_data}")
                        print(f"Check-In Time: {check_in_time.strftime('%Y-%m-%d %H:%M:%S')}")
                        print(f"Check-Out Time: {current_time.strftime('%Y-%m-%d %H:%M:%S')}")
                        print(f"Duration: {int(duration_hours):02d}:{int(duration_minutes):02d}:{int(duration_seconds):02d}")
                        print(f"Cost: {cost} THB")

                        # Log to CSV
                        with open(csv_filename, mode='a', newline='') as file:
                            writer = csv.writer(file)
                            writer.writerow([barcode_data,
                                             check_in_time.strftime('%Y-%m-%d %H:%M:%S'),
                                             current_time.strftime('%Y-%m-%d %H:%M:%S'),
                                             f"{int(duration_hours):02d}:{int(duration_minutes):02d}:{int(duration_seconds):02d}", f"{cost}"])
                            
                        # Display usage and cost on the LCD
                        lcd.clear()
                        lcd.write_string(f"Usage: {int(duration_hours):02d}:{int(duration_minutes):02d}:{int(duration_seconds):02d}")
                        lcd.crlf()
                        lcd.write_string(f"Cost: {cost} THB")

                        # Turn on Red LED for Not Ready to Scan Status
                        wpi.digitalWrite(red_led_pin, 1)
                        wpi.digitalWrite(green_led_pin, 0)

                        # Payment process
                        total_received = 0
                        while total_received < cost:
                            ret, frame = cap.read()
                            if not ret:
                                break

                            try:
                                if uart.in_waiting > 0:
                                    coin = uart.readline().decode('utf-8').strip()  # Receive coin data from UART
                                    if coin.isdigit():
                                        total_received += int(coin)
                                        print(f"Received {coin} THB Coin, Total Paid: {total_received} THB")

                                        # Display received amount on LCD
                                        lcd.clear()
                                        lcd.write_string(f"Cost: {cost} THB")
                                        lcd.crlf()
                                        lcd.write_string(f"Paid: {total_received} THB")

                            except serial.SerialException as e:
                                print(f"Error reading from serial port: {e}")

                        if total_received >= cost:
                            print(f"Payment Completed!")
                            lcd.clear()
                            lcd.write_string("Payment")
                            lcd.crlf()
                            lcd.write_string("Completed!")

                            # Turn on Green LED for Ready to Scan Status
                            wpi.digitalWrite(green_led_pin, 1)
                            wpi.digitalWrite(red_led_pin, 0)

                            # Update student status to checked out
                            student_status[barcode_data]["status"] = "checked_out" 
                            current_count -= 1

                            # Reset LCD to ready state
                            time.sleep(3)
                            lcd.clear()
                            lcd.write_string("Ready to Scan !")
                            lcd.crlf()
                            lcd.write_string(f"People Count: {current_count}")

                            # Send the updated people count to ThingSpeak
                            f = urllib.request.urlopen(baseURL + str(current_count))
                            f.read()
                            f.close()

                    last_scan_time = time.time()
                    break

finally:
    uart.close()
    cap.release()
