#ifndef Rocket
#define Rocket

#include <Arduino.h>

int ComputeFallAcceleration(float ax,float ay,float az,float AcX,float AcY,float AcZ);
bool isFreeFall(int Amp, int memoria);
double FunctionsPitchRoll(double A, double B, double C);

#endif