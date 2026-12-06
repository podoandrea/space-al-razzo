#include "Rocket.h"

int ComputeFallAcceleration(float ax,float ay,float az,float AcX,float AcY,float AcZ){
  ax = (AcX - 2050) / 16384.00;
  ay = (AcY - 77) / 16384.00;
  az = (AcZ - 1947) / 16384.00;

  float Raw_Amp = pow(pow(ax, 2) + pow(ay, 2) + pow(az, 2), 0.5);
  int Amp = Raw_Amp * 10;  
  return Amp;  
}

bool isFreeFall(int Amp, int memoria){
  if(Amp - memoria > 0){
    memoria = Amp;  
    return false;
  }else if(Amp - memoria < -10){
    delay(500);
    if(Amp - memoria < -3){
    memoria = 0;
    return true;
   }
  }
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

