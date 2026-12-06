#include <Adafruit_BMP085.h>
#include <Servo.h>

#define SEA_LEVEL_PRESSURE 101325 // Pa
#define nLetture 3

Adafruit_BMP085 bmp;
Servo myServo;

int lettureAltezza[nLetture];
int indice = 0;
int mediaAltezza = 0;
int mediaPrecedente = 0;

void setup() {
  Serial.begin(9600);
  myServo.attach(8);
  
  while (!bmp.begin()) {
    Serial.println("Sensore non trovato!");
    delay(1000);
  }
}
  
void loop() {
  int mediaAltezza = 0;

  for(int i= 0; i< nLetture; i++){
    // lettureAltezza[i] = round(bmp.readAltitude(SEA_LEVEL_PRESSURE));
    mediaAltezza += round(bmp.readAltitude(SEA_LEVEL_PRESSURE));
   // delay(70);    
  }


  mediaAltezza = round(mediaAltezza / nLetture);
  
  Serial.println(mediaAltezza);
  Serial.println("media altezza" + String(mediaAltezza));

  if (mediaAltezza > mediaPrecedente ){
    mediaPrecedente = mediaAltezza;
  }

  if (mediaAltezza - mediaPrecedente + 1 < 0) {
    Serial.println("paracadute aperto");
    myServo.write(180);
  }

  delay(50);

  
}
