#include <Wire.h>
#include <Servo.h>
#include <SPI.h>
#include <RF24.h>

// =====================================================================
// v1.5: altimetro MS5611 (scheda GY-63) al posto del BMP180, letto senza
// librerie; paracadute all'apogeo; nessun delay() che blocca il razzo;
// "paracadute = 1" resta attivo fino allo spegnimento.
// v1.6: - l'ogiva si apre e si chiude dalla valigetta: il comando arriva
//         nella risposta (ACK) della radio, nessun pacchetto in piu';
//       - all'accensione il servo e' in LIBERA: si monta l'ogiva e la si
//         blocca dalla valigetta (tasto B) o dalla seriale (c);
//       - apogeo dall'ACCELEROMETRO: la velocita' si ricava integrando
//         l'accelerazione lungo l'asse del razzo; quando torna a zero il
//         razzo e' in cima. L'ALTIMETRO resta come ridondanza (apre lui se
//         vede la discesa prima) e c'e' sempre il tempo di sicurezza.
// =====================================================================

const int MPU_addr = 0x68;
int16_t AcX, AcY, AcZ, Tmp, GyX, GyY, GyZ;
float ax = 0, ay = 0, az = 0, gx = 0, gy = 0, gz = 0;

// v1.4: accelerometro a +-16 g (prima +-2 g: in spinta si saturava)
const float LSB_PER_G = 2048.0;   // MPU6050 a +-16 g
// Offset di calibrazione in g (gli stessi di v1.3: 2050, 77, 1947 a +-2 g)
const float OFFSET_AX = 2050 / 16384.0;
const float OFFSET_AY = 77 / 16384.0;
const float OFFSET_AZ = 1947 / 16384.0;

// Bit del campo "stato": la valigetta controlla i sensori
const int32_t STATO_MPU_OK  = 1;     // MPU6050 risponde
const int32_t STATO_BARO_OK = 2;     // altimetro trovato all'accensione (v1.5: MS5611)
const int32_t STATO_LANCIO  = 4;     // v1.5: lancio rilevato
const int32_t STATO_APOGEO  = 8;     // v1.5: paracadute aperto dall'apogeo del barometro
const int32_t STATO_OGIVA_LIBERA = 16;  // v1.6: servo in posizione LIBERA
const int32_t STATO_APOGEO_ACC   = 32;  // v1.6: paracadute aperto dall'accelerometro
const int32_t STATO_ACC_SATURO   = 64;  // v1.6: in spinta l'accelerometro ha superato 16 g
const int32_t STATO_V14     = 0x80;  // presente da v1.4 (0 = firmware vecchio)
const int32_t VERSIONE      = 16;    // v1.6: nei bit 8-15 del campo stato

// ← AGGIUNTO v1.5: paracadute all'apogeo
const float DISCESA_APOGEO_M = 1.0;        // apre quando la quota scende 1 m sotto il massimo
const unsigned long ATTESA_MIN_MS = 1000;  // mai prima di 1 s dal lancio
const unsigned long SICUREZZA_MS = 6000;   // in ogni caso dopo 6 s dal lancio
const int32_t SOGLIA_LANCIO_AMP = 30;      // lancio = oltre 3 g per 3 letture di fila...
const float SOGLIA_LANCIO_ALT_M = 5.0;     // ...oppure oltre 5 m di quota

// ← AGGIUNTO v1.6: apogeo dall'accelerometro
const float G = 9.81;
const float V_MIN_APOGEO = 5.0;    // m/s: prima il razzo deve aver preso velocita'
const float SATURAZIONE_G = 15.8;  // un asse oltre questo valore = MPU6050 saturo

// ← AGGIUNTO v1.6: comandi dalla valigetta (nell'ACK della radio, 4 byte)
//   'S' 'P' comando sequenza  - la sequenza cambia a ogni comando nuovo
const uint8_t CMD_NESSUNO = 0;
const uint8_t CMD_CHIUDI  = 1;     // blocca l'ogiva (solo a terra, prima del lancio)
const uint8_t CMD_APRI    = 2;     // libera l'ogiva (in volo vale come paracadute)
const float CHIUDI_MAX_ALT_M = 3.0;   // sopra questa quota CHIUDI non viene eseguito

