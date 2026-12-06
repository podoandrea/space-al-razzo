#include <Wire.h>
#include "Rocket.h"
 
const int MPU_addr = 0x68; // I2C address of the MPU-6050
int16_t AcX, AcY, AcZ;
float ax = 0, ay = 0, az = 0;
 
int memoria = 0;
int Amp = 0;
int Pitch = 0;
int Roll = 0;

void setup() {
   Serial.begin(9600);
   Wire.begin();
   Wire.beginTransmission(MPU_addr);
   Wire.write(0x6B);  // PWR_MGMT_1 register
   Wire.write(0);     // set to zero (wakes up the MPU-6050)
   Wire.endTransmission(true);

   
}

void loop() {
  mpu_read();

  ax = (AcX - 2050) / 16384.00;
  ay = (AcY - 77) / 16384.00;
  az = (AcZ - 1947) / 16384.00;

  
  Amp = ComputeFallAcceleration(ax, ay, az, AcX, AcY, AcZ);
  Roll = FunctionsPitchRoll((double) AcX, (double) AcY, (double) AcZ);  
  Pitch = FunctionsPitchRoll((double) AcY, (double) AcX, (double) AcZ);

//////////////////////////// Detect freefall ////////////////////////////
  if(isFreeFall(Amp, memoria) == true){
    memoria = 0;
    Serial.println("cado");
  }else{
    memoria = Amp;    
    Serial.println("non cado");
  }
////////////////////////////////////////////////////////////////////////
}

void mpu_read() {
   Wire.beginTransmission(MPU_addr);
   Wire.write(0x3B);  // starting with register 0x3B (ACCEL_XOUT_H)
   Wire.endTransmission(false);
   Wire.requestFrom(MPU_addr, 14, true); // request a total of 14 registers
   AcX = Wire.read() << 8 | Wire.read(); // 0x3B (ACCEL_XOUT_H) & 0x3C (ACCEL_XOUT_L)
   AcY = Wire.read() << 8 | Wire.read(); // 0x3D (ACCEL_YOUT_H) & 0x3E (ACCEL_YOUT_L)
   AcZ = Wire.read() << 8 | Wire.read(); // 0x3F (ACCEL_ZOUT_H) & 0x40 (ACCEL_ZOUT_L)
 }

