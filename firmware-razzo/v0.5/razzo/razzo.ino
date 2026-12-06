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

int lettureAltezza[nLetture];
int indice = 0;
int mediaAltezza = 0;
int mediaPrecedente = 0;
int paracadute = 0;

void setup() {
  Serial.begin(9600);
  myServo.attach(8);
 
  
  while (!bmp.begin()) {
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
   Serial.println("Scrittura file avviata");
}
  
void loop() {
  int mediaAltezza = 0;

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