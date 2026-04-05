# Home Assistant Bed Sensor

A Home Assistant device that measures CO2, temperature, humidity, and whether I am in bed. It also has a display and two buttons and rotary encoder for input. It will display the current status of all my Home Assistant devices and its own sensor data.

![full-device](Images/FullDevice.png)

## Why did I make it?

I have always found it had to wake up in the morning, I would set alarms and place my phone across the room to get me out of bed, but afterwards I would just lie down for a second and I would be asleep again. So I wanted to create an alarm that would know if I am in bed, so it could activate again when I get into bed again. And when my parents said that they had a scale that wouldn't turn on anymore I knew how I could check if I am in bed, with the scale sensors!

Also I find that Home Assistant is a bit cumbersome to use, because whenever I want to do something or check something, I either have to pull out my phone. So I also wanted was an easy way to check the status of Home Assistant and perform actions without having to use my phone, so that is why I also added the screen and buttons.

And the temp./hum. and CO2 sensor were just an nice bonus, they could alert me when I should open up a window.

## How does it work?

The main part of this device is an ESP32-CH340C, it is just an ESP32 device, but has a lot more pins that my usual ESP32 C3 mini. This would be needed, because just the screen would take up 8 pins. Talking about the screen, it is an 1.8 inch 128 x 160 SPI screen with color. This would allow me to use color when designing the UI, which would make the device much more fun.

Also, getting back to the important part, the bed sensor, it consists of 4 loadcells I got from a broken scale connected to an HX711 board. These sensors are going to be placed under my bed and the HX711 will be connected to a USB cable and plugged in at the bottom of the device. This cable will carry power, ground, data, and clock for and from the device.

The buttons and rotary encoder isn't that interesting and neither are the temp./hum. sensor (DHT20) and CO2 sensor (JW01-CO2). But the way they measure accurately is a bit more interesting. The ESP will generate heat, ofcourse we don't want to measure this heat with our thermometer, so the DHT20 sits in a seperate pocket in the device and has a grill. Also the CO2 sensor needs to have airflow past it to measure accurately, so I added a grill at the top to exhaust the heat from the ESP and another two grills at the bottom, this will cause the bottom vents to pull in fresh air and this is also where the CO2 sensor sits, next to the bottom vents.

![side-view](Images/SideView.png)

Below is also an exploded view of the whole device:

![exploded-view](Images/ExplodedView.gif)

Exact pinout can be found in the `Circuit` folder.

## Firmware

I didn't write the firmware myself, it was done using Copilot. I did however search for the libraries myself, the credit for the libraries are inside the `Firmware` folder in `CREDIT.md`. The code isn't tested yet, as I do not have the device yet. I will update the code when I have made the device.

## BOM

| Item | Description | Amount | Already owned | Cost (€) | Cost (US$) | URL | Image |
|------|-------------|--------|---------------|----------|------------|-----|-------|
| ESP32-CH340C | An ESP device | 1 | no | 4.59 | 5.29 | <https://www.aliexpress.com/item/1005007527084643.html> | ![ESP32 CH340C](Images/BOM/ESP32-CH340C.jpg) |
| ST7735S SPI LCD | 8 pin 128 x 160 SPI Display | 1 | no | 2.85 | 3.28 | <https://www.aliexpress.com/item/1005009712175802.html> | ![LCD Screen](Images/BOM/ST7735S-SPI-128x160.jpg) |
| DHT20 Sensor | Temperature and humidity sensor | 1 | no | 1.09 | 1.26 | <https://www.aliexpress.com/item/1005005111854190.html> | ![DHT20](Images/BOM/DHT20.webp) |
| JW01-CO2 | CO2-sensor | 1 | no | 2.29 | 2.64 | <https://www.aliexpress.com/item/1005005721429406.html> | ![CO2-sensor](Images/BOM/JW01-CO2.jpg) |
| USB-cable | A male to female usb cable | 1 | no | 1.69 | 1.95 | <https://nl.aliexpress.com/item/1005007850924869.html> | ![USB cable](Images/BOM/USB-cable.jpg) |
| HX711 | Weight sensor board | 1 | no | 1.03 | 1.19 | <https://www.aliexpress.com/item/1005011772084448.html> | ![HX711](Images/BOM/HX711.jpg) |
| Key Switch | Key Switch with keycap | 2 | yes | - | - | - | ![Key switch](Images/BOM/key_switch.jpg) |
| EC11 Encoder | Rotary encoder with push button | 1 | yes | - | - | - | ![EC11](Images/BOM/EC11.webp) |
| DC wires | Bunch of small wires | - | yes | - | - | - | ![Wires](Images/BOM/wires.png) |
| Phone charger | Power supply for device | 1 | yes | - | - | - | ![Charger](Images/BOM/charger.jpg) |