// ← v1.5: sgancio a gancio (modelli-3d/sgancio_paracadute). La squadretta del
// servo entra nella fessura del dente dell'ogiva e la blocca; all'apogeo ruota
// di 90 gradi verso il centro della baia e la libera: la molla spinge fuori tutto.
// Regola i due angoli montando la squadretta: a OGIVA_BLOCCATA deve stare nella
// fessura del dente, a OGIVA_LIBERA deve essere uscita verso il centro.
const int OGIVA_BLOCCATA = 45;
const int OGIVA_LIBERA = 135;

// ← AGGIUNTO: quanto velocemente il riferimento di pressione segue la deriva a terra
const float RIF_SEGUI = 0.003;

struct __attribute__((packed)) SensorData {
  int32_t Pitch;
  int32_t Roll;
  int32_t altitudine;
  int32_t paracadute;
  int32_t Amp;
  int32_t stato;    // ← AGGIUNTO v1.4: bit STATO_* (pacchetto da 24 byte)
};

RF24 radio(9, 10);
const byte address[6] = "ABCDE";
bool trustVector = false;

Servo ServoX;
Servo ServoY;
Servo Servopara;

SensorData data;
bool mpuOk = false;

// ← AGGIUNTO v1.5: stato del volo
bool lanciato = false;
bool paracaduteAperto = false;
bool apogeoBaro = false;
bool apogeoAcc = false;        // v1.6
bool ogivaLibera = true;       // v1.6: all'accensione il servo e' in LIBERA
uint8_t ultimaSequenza = 0;    // v1.6: ultimo comando eseguito

// ← AGGIUNTO v1.6: asse del razzo (direzione della gravita' vista in rampa) e velocita'
float asseX = 0, asseY = 0, asseZ = 1;
float velocita = 0, velMassima = 0;
bool accSaturo = false;
unsigned long tIntegra = 0;
int contaSpinta = 0;
float altMassima = 0;
unsigned long tLancio = 0, tRadio = 0, tSeriale = 0;
bool ultimoTxOk = false;

// ← AGGIUNTO v1.5: MS5611 letto direttamente (datasheet MEAS AN520)
uint8_t msIndirizzo = 0;
uint16_t msC[8];
bool msOk = false;
int msFase = 0;              // 0 = pressione in conversione, 1 = temperatura
unsigned long msInizio = 0;
uint32_t msD1 = 0, msD2 = 0;
unsigned int msContaPressioni = 0;
float pressioneRif = 0;      // Pa, all'accensione: e' la quota zero
float altFiltrata = 0;       // m sopra il punto di accensione

void setup() {
  Serial.begin(9600);

  radio.begin();
  radio.setChannel(100);
  radio.setPALevel(RF24_PA_MIN);
  radio.setDataRate(RF24_250KBPS);
  radio.setRetries(2, 5);   // v1.5: se nessuno risponde, non blocca il razzo per 45 ms
  radio.enableDynamicPayloads();   // v1.6: serve per ricevere i comandi nell'ACK
  radio.enableAckPayload();
  radio.openWritingPipe(address);
  radio.stopListening();

  Wire.begin();
  Wire.setClock(400000);    // v1.5: I2C veloce (MPU6050 e MS5611 lo supportano)
  Wire.beginTransmission(MPU_addr);
  Wire.write(0x6B);
  Wire.write(0);
  mpuOk = (Wire.endTransmission(true) == 0);   // 0 = l'MPU6050 ha risposto

  // v1.4: fondo scala accelerometro +-16 g (registro ACCEL_CONFIG)
  Wire.beginTransmission(MPU_addr);
  Wire.write(0x1C);
  Wire.write(0x18);
  Wire.endTransmission(true);

  // ← AGGIUNTO v1.5: MS5611 e quota zero (media di 16 letture)
  msOk = ms_inizia();
  if (msOk) {
    msD2 = ms_leggi_bloccante(0x58);
    float somma = 0;
    for (int i = 0; i < 16; i++) {
      somma += ms_pressione(ms_leggi_bloccante(0x48), msD2);
    }
    pressioneRif = somma / 16;
    ms_comando(0x48);
    msFase = 0;
    msInizio = millis();
    Serial.print("MS5611 OK, pressione ");
    Serial.print(pressioneRif / 100.0);
    Serial.println(" hPa");
  } else {
    Serial.println("MS5611 ERRORE");
  }

  ServoX.attach(8);
  ServoY.attach(7);
  Servopara.attach(5);

  // v1.6: si parte in LIBERA, cosi' si puo' montare l'ogiva; la si blocca
  // dalla valigetta (tasto B) o dalla seriale (c)
  Servopara.write(OGIVA_LIBERA);
  data.altitudine = 0;
  data.paracadute = 0;
  data.Amp        = 0;
  data.stato      = 0;

  Serial.print("Dimensione struct: ");
  Serial.println(sizeof(data)); // deve stampare 24
  Serial.println("v1.6: ogiva LIBERA. Montala e bloccala: tasto B sulla valigetta o 'c' qui");
}

