# MacroLink V1.1

I built MacroLink as a personal engineering project to learn how to combine an ESP32, a desktop application, and a custom 3D-printed enclosure in one device.

The idea is simple: use physical buttons to open applications, control volume, and run shortcuts on my PC. I can change the button functions through a Python desktop application.

## Project Video

[![Watch the MacroLink V1.1 showcase](images/showcase-preview.jpg)](videos/MacroLink_V1.1_Showcase.mp4)

[Watch the project video (1 min 30 sec)](videos/MacroLink_V1.1_Showcase.mp4)

## Final Prototype

| Front | Back |
|---|---|
| ![Front](images/final_IMG_5078.jpeg) | ![Back](images/final_IMG_5079.jpeg) |

## Desktop Application

I use the desktop app to assign a shortcut to each button, test it on my PC, and check whether the ESP32 is connected.

![MacroLink V1.1 desktop app showing button assignments and ESP32 connection status](images/desktop-app.png)

## Features

- Configurable buttons for PC shortcuts.
- Wi-Fi communication through a local Flask server in the original prototype.
- OLED display for connection status and button feedback.
- Desktop application built using Python and CustomTkinter.
- Pairing key, automatic reconnection, and heartbeat monitoring.
- Custom two-color 3D-printed enclosure with removable electronic modules.

## Components

ESP32 DevKit (30-pin), SSD1306 OLED (128 × 64), four pushbuttons, 60 × 80 mm perfboard, female headers, wires, and PLA filament.

## Circuit

| Connection | Original firmware | Final physical board |
|---|---|---|
| B1 | GPIO25 | GPIO25 |
| B2 | GPIO26 | GPIO33 |
| B3 | GPIO27 | GPIO27 |
| B4 | GPIO32 | GPIO35 (inactive) |
| OLED SDA | GPIO21 | GPIO21 |
| OLED SCL | GPIO22 | GPIO22 |
| OLED VDD | 3.3V | 3.3V |
| GND | Common GND | Common GND |

Each active button connects its GPIO to GND when pressed. GPIO35 does not support an internal pull-up; it needs an external pull-up if used as an active-low button. Check the actual board pinout and power connections before powering the circuit.

![Perfboard assembly](images/05_final_top.jpg)

## 3D Design

I used my ELEGOO Neptune 4 Pro and OrcaSlicer to print the enclosure, test the fit, and add white raised lettering using a manual filament change.

| Cover exterior | Cover interior |
|---|---|
| ![Exterior](images/design/cover_exterior.png) | ![Interior](images/design/cover_interior.png) |

| Base design | Button extension |
|---|---|
| ![Base](images/design/base_cad.png) | ![Button](images/design/button_extension_cad.png) |

![Cover in OrcaSlicer](images/design/cover_slicer.png)

![Base and buttons in OrcaSlicer](images/design/base_and_buttons_slicer.png)

| Fit test | Printed cover |
|---|---|
| ![Fit test](images/01_Print_Test.jpg) | ![Cover](images/01_Front.jpeg) |

One button guide broke while removing supports, so I explored printable repair options instead of reprinting the entire cover.

![B2 repair design](images/design/button_guide_repair.png)

The [mechanical files](mechanical/) include the cover STL, test models, repair variants, and CAD generation source. The supplied files did not include the final base and button STL files; their previews were regenerated from the CAD source and are not independently fit-tested.

## Code

- [ESP32 firmware](firmware/MacroLink_V1_1/MacroLink_V1_1.ino)
- [Desktop application](desktop/macrolink.py)
- [Python requirements](desktop/requirements.txt)

To run the original desktop application on Windows:

```bash
cd desktop
python -m pip install -r requirements.txt
python macrolink.py
```

The Arduino sketch uses the ESP32 board package and Adafruit GFX and SSD1306 libraries. Set your own Wi-Fi credentials, PC LAN address, and pairing key in the sketch. Use a healthy board with matching wiring and a trusted local network (the original HTTP connection is not encrypted). The archived sketch uses the original pin mapping shown above. Do not publish real credentials.

## Results and Challenges

The original breadboard prototype worked over Wi-Fi, and I tested the desktop application and OLED. After soldering and assembly, the ESP32 started resetting when Wi-Fi or Bluetooth was enabled. I was still able to upload code and test three buttons over USB serial, but the OLED stopped responding to I2C scans. I did not conclusively isolate the hardware fault or complete the wired desktop integration. B4 was left inactive.

I completed the mechanical assembly and decided to document this version as a prototype rather than keep rebuilding it. The final assembled device is not a fully working wireless product.

This project helped me practice embedded programming, desktop development, soldering, 3D printing, and hardware troubleshooting. One of the main lessons was to test each part after soldering and before final assembly.

[More build notes](docs/build-notes.md)

**Eng.Turki07**
