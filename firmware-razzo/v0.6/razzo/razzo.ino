#include <MPU6050_tockn.h> //scl =A5 / sda =A4 /vcc =5v / grn =grn
#include <Adafruit_BMP085.h>
#include <Servo.h>
#include <SPI.h>
#include <SD.h>

#define SEA_LEVEL_PRESSURE 101325 // Pa
#define nLetture 3
#define PIN_SD 4
#define FILE_NAME "servo.txt"

Adafruit_BMP085 bmp;
Servo myServo;
File file;
Servo servo1;  
Servo servo2;
Servo servo3;
Servo servo4;


int lettureAltezza[nLetture];
int indice = 0;
int mediaAltezza = 0;
int mediaPrecedente = 0;
int paracadute = 0;

int servopin1 = 7;  
int servopin2 = 8;
int servopin3 = 9;
int servopin4 = 10;
long timer = 0;
int pos = 0;

MPU6050 mpu6050(Wire);

void setup() {
  Serial.begin(9600);
  myServo.attach(8);

  Wire.begin();
  mpu6050.begin();
  mpu6050.calcGyroOffsets(true);

  servo1.attach(servopin1);   
  servo2.attach(servopin2);
  servo3.attach(servopin3);
  servo4.attach(servopin4);
  
  /*while (!bmp.begin()) {
    Serial.println("Sensore non trovato!");
    delay(1000);
  }
  
  if(!SD.begin(PIN_SD)){
    Serial.println("Errore: SD non trovata.");
    while(true);
  } else {
    Serial.println("SD OK!");
  }
   file = SD.open(FILE_NAME, O_WRITE);
   Serial.println("Scrittura file avviata");*/
}
  
void loop() {
  int mediaAltezza = 0;
  mpu6050.update();

  if(millis() - timer > 1000){
    Serial.print("angleX : ");            // print 
    Serial.print(mpu6050.getAngleX());
    Serial.print("  angleY : ");
    Serial.println(mpu6050.getAngleY());

    timer = millis();

  }
      
  if( mpu6050.getAngleX() == -1<0< 1){                  
   servo2.write(90);    //set to 90 degrees
    }
   servo2.write(90 - mpu6050.getAngleY()); //unstable angle
   
   if( mpu6050.getAngleX() == 0){
      servo1.write(90); //set to 90 degrees
    }
   servo1.write(90 + mpu6050.getAngleY()); //unstable angle
       //y-axis / pitch 
   if(mpu6050.getAngleY() == 0){        
    servo3.write(90);//set to 90 degrees
    }
    servo3.write(90 +mpu6050.getAngleX()); //unstable angle
    
   if(mpu6050.getAngleY() == 0){
    servo4.write(90); //set to 90 degrees
    }
    servo4.write(90 - mpu6050.getAngleX());//unstable angle
  
  for(int i= 0; i< nLetture; i++){
    mediaAltezza += round(bmp.readAltitude(SEA_LEVEL_PRESSURE));   
  }

mediaAltezza = round(mediaAltezza / nLetture);
  
file.println(mediaAltezza);
file.println("media altezza" + String(mediaAltezza));
 
  if (mediaAltezza > mediaPrecedente ){
    mediaPrecedente = mediaAltezza;
  }

  if (mediaAltezza - mediaPrecedente + 1 < 0) {
    file.println("paracadute aperto");
    myServo.write(180);
    paracadute++;      
  }
  if (paracadute == 1){
   file.close();
  }  

  delay(50);

}