void loop() {
  unsigned long adesso = millis();

  mpuOk = mpu_read();
  ax = AcX / LSB_PER_G - OFFSET_AX;
  ay = AcY / LSB_PER_G - OFFSET_AY;
  az = AcZ / LSB_PER_G - OFFSET_AZ;
  gx = (GyX + 270)  / 131.07;
  gy = (GyY - 351)  / 131.07;
  gz = (GyZ + 136)  / 131.07;

  float Raw_Amp = pow(pow(ax,2) + pow(ay,2) + pow(az,2), 0.5);
  data.Amp   = Raw_Amp * 10;
  data.Roll  = FunctionsPitchRoll(AcX, AcY, AcZ);
  data.Pitch = FunctionsPitchRoll(AcY, AcX, AcZ);

  // ← v1.5: quota dall'MS5611 (in cm)
  ms_aggiorna();
  // ← CORRETTO: riga ripristinata + mai negativa (il rumore a terra non scende sotto 0)
  data.altitudine = msOk ? (int32_t)(max(0.0f, altFiltrata) * 100) : 0;

  // ← v1.6: in rampa la gravita' indica l'asse del razzo (media lenta)
  if (!lanciato && mpuOk && Raw_Amp > 0.8 && Raw_Amp < 1.2) {
    asseX += 0.02 * (ax / Raw_Amp - asseX);
    asseY += 0.02 * (ay / Raw_Amp - asseY);
    asseZ += 0.02 * (az / Raw_Amp - asseZ);
  }

  // ← v1.5: lancio vero (prima la stabilizzazione partiva gia' in rampa, Amp > 1 g)
  if (!lanciato) {
    contaSpinta = (data.Amp > SOGLIA_LANCIO_AMP) ? contaSpinta + 1 : 0;
    if (contaSpinta >= 3 || (msOk && altFiltrata > SOGLIA_LANCIO_ALT_M)) {
      lanciato = true;
      tLancio = adesso;
      altMassima = altFiltrata;
      trustVector = true;
      float n = sqrt(asseX * asseX + asseY * asseY + asseZ * asseZ);
      if (n > 0.5) { asseX /= n; asseY /= n; asseZ /= n; }
      velocita = 0;
      velMassima = 0;
      tIntegra = micros();
      Serial.println("LANCIO!");
    }
  }

  // ← v1.6: velocita' lungo l'asse = integrale di (accelerazione misurata - 1 g)
  if (lanciato && !paracaduteAperto && mpuOk) {
    unsigned long ora = micros();
    float dt = (ora - tIntegra) / 1000000.0;
    tIntegra = ora;
    if (dt > 0 && dt < 0.05) {
      float lungoAsse = ax * asseX + ay * asseY + az * asseZ;   // in g
      velocita += (lungoAsse - 1.0) * G * dt;
      velMassima = max(velMassima, velocita);
    }
    if (fabs(ax) > SATURAZIONE_G || fabs(ay) > SATURAZIONE_G || fabs(az) > SATURAZIONE_G) {
      accSaturo = true;   // la spinta e' stata sottostimata: la velocita' e' troppo bassa
    }
  }

  // ← v1.6: paracadute all'apogeo. Primo: accelerometro (velocita' tornata a 0).
  // Ridondanza: altimetro (quota 1 m sotto il massimo). Sempre: tempo di sicurezza.
  // Se in spinta l'accelerometro e' andato oltre 16 g la sua velocita' e' sottostimata
  // (aprirebbe troppo presto): allora decide l'altimetro, se c'e'.
  if (lanciato && !paracaduteAperto) {
    bool dopoAttesa = adesso - tLancio > ATTESA_MIN_MS;
    if (msOk && altFiltrata > altMassima) {
      altMassima = altFiltrata;
    }
    bool usaAcc = mpuOk && !(accSaturo && msOk);
    if (usaAcc && dopoAttesa && velMassima > V_MIN_APOGEO && velocita <= 0) {
      apogeoAcc = true;
      apri_paracadute(adesso);
    } else if (msOk && dopoAttesa && altFiltrata < altMassima - DISCESA_APOGEO_M) {
      apogeoBaro = true;
      apri_paracadute(adesso);
    } else if (adesso - tLancio > SICUREZZA_MS) {
      apri_paracadute(adesso);
    }
  }

  int ServoRoll  = map(data.Roll,  -90, 90,   0, 179);
  int ServoPitch = map(data.Pitch, -90, 90, 179,   0);

  if (trustVector) {
    ServoX.write(ServoRoll);
    ServoY.write(ServoPitch);
  }

  data.stato = STATO_V14 | (VERSIONE << 8)
             | (mpuOk ? STATO_MPU_OK : 0) | (msOk ? STATO_BARO_OK : 0)
             | (lanciato ? STATO_LANCIO : 0) | (apogeoBaro ? STATO_APOGEO : 0)
             | (ogivaLibera ? STATO_OGIVA_LIBERA : 0) | (apogeoAcc ? STATO_APOGEO_ACC : 0)
             | (accSaturo ? STATO_ACC_SATURO : 0);

  // ← v1.5: radio 10 volte al secondo, seriale 5 volte (il resto del ciclo gira veloce)
  if (adesso - tRadio >= 100) {
    tRadio = adesso;
    ultimoTxOk = radio.write(&data, sizeof(data));
    // v1.6: la valigetta mette i comandi nella risposta al pacchetto
    while (ultimoTxOk && radio.available()) {
      uint8_t comando[32];
      uint8_t lunghezza = radio.getDynamicPayloadSize();
      if (lunghezza < 1 || lunghezza > 32) {
        radio.flush_rx();
        break;
      }
      radio.read(comando, lunghezza);
      if (lunghezza >= 4 && comando[0] == 'S' && comando[1] == 'P') {
        esegui_comando(comando[2], comando[3], adesso);
      }
    }
  }

  // v1.6: gli stessi comandi dalla seriale, per le prove senza valigetta
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 'c' || c == 'C') esegui_comando(CMD_CHIUDI, 0, adesso);
    if (c == 'a' || c == 'A') esegui_comando(CMD_APRI, 0, adesso);
  }
  if (adesso - tSeriale >= 200) {
    tSeriale = adesso;
    Serial.print("PITCH=");      Serial.print(data.Pitch);
    Serial.print("  ROLL=");     Serial.print(data.Roll);
    Serial.print("  AMP=");      Serial.print(data.Amp);
    Serial.print("  PARA=");     Serial.print(data.paracadute);
    Serial.print("  ALT=");      Serial.print(data.altitudine);
    Serial.print("cm  MPU=");    Serial.print(mpuOk ? "OK" : "ERR");
    Serial.print("  BARO=");     Serial.print(msOk ? "OK" : "ERR");
    Serial.print("  OGIVA=");    Serial.print(ogivaLibera ? "LIBERA" : "BLOCCATA");
    if (lanciato) {
      Serial.print("  V=");      Serial.print(velocita, 1);
    }
    Serial.print("  TX=");       Serial.println(ultimoTxOk ? "OK" : "FAIL");
  }
}

