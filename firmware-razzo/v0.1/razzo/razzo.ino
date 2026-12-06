#include <Adafruit_BMP085.h>
#include <Servo.h>

#define SEA_LEVEL_PRESSURE 101220 // Pa
#define nLetture 4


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
  float t = bmp.readTemperature();
  float p = bmp.readPressure() / 100.0;
  int altezze[nLetture];
  
  for (int i = 0; i <nLetture; i++) {
    altezze[i] = round(bmp.readAltitude(SEA_LEVEL_PRESSURE));
  }
  
  int mediaAltezza = compute_mean(altezze);

  Serial.println("Media ultime letture: " + String(mediaAltezza) + " m");
 // Serial.println("Temperatura: " + String(t) + " °C");
 // Serial.println("Pressione: " + String(p) + " hPa");
 // Serial.println("Altitudine: " + String(altezza) + " m");
  delay(100);

if (mediaAltezza - mediaPrecedente + 1 < 0) {
   Serial.println("ciao");
   myServo.write(180);
  } 
  if (mediaAltezza > mediaPrecedente){
    mediaPrecedente = mediaAltezza;
  }
}

int compute_mean(int vector[nLetture]) {

  float mean = 0;
  for (int i = 0; i < nLetture; i++) {
    mean += vector[i];
  }
  mean /= nLetture;
  return round(mean);
}
