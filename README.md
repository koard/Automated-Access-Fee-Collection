# 🏫 Automated Access Fee Collection System

> **Academic Embedded Systems Project** — Automated user check-in, usage tracking, fee calculation, and coin-based payment for time-limited facility access.

---

## 📋 Overview

The **Automated Access Fee Collection System** automates the full workflow of managing time-limited facility access — from user identification and duration tracking to fee computation and coin-based payment collection. The system is built around an **Odroid-C4** as the main processing unit and an **Arduino Uno** for coin input detection, connected over UART.

Users check in and check out by scanning the **barcode on their student card** via a USB webcam. The system records entry and exit timestamps using a **DS1307 RTC module**, calculates usage duration, computes the service fee, and guides the user through coin payment. All transaction data is logged to **CSV** and pushed to **ThingSpeak** for online monitoring and analysis.

---

## 🏆 Key Achievements

- 🔗 Built a **hybrid embedded system** combining Odroid-C4 and Arduino Uno to coordinate barcode check-in/check-out, fee calculation, and coin payment workflows
- ⏱️ Implemented **automatic duration and cost calculation** from RTC-based check-in/check-out timestamps
- 🪙 Developed **interrupt-driven coin detection logic** for 1, 5, and 10 Baht coins with UART communication to the main processor
- 📟 Integrated **LCD and LED status indicators** for real-time display of system state, user count, payment progress, and payment completion
- 📂 Logged all usage records to **CSV** and pushed occupancy data to **ThingSpeak** for online monitoring and later analysis

---

## 🔧 System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        ODROID-C4                            │
│                   (Main Processing Unit)                    │
│                                                             │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌───────────┐  │
│  │  Webcam  │  │ 16×2 LCD │  │ DS1307   │  │ThingSpeak │  │
│  │ (USB)    │  │  (I2C)   │  │  (I2C)   │  │  (Wi-Fi)  │  │
│  └──────────┘  └──────────┘  └──────────┘  └───────────┘  │
│                                                             │
│                    UART Communication                       │
└─────────────────────────────┬───────────────────────────────┘
                              │
                    ┌─────────▼──────────┐
                    │    ARDUINO UNO     │
                    │  (Coin Detection)  │
                    │                   │
                    │ ┌───┐ ┌───┐ ┌───┐ │
                    │ │1฿ │ │5฿ │ │10฿│ │
                    │ │IR │ │IR │ │IR │ │
                    │ └───┘ └───┘ └───┘ │
                    └────────────────────┘
```

---

## 🛠️ Hardware Components

| Component | Model / Spec | Role |
|---|---|---|
| **Main Board** | Odroid-C4 | Main processing unit |
| **Microcontroller** | Arduino Uno R3 | Coin detection & UART |
| **Camera** | USB Webcam | Barcode scanning |
| **Display** | 16×2 LCD (I2C) | Status & payment display |
| **RTC Module** | DS1307 | Real-time timekeeping |
| **Coin Sensors** | Speed Sensor (Optocoupler) × 3 | 1, 5, 10 Baht coin detection |
| **LED Indicator** | Traffic Light Module (RGB) | System status indication |

---

## ⚡ Circuit Schematic

![Circuit Schematic](./schematic.png)

> Schematic designed with **EasyEDA** — REV 1.0 | Date: 2024-09-29 | Designer: Ratchanon

**Key connections:**
- Webcam → Odroid-C4 via **USB**
- LCD → Odroid-C4 via **I2C** (SDA/SCL)
- DS1307 RTC → Odroid-C4 via **I2C** (SDA/SCL)
- Arduino Uno → Odroid-C4 via **UART** (TX/RX)
- Photoresistor Modules (×3) → Arduino Uno via **Digital I/O**
- Traffic Light LED → Odroid-C4 via **GPIO**

---

## 🔄 System Workflow

```
        ┌─────────────────────────────────┐
        │         IDLE STATE              │
        │  LCD: "Ready" | LED: Green      │
        └──────────────┬──────────────────┘
                       │ Barcode Scan
                       ▼
        ┌─────────────────────────────────┐
        │         CHECK-IN                │
        │  Record student ID + timestamp  │
        │  Increment user count on LCD    │
        └──────────────┬──────────────────┘
                       │ Barcode Scan (same ID)
                       ▼
        ┌─────────────────────────────────┐
        │         CHECK-OUT               │
        │  Record exit timestamp          │
        │  Calculate duration & fee       │
        └──────────────┬──────────────────┘
                       │
                       ▼
        ┌─────────────────────────────────┐
        │       PAYMENT MODE              │
        │  LCD: shows fee & inserted amt  │
        │  Arduino detects coins via IR   │
        │  UART → Odroid accumulates amt  │
        └──────────────┬──────────────────┘
                       │ Amount met
                       ▼
        ┌─────────────────────────────────┐
        │       PAYMENT COMPLETE          │
        │  LCD: "Thank you" | LED: Green  │
        │  Log to CSV + push ThingSpeak   │
        └─────────────────────────────────┘
