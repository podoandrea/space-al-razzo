#include <Wire.h>
#include <Servo.h>
#include <SPI.h>
#include <RF24.h>

const int MPU_addr = 0x68; // I2C address of the MPU-6050
int16_t AcX, AcY, AcZ, Tmp, GyX, GyY, GyZ;
float ax = 0, ay = 0, az = 0, gx = 0, gy = 0, gz = 0;

struct SensorData {
  int32_t Pitch;
  int32_t Roll;
  int32_t altitudine = 0; // per ora non infunzione l hardware
  int paracadute = 0;
  int Amp = 0;
};

RF24 radio(9, 10);
const byte address[6] = "ABCDE";
bool trustVector = false;

Servo ServoX;
Servo ServoY; 
Servo ServoX1;
Servo ServoY1;
Servo Servopara; // paracadute 
Servo Servogambe; // gambe per ora non infinzione l hardware 

SensorData data;

int memoria = 0;

void setup() {
  Serial.begin(9600);
  
  radio.begin();
  radio.setChannel(100);
  radio.setPALevel(RF24_PA_MIN);
  radio.setDataRate(RF24_250KBPS);
  radio.openWritingPipe(address);
  radio.stopListening();
      
  Wire.begin();
  Wire.beginTransmission(MPU_addr);
  Wire.write(0x6B);  // PWR_MGMT_1 register
  Wire.write(0);     // set to zero (wakes up the MPU-6050)
  Wire.endTransmission(true);
  
  ServoX.attach(8);
  //ServoX1.attach(6);
  ServoY.attach(7);
  //ServoY1.attach(5);
  Servopara.attach(5); //paracadute 
  //Servogambe.attach(); //gambe 

  Servopara.write(135);
  Servogambe.write(90);
}

void loop() {   
  mpu_read();
  ax = (AcX - 2050) / 16384.00;
  ay = (AcY - 77) / 16384.00;
  az = (AcZ - 1947) / 16384.00;
  gx = (GyX + 270) / 131.07;
  gy = (GyY - 351) / 131.07;
  gz = (GyZ + 136) / 131.07;
  
  // calculating Amplitute vactor for 3 axis
  float Raw_Amp = pow(pow(ax, 2) + pow(ay, 2) + pow(az, 2), 0.5);
  data.Amp = Raw_Amp * 10;

  data.Roll = FunctionsPitchRoll(AcX, AcY, AcZ);   //Calcolo angolo Roll
  data.Pitch = FunctionsPitchRoll(AcY, AcX, AcZ);  //Calcolo angolo Pitch
  
  int ServoRoll = map(data.Roll, -90, 90, 0, 179);
  int ServoPitch = map(data.Pitch, -90, 90, 179, 0);   

  if (trustVector == true){// controllo per trust vector 
    ServoX.write(ServoRoll);
    ServoY.write(ServoPitch);
  }
  /*Serial.println(ServoRoll);
  Serial.println(ServoPitch);*/

  Serial.println(data.Amp);
  
  bool result1 = radio.write(&data, sizeof(data));

  if (result1) {
    Serial.println("Comunicazione inviata correttamente");
  } else {
    Serial.println("Errore: messaggio non ricevuto");
  }
  Serial.println("");

  Serial.println(String("PITCH =") + data.Pitch);
  Serial.println(String("ROLL =") + data.Roll);
  Serial.println(trustVector);

    //aggiunta per ottimizare il trustvector cosi da evitare che funzioni quando sta sulla base di lancio e non è necessario il suo movimento 
  if(data.Amp > 10){// 3 è una prova da verificare con raccolta dati
    trustVector = true;
  }
  if(data.Amp - memoria > 0){    
    memoria = data.Amp;
  }else if(data.Amp - memoria < -9){
    delay(500);
      if(data.Amp - memoria < -3){
      Serial.println("cado!!");
      Servopara.write(180);
      Servogambe.write(-180);
      data.paracadute = 1;
      delay(1000);
      data.paracadute = 0;
      Servopara.write(90);
      Servogambe.write(90);
      memoria = 0;
      trustVector = false;
    }
  }
  delay(100);// preferibile 100
}

void mpu_read() {
  Wire.beginTransmission(MPU_addr);
  Wire.write(0x3B);  // starting with register 0x3B (ACCEL_XOUT_H)
  Wire.endTransmission(false);
  Wire.requestFrom(MPU_addr, 14, true); // request a total of 14 registers
  AcX = Wire.read() << 8 | Wire.read(); // 0x3B (ACCEL_XOUT_H) & 0x3C (ACCEL_XOUT_L)
  AcY = Wire.read() << 8 | Wire.read(); // 0x3D (ACCEL_YOUT_H) & 0x3E (ACCEL_YOUT_L)
  AcZ = Wire.read() << 8 | Wire.read(); // 0x3F (ACCEL_ZOUT_H) & 0x40 (ACCEL_ZOUT_L)
  Tmp = Wire.read() << 8 | Wire.read(); // 0x41 (TEMP_OUT_H) & 0x42 (TEMP_OUT_L)
  GyX = Wire.read() << 8 | Wire.read(); // 0x43 (GYRO_XOUT_H) & 0x44 (GYRO_XOUT_L)
  GyY = Wire.read() << 8 | Wire.read(); // 0x45 (GYRO_YOUT_H) & 0x46 (GYRO_YOUT_L)
  GyZ = Wire.read() << 8 | Wire.read(); // 0x47 (GYRO_ZOUT_H) & 0x48 (GYRO_ZOUT_L)
}

double FunctionsPitchRoll(double A, double B, double C) {
double DatoA, DatoB, Value;
DatoA = A;
DatoB = (B * B) + (C * C);
DatoB = sqrt(DatoB);

Value = atan2(DatoA, DatoB);
Value = Value * 180 / 3.14;

return (int)Value;
} 
