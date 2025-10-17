# Raspberry Pi Pong with ESP32 Controllers

A implementation of the classic Pong game using a Raspberry Pi, MAX7219 LED matrix display, and two ESP32 wireless joystick controllers. Communication between controllers and the Raspberry Pi is handled via UDP, while a buzzer provides sound feedback.

---

## Overview

Two ESP32 boards act as wireless joysticks and send position and button data to the Raspberry Pi over UDP.  
The Raspberry Pi renders the game on a MAX7219 LED matrix and controls a buzzer for sound effects.  
Scores are tracked and displayed in real time.

---

## Demo Video

Video demonstration:  
[https://youtu.be/vEcWYkqG458](https://youtu.be/vEcWYkqG458)

---

## System Architecture

The diagram below shows the overall hardware architecture:

![System Architecture](image.png)

---

## Features

- Two wireless controllers (ESP32 + joystick + button)
- Real-time UDP communication
- LED matrix display driven via SPI
- Collision detection and scoring logic
- Buzzer sound feedback for hits and wins

---

## Controls

| Control | Description |
|----------|-------------|
| Joystick Up/Down | Move paddle |
| Button Press | Toggle player ready / start match |
| First to 4 points | Wins the game |

---

## Authors
- Danilo Cvijetić
- Teodor Vidaković  
