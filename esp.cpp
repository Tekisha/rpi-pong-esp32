#include "Arduino.h"
#include "BluetoothSerial.h"

#if !defined(CONFIG_BT_ENABLED) || !defined(CONFIG_BLUEDROID_ENABLED)
#error Bluetooth is not enabled! Please run `make menuconfig` to and enable it
#endif

const int joystickPin = 4;
int potValue = 0;
BluetoothSerial SerialBT;

int scaleValueToInteger(int inputValue) {
    const int inputMin = 0;
    const int inputMax = 4095;
    const int outputMin = -5;
    const int outputMax = 5;

    int scaledValue = outputMin + ((inputValue - inputMin) * (outputMax - outputMin) + (inputMax - inputMin) / 2) / (inputMax - inputMin);
    return scaledValue;
}

void setup() {
  pinMode(joystickPin,INPUT);
  Serial.begin(9600);
  SerialBT.begin("Controller-1");
  delay(1000);
}

void loop() {
  potValue = analogRead(joystickPin);
  int scaledValue = scaleValueToInteger(potValue);
  if (SerialBT.connected()) {
        Serial.println("Bluetooth is connected!");
        SerialBT.write(scaledValue);
      } else {
          Serial.println("Bluetooth is not connected.");
      }
  Serial.println(scaledValue);
  delay(100);
}