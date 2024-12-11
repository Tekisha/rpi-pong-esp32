#include <WiFi.h>

const int joystick = 32;
const int buttonSwitch = 21;

const char* ssid = "Slower than Yo Momma";
const char* password = "02danilo";

WiFiUDP udpClient;
//192.168.31.244
IPAddress raspberryPiIP(192, 168, 31, 15);  // Replace with Pi's IP
const int UDP_PORT = 5000;



const int controllerId = 0;

int buttonPress = 0;

unsigned long lastDebounceTime = 0;
unsigned long debounceDelay = 50;  // 50 milliseconds
int lastButtonState = HIGH;  // Default state of INPUT_PULLUP
int currentButtonState = HIGH;


void setup() {
    Serial.begin(9600);
    pinMode(joystick, INPUT);
    pinMode(buttonSwitch, INPUT_PULLUP);
    pinMode(2, OUTPUT);
    digitalWrite(2, LOW);
    WiFi.begin(ssid, password);
    
    while (WiFi.status() != WL_CONNECTED) {
            delay(500);
            Serial.print("Connecting...");
        }

    digitalWrite(2, HIGH);
}

int scaleValueToInteger(int inputValue) {
    const int inputMin = 0;
    const int inputMax = 3500;
    const int outputMin = -3;
    const int outputMax = 3;
    int scaledValue = outputMin + ((inputValue - inputMin) * (outputMax - outputMin) + (inputMax - inputMin) / 2) / (inputMax - inputMin);
    return scaledValue;
}

void loop() {
    int yValue = scaleValueToInteger(analogRead(joystick)); 
    int reading = digitalRead(buttonSwitch);
    buttonPress = 0;

    if (reading != lastButtonState) {
        lastDebounceTime = millis();  // Reset debounce timer
    }

    if ((millis() - lastDebounceTime) > debounceDelay) {
        if (reading != currentButtonState) {
            currentButtonState = reading;
            if (currentButtonState == LOW) {  // Button is pressed
                buttonPress = 1;
            }
        }
    }

    lastButtonState = reading;

    Serial.println(yValue);
    //Serial.println(switchState);

    udpClient.beginPacket(raspberryPiIP, UDP_PORT);
    udpClient.write((uint8_t*)&controllerId, sizeof(int));
    udpClient.write((uint8_t*)&yValue, sizeof(int));
    udpClient.write((uint8_t*)&buttonPress, sizeof(int));
    udpClient.endPacket();
    delay(10);
}
