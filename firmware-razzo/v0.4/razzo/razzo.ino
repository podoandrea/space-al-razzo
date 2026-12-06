#include <MPU6050.h>
#include <Servo.h>
#include <Wire.h>

MPU6050 mpu;

int servopin1 = 10;  // Servo pin
int servopin2 = 9;
int servopin3 = 8;
int servopin4 = 7;
int servopin5 = 6;   // paracadute

Servo servo1;  // Servo object
Servo servo2;
Servo servo3;
Servo servo4;
Servo servo5;  

int pos = 0;  // position

long timer = 0;
float tmp = 0;
bool isFlying = false;
bool paracadute = false;

boolean freefallDetected = false;
int freefallBlinkCount = 0;

void setup() {
  Serial.begin(9600);

  servo5.write(90); 

  servo1.attach(servopin1);  //attach object to pin
  servo2.attach(servopin2);
  servo3.attach(servopin3);
  servo4.attach(servopin4);
  servo5.attach(servopin5);

  Serial.println("Initialize MPU6050");

  while(!mpu.begin(MPU6050_SCALE_2000DPS, MPU6050_RANGE_16G))
  {
    Serial.println("Could not find a valid MPU6050 sensor, check wiring!");
    delay(500);
  }


  mpu.setAccelPowerOnDelay(MPU6050_DELAY_3MS);
  
  mpu.setIntFreeFallEnabled(true);
  mpu.setIntZeroMotionEnabled(false);
  mpu.setIntMotionEnabled(false);
  
  mpu.setDHPFMode(MPU6050_DHPF_5HZ);

  mpu.setFreeFallDetectionThreshold(100);  //100
  mpu.setFreeFallDetectionDuration(2);	
 
  attachInterrupt(0, doInt, RISING);

  mpu.calibrateGyro();

  // Set threshold sensivty. Default 3.
  // If you don't want use threshold, comment this line or set 0.
  // mpu.setThreshold(3);
  
}

void doInt()
{
  freefallDetected = true;  
}

void loop()
{
  /* if (millis() - timer > 1000 && paracadute == false) {
    stabilizer();
    timer = millis();
  }*/

  if (millis() - timer >1000 && paracadute == false) {
    stabilizer();
    timer = millis();
  }
  

  Vector rawAccel = mpu.readRawAccel();
  Activites act = mpu.readActivites();

  //Serial.print(paracadute);
  //Serial.print("\n");

  if (act.isFreeFall == 1) {
    paracadute = true;
    Serial.println("aperto ");
    servo5.write(180);     
    servo1.write(180);
    servo2.write(180); 
    servo3.write(180); 
    servo4.write(180); 
    delay(5000);
    paracadute = false;
    freefallDetected = false;
    servo5.write(90);  
  }  
}


void stabilizer() {
  //x-axis / roll
  Vector rawGyro = mpu.readRawGyro(); //
  Vector normGyro = mpu.readNormalizeGyro();  

  Serial.print("\n");

  if (normGyro.XAxis == -1 < 0 < 1) {
    servo2.write(90);  //set to 90 degrees
  }
  servo2.write(90 - normGyro.YAxis);  //unstable angle

  if (normGyro.XAxis == 0) {
    servo1.write(90);  //set to 90 degrees
  }
  servo1.write(90 + normGyro.YAxis);  //unstable angle

  if (normGyro.YAxis == 0) {
    servo3.write(90);  //set to 90 degrees
  }
  servo3.write(90 + normGyro.XAxis);  //unstable angle

  if (normGyro.YAxis == 0) {
    servo4.write(90);  //set to 90 degrees
  }
  servo4.write(90 - normGyro.XAxis);  //unstable angle

  Serial.print(normGyro.XAxis);
  Serial.print(",");  
  Serial.println(normGyro.YAxis);
}

  