```

---

## 💻 Software Stack

| Layer | Technology |
|---|---|
| **Main Application** | Python 3 (Odroid-C4) |
| **Barcode Scanning** | OpenCV / pyzbar |
| **RTC Communication** | I2C / smbus2 |
| **LCD Control** | I2C LCD library |
| **UART Communication** | pyserial |
| **Arduino Firmware** | Arduino C++ (interrupt-driven) |
| **Data Logging** | CSV (Python csv module) |
| **Online Monitoring** | ThingSpeak REST API |

---

## 🪙 Coin Detection Logic (Arduino)

The Arduino uses **interrupt-driven optocoupler sensors** to detect when a coin passes through each slot. Each slot is tuned to a specific coin diameter (1, 5, or 10 Baht). On detection, the Arduino sends the coin value over UART to the Odroid-C4.

```cpp
// Example: Coin detection using external interrupts
attachInterrupt(digitalPinToInterrupt(COIN_1_PIN), detect1Baht, FALLING);
attachInterrupt(digitalPinToInterrupt(COIN_5_PIN), detect5Baht, FALLING);
attachInterrupt(digitalPinToInterrupt(COIN_10_PIN), detect10Baht, FALLING);

void detect10Baht() {
    Serial.println("10");  // Send value to Odroid over UART
}
```

---

## 📊 Data Logging & Monitoring

### CSV Log Format

| Column | Description |
|---|---|
| `student_id` | Scanned barcode ID |
| `checkin_time` | Entry timestamp (from RTC) |
| `checkout_time` | Exit timestamp (from RTC) |
| `duration_min` | Usage duration in minutes |
| `fee_baht` | Calculated service fee (฿) |
| `paid_baht` | Amount paid by user (฿) |

### ThingSpeak Fields

| Field | Data |
|---|---|
| Field 1 | Current occupancy (user count) |
| Field 2 | Total daily transactions |
| Field 3 | Total daily revenue (฿) |

---

## 🚀 Getting Started

### Prerequisites

```bash
# On Odroid-C4 (Ubuntu/Debian)
pip install opencv-python pyzbar pyserial smbus2 requests

# Enable I2C
sudo raspi-config  # or equivalent on Odroid
```

### Running the Main Application

```bash
# Clone the repository
git clone https://github.com/<your-username>/automated-access-fee-collection.git
cd automated-access-fee-collection

# Upload Arduino firmware
# Open arduino/coin_detector/coin_detector.ino in Arduino IDE
# Select Board: Arduino Uno, upload to device

# Run the main system
python3 main.py
```

### Configuration

Edit `config.py` to set your parameters:

```python
# UART
SERIAL_PORT = "/dev/ttyUSB0"
BAUD_RATE   = 9600

# Fee calculation
RATE_PER_MINUTE = 1  # Baht per minute

# ThingSpeak
THINGSPEAK_API_KEY = "YOUR_WRITE_API_KEY"
THINGSPEAK_URL     = "https://api.thingspeak.com/update"
```

---

## 📁 Project Structure

```
automated-access-fee-collection/
├── main.py                  # Main application entry point
├── config.py                # System configuration
├── modules/
│   ├── barcode_scanner.py   # Webcam barcode scanning
│   ├── rtc_reader.py        # DS1307 RTC interface
│   ├── lcd_display.py       # 16×2 LCD (I2C) control
│   ├── fee_calculator.py    # Duration & fee logic
│   ├── payment_handler.py   # UART coin payment handler
│   ├── csv_logger.py        # Transaction CSV logging
│   └── thingspeak.py        # ThingSpeak API uploader
├── arduino/
│   └── coin_detector/
│       └── coin_detector.ino  # Arduino coin detection firmware
├── logs/
│   └── transactions.csv     # Auto-generated transaction log
├── schematic.png            # EasyEDA circuit schematic
└── README.md
```

---

## 📐 Fee Calculation

The fee is calculated as:

```
Fee (฿) = ⌈ Duration (minutes) × Rate (฿/min) ⌉
```

> Duration is derived from the difference between the check-out and check-in timestamps read from the DS1307 RTC module.

---

## 🎓 Academic Context

| Item | Detail |
|---|---|
| **Course** | Embedded Systems (240-319 PSU) |
| **Institution** | Prince of Songkla University |
| **Designer** | Ratchanon |
| **Schematic Rev** | 1.0 (2024-09-29) |
| **Hardware Tool** | EasyEDA |

---

## 📄 License

This project is developed for academic purposes at Prince of Songkla University. All rights reserved by the author.