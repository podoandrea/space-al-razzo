// prova_ogiva.ino - prova sul banco dello sgancio del paracadute
// ----------------------------------------------------------------
// Solo il servo dell'ogiva, sullo stesso pin del razzo (D5).
// Si comanda dal Monitor seriale (115200 baud, "Nuova riga"):
//
//   a        apri  (OGIVA_LIBERA)   -> l'ogiva deve uscire da sola
//   c        chiudi (OGIVA_BLOCCATA) -> la squadretta entra nella fessura del dente
//   + / -    sposta di 1 grado (per trovare gli angoli giusti)
//   90       un numero da 0 a 180 porta il servo a quell'angolo
//   b        salva l'angolo attuale come BLOCCATA
//   l        salva l'angolo attuale come LIBERA
//   t        prova di lancio: conto alla rovescia di 5 s e poi apre
//   s        stato
//
// All'accensione il servo va in LIBERA: si monta l'ogiva (prima il gancio,
// poi si abbassa il lato del servo) e si chiude con "c".
// Gli angoli trovati con b / l vanno copiati in arduino/razzo/razzo.ino.

#include <Servo.h>

const int PIN_SERVO = 5;

int ogivaBloccata = 45;   // come OGIVA_BLOCCATA nel firmware del razzo
int ogivaLibera = 135;    // come OGIVA_LIBERA
int angolo = 0;

Servo servo;

void vai(int nuovo) {
  angolo = constrain(nuovo, 0, 180);
  servo.write(angolo);
  Serial.print(F("Servo a "));
  Serial.print(angolo);
  Serial.println(F(" gradi"));
}

void stato() {
  Serial.println();
  Serial.print(F("Angolo attuale: "));
  Serial.println(angolo);
  Serial.print(F("BLOCCATA = "));
  Serial.print(ogivaBloccata);
  Serial.print(F("   LIBERA = "));
  Serial.println(ogivaLibera);
  Serial.println(F("Da copiare in razzo.ino:"));
  Serial.print(F("  const int OGIVA_BLOCCATA = "));
  Serial.print(ogivaBloccata);
  Serial.println(F(";"));
  Serial.print(F("  const int OGIVA_LIBERA = "));
  Serial.print(ogivaLibera);
  Serial.println(F(";"));
  Serial.println();
}

void aiuto() {
  Serial.println(F("Comandi: a apri | c chiudi | + / - un grado | 0-180 angolo"));
  Serial.println(F("         b salva BLOCCATA | l salva LIBERA | t prova lancio | s stato"));
}

void provaLancio() {
  if (angolo != ogivaBloccata) {
    Serial.println(F("Prima chiudi l'ogiva con c"));
    return;
  }
  Serial.println(F("Prova di lancio: apro tra 5 s (invia un carattere per annullare)"));
  for (int s = 5; s > 0; s--) {
    Serial.println(s);
    unsigned long inizio = millis();
    while (millis() - inizio < 1000) {
      if (Serial.available()) {
        while (Serial.available()) Serial.read();
        Serial.println(F("Annullato"));
        return;
      }
    }
  }
  unsigned long t0 = micros();
  vai(ogivaLibera);
  Serial.print(F("APERTO (comando dato in "));
  Serial.print(micros() - t0);
  Serial.println(F(" us). L'ogiva deve aprirsi a coperchio e uscire da sola."));
}

void setup() {
  Serial.begin(115200);
  servo.attach(PIN_SERVO);
  vai(ogivaLibera);
  Serial.println(F("--- Prova ogiva SPACE AL ---"));
  Serial.println(F("Servo in LIBERA: monta l'ogiva (prima il gancio, poi il lato del servo) e invia c"));
  aiuto();
}

void loop() {
  if (!Serial.available()) return;
  String riga = Serial.readStringUntil('\n');
  riga.trim();
  if (riga.length() == 0) return;

  char c = riga.charAt(0);
  if (isDigit(c)) {
    vai(riga.toInt());
  } else if (c == 'a' || c == 'A') {
    vai(ogivaLibera);
  } else if (c == 'c' || c == 'C') {
    vai(ogivaBloccata);
  } else if (c == '+') {
    vai(angolo + 1);
  } else if (c == '-') {
    vai(angolo - 1);
  } else if (c == 'b' || c == 'B') {
    ogivaBloccata = angolo;
    Serial.println(F("Salvato come BLOCCATA"));
    stato();
  } else if (c == 'l' || c == 'L') {
    ogivaLibera = angolo;
    Serial.println(F("Salvato come LIBERA"));
    stato();
  } else if (c == 't' || c == 'T') {
    provaLancio();
  } else if (c == 's' || c == 'S') {
    stato();
  } else {
    aiuto();
  }
}
