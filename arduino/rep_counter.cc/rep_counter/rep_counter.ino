#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>
#include <Wire.h>
#include <SoftwareSerial.h>

SoftwareSerial BTSerial(10, 11); // RX, TX
Adafruit_MPU6050 mpu;

void setup(void) {
  Serial.begin(115200);
  BTSerial.begin(9600);
  delay(100);

  if (!mpu.begin()) {
    Serial.println("Failed to find MPU6050 chip");
    BTSerial.println("ERROR: MPU6050 NOT FOUND");
    while (1) {
      delay(10);
    }
  }

  Serial.println("MPU6050 Found!");
  mpu.setAccelerometerRange(MPU6050_RANGE_8_G);
  mpu.setGyroRange(MPU6050_RANGE_500_DEG);
  mpu.setFilterBandwidth(MPU6050_BAND_21_HZ);
  delay(100);
}

void loop() {
  sensors_event_t a, g, temp;
  mpu.getEvent(&a, &g, &temp);
 
  // Compact format: "A:x,y,z" (~20 bytes instead of ~115 bytes)
  BTSerial.print("A:");
  BTSerial.print(a.acceleration.x, 2);
  BTSerial.print(",");
  BTSerial.print(a.acceleration.y, 2);
  BTSerial.print(",");
  BTSerial.println(a.acceleration.z, 2);

  delay(20);
}