// ← v1.5: apertura del paracadute (una sola volta, segnale che resta a 1)
void apri_paracadute(unsigned long adesso) {
  Servopara.write(OGIVA_LIBERA);   // libera l'ogiva: la molla stampata la spinge fuori
  ogivaLibera = true;
  paracaduteAperto = true;
  data.paracadute = 1;
  trustVector = false;
  tRadio = 0;   // il prossimo pacchetto parte subito
  if (apogeoAcc) {
    Serial.println("PARACADUTE: apogeo dall'accelerometro");
  } else if (apogeoBaro) {
    Serial.println("PARACADUTE: apogeo dall'altimetro");
  } else {
    Serial.println("PARACADUTE: comando o sicurezza");
  }
}

// ← AGGIUNTO v1.6: comando dalla valigetta (sequenza 0 = dalla seriale, sempre eseguito)
void esegui_comando(uint8_t comando, uint8_t sequenza, unsigned long adesso) {
  if (comando == CMD_NESSUNO || (sequenza != 0 && sequenza == ultimaSequenza)) {
    return;
  }
  if (sequenza != 0) {
    ultimaSequenza = sequenza;
  }
  if (comando == CMD_APRI) {
    if (lanciato && !paracaduteAperto) {
      apri_paracadute(adesso);          // in volo: e' l'apertura del paracadute
    } else {
      Servopara.write(OGIVA_LIBERA);
      ogivaLibera = true;
      Serial.println("COMANDO: ogiva LIBERA");
    }
  } else if (comando == CMD_CHIUDI) {
    // mai in volo: solo prima del lancio e con il razzo a terra
    if (lanciato || (msOk && altFiltrata > CHIUDI_MAX_ALT_M)) {
      Serial.println("COMANDO CHIUDI rifiutato: razzo gia' lanciato");
      return;
    }
    Servopara.write(OGIVA_BLOCCATA);
    ogivaLibera = false;
    Serial.println("COMANDO: ogiva BLOCCATA");
  }
  tRadio = 0;   // la valigetta vede subito il nuovo stato
}

