#include <Wire.h>
#include <Rocket.h>
#include <Servo.h>
#include <SPI.h>
#include <nRF24L01.h>
#include <RF24.h>

const int MPU_addr = 0x68; // I2C address of the MPU-6050
int16_t AcX, AcY, AcZ;
float ax = 0, ay = 0, az = 0;


int memoria = 0;
int Amp = 0;
int Pitch = 0;
int Roll = 0;

RF24 wireless(7, 8);
const byte address[6] = "00001";

Servo ServoX;
Servo ServoY; 
Servo ServoX1;
Servo ServoY1;
Servo Servopara; // paracadute 
Servo Servogambe; // gambe

void setup() {
  Serial.begin(9600);

  Wire.begin();
  Wire.beginTransmission(MPU_addr);
  Wire.write(0x6B);  // PWR_MGMT_1 register
  Wire.write(0);     // set to zero (wakes up the MPU-6050)
  Wire.endTransmission(true);

  wireless.begin();
  wireless.setChannel(125);
  wireless.openWritingPipe(address);
  wireless.setPALevel(RF24_PA_LOW);
  wireless.stopListening(); 

  ServoX.attach(2);
  ServoX1.attach(3);
  ServoY.attach(4);
  ServoY1.attach(5);
  Servopara.attach(6); //paracadute 
  Servogambe.attach(9); //gambe 

  Servopara.write(135);
  Servogambe.write(90);
}

void loop() {
  mpu_read();

  ax = (AcX - 2050) / 16384.00;
  ay = (AcY - 77) / 16384.00;
  az = (AcZ - 1947) / 16384.00;

  Amp = ComputeFallAcceleration(ax, ay, az, AcX, AcY, AcZ);
  Roll = FunctionsPitchRoll(AcX, AcY, AcZ);  
  Pitch = FunctionsPitchRoll(AcY, AcX, AcZ);

  int ServoRoll = map(Roll, -90, 90, 0, 179);
  int ServoPitch = map(Pitch, -90, 90, 179, 0);  
  
  bool result1 = wireless.write(&Pitch, sizeof(Pitch));
  bool result2 = wireless.write(&Roll, sizeof(Roll)); 
  
  ServoX.write(ServoRoll);
  ServoY.write(ServoPitch);
  ServoX1.write(ServoRoll);
  ServoY1.write(ServoPitch);

  if(isFreeFall(Amp, memoria) == true){
    memoria = 0;
    Serial.println("cado");
  }else{
    memoria = Amp;    
    Serial.println("non cado");
  }
  delay(100);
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