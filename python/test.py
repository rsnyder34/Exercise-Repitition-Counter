import serial

ser = serial.Serial("COM4", 9600, timeout=2)
print("Listening...")
while True:
    line = ser.readline()
    print("RAW:", line)