// Ritorna false se l'MPU6050 non risponde (v1.4)
bool mpu_read() {
  Wire.beginTransmission(MPU_addr);
  Wire.write(0x3B);
  Wire.endTransmission(false);
  // cast espliciti: evitano l'avviso "ambiguous" di Wire.h sulla Nano Every
  if (Wire.requestFrom((uint8_t)MPU_addr, (size_t)14, true) != 14) {
    return false;
  }
  AcX = Wire.read() << 8 | Wire.read();
  AcY = Wire.read() << 8 | Wire.read();
  AcZ = Wire.read() << 8 | Wire.read();
  Tmp = Wire.read() << 8 | Wire.read();
  GyX = Wire.read() << 8 | Wire.read();
  GyY = Wire.read() << 8 | Wire.read();
  GyZ = Wire.read() << 8 | Wire.read();
  return true;
}

double FunctionsPitchRoll(double A, double B, double C) {
  double DatoB = sqrt(B*B + C*C);
  double Value = atan2(A, DatoB) * 180 / 3.14;
  return (int)Value;
}

// =====================================================================
// MS5611 (scheda GY-63) - v1.5
// =====================================================================
bool ms_comando(uint8_t comando) {
  Wire.beginTransmission(msIndirizzo);
  Wire.write(comando);
  return Wire.endTransmission() == 0;
}

uint32_t ms_leggi_adc() {
  ms_comando(0x00);
  if (Wire.requestFrom(msIndirizzo, (size_t)3, true) != 3) {
    return 0;
  }
  uint32_t v = Wire.read();
  v = (v << 8) | Wire.read();
  v = (v << 8) | Wire.read();
  return v;
}

uint32_t ms_leggi_bloccante(uint8_t comando) {
  ms_comando(comando);
  delay(10);   // conversione OSR 4096: 9 ms (solo in setup)
  return ms_leggi_adc();
}

// Controllo CRC dei coefficienti: conferma che il sensore e' davvero un MS5611
uint8_t ms_crc4(uint16_t prom[8]) {
  uint16_t resto = 0;
  uint16_t salvato = prom[7];
  prom[7] = prom[7] & 0xFF00;
  for (int i = 0; i < 16; i++) {
    if (i % 2 == 1) {
      resto ^= prom[i >> 1] & 0x00FF;
    } else {
      resto ^= prom[i >> 1] >> 8;
    }
    for (int b = 8; b > 0; b--) {
      resto = (resto & 0x8000) ? (resto << 1) ^ 0x3000 : (resto << 1);
    }
  }
  prom[7] = salvato;
  return (resto >> 12) & 0x000F;
}

// Cerca l'MS5611 a 0x77 (GY-63 standard) e poi a 0x76
bool ms_inizia() {
  const uint8_t indirizzi[2] = {0x77, 0x76};
  for (int k = 0; k < 2; k++) {
    msIndirizzo = indirizzi[k];
    if (!ms_comando(0x1E)) {   // reset
      continue;
    }
    delay(5);
    bool letto = true;
    for (int i = 0; i < 8; i++) {
      ms_comando(0xA0 + i * 2);
      if (Wire.requestFrom(msIndirizzo, (size_t)2, true) != 2) {
        letto = false;
        break;
      }
      msC[i] = ((uint16_t)Wire.read() << 8) | Wire.read();
    }
    if (letto && msC[1] != 0 && msC[1] != 0xFFFF && ms_crc4(msC) == (msC[7] & 0x000F)) {
      return true;
    }
  }
  return false;
}

// Pressione in Pa dai valori grezzi, con la compensazione di 2° ordine del datasheet
float ms_pressione(uint32_t D1, uint32_t D2) {
  int32_t dT = (int32_t)D2 - ((int32_t)msC[5] << 8);
  int32_t TEMP = 2000 + (int32_t)(((int64_t)dT * msC[6]) >> 23);
  int64_t OFF  = ((int64_t)msC[2] << 16) + (((int64_t)msC[4] * dT) >> 7);
  int64_t SENS = ((int64_t)msC[1] << 15) + (((int64_t)msC[3] * dT) >> 8);
  if (TEMP < 2000) {
    int64_t t = (int64_t)(TEMP - 2000) * (TEMP - 2000);
    int64_t OFF2 = 5 * t / 2;
    int64_t SENS2 = 5 * t / 4;
    if (TEMP < -1500) {
      int64_t t2 = (int64_t)(TEMP + 1500) * (TEMP + 1500);
      OFF2 += 7 * t2;
      SENS2 += 11 * t2 / 2;
    }
    OFF -= OFF2;
    SENS -= SENS2;
  }
  return (float)(((((int64_t)D1 * SENS) >> 21) - OFF) >> 15);
}

// Avanza le conversioni senza bloccare: pressione di continuo,
// temperatura ogni 20 pressioni (cambia lentamente)
void ms_aggiorna() {
  if (!msOk || millis() - msInizio < 10) {
    return;
  }
  if (msFase == 1) {
    msD2 = ms_leggi_adc();
  } else {
    msD1 = ms_leggi_adc();
    if (msD1 != 0 && msD2 != 0) {
      float p = ms_pressione(msD1, msD2);
      // ← CORRETTO: a terra il riferimento segue la deriva termica; dal lancio si congela
      if (!lanciato) {
        pressioneRif += RIF_SEGUI * (p - pressioneRif);
      }
      float alt = 44330.0 * (1.0 - pow(p / pressioneRif, 0.190295));
      altFiltrata += 0.25 * (alt - altFiltrata);   // filtro: toglie il rumore del sensore
    }
    msContaPressioni++;
  }
  bool prossimaTemperatura = (msD2 == 0) || (msFase == 0 && msContaPressioni % 20 == 0);
  msFase = prossimaTemperatura ? 1 : 0;
  ms_comando(prossimaTemperatura ? 0x58 : 0x48);
  msInizio = millis();
}