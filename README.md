# BMS Guard Desktop 🔋
### Professional Gauge Configuration & Telemetry Dashboard

**BMS Guard Desktop** is a high-performance Battery Management System (BMS) host software designed for geeks and developers. It supports real-time monitoring of up to **24 series (24S)** cells and features a **Universal Model Matching Algorithm** to quickly calibrate fuel gauge logic for custom BMS hardware.

---

## 🚀 Key Features

- **📊 Real-time Monitoring:** Fully compatible with the Ant-BMS standard protocol. Displays total voltage, current, SOC, SOH, and precise voltage for each of the 24 cells.
- **⚙️ Algorithmic Parameter Sync:** Exclusive "Parameter Matching" feature. Generate fuel gauge algorithm curves instantly by inputting cell type, capacity, and voltage thresholds.
- **🛠 Multi-platform Compatibility:** Built on **PySide6 (Qt)**, featuring deep integration with Windows Dark Mode for a premium developer experience.
- **🛡 Safety Guard:** Monitors MOSFET states and 4-channel temperature sensors to ensure maximum safety for desktop DIY power projects.

---

## 📦 Quick Start

### 1. Prerequisites
Ensure you have **Python 3.10+** installed on your Windows environment. Install the required dependencies:

```bash
pip install PySide6 pyserial
2. Run the Application
Execute the following command in the project root directory:

python BMS_Guard.py
📡 Communication Protocol
The software communicates with custom BMS chips via Serial (UART). It supports two main instruction sets:

A. Telemetry Query (Ant-BMS Compatible)
Send: 5A 5A 00 00 01 01
Frequency: 800ms / cycle
B. Parameter Configuration (Custom Protocol)
When clicking "Sync" in the matching page, the following packet structure is sent:

Offset	Length	Definition	Description
0-1	2	Header	Fixed: 0xA5 0xA5
2	1	Length	Total packet length (13 bytes)
3	1	Cell Type	0: NMC, 1: LFP, 2: LTO, 3: User
4-7	4	Capacity	Unit: mAh (Big Endian)
8-9	2	Full Voltage	Unit: mV (Big Endian), e.g., 4200
10-11	2	Cut-off Voltage	Unit: mV (Big Endian), e.g., 3000
12	1	Checksum	Low 8 bits of the sum of all preceding bytes
🎯 Use Cases
2S/3S Desktop DIY Projects: Fix inaccurate battery percentage displays on handheld consoles and mini PCs.
Battery Pack Repair: Quickly read, diagnose, and reset parameters for multi-series battery packs.
Kickstarter/Product Demos: Provides a professional visualization tool for your hardware prototype.
🤝 Contributing
This project is maintained by Kevinmining LLC. Contributions, issues, and feature requests are welcome!



---
**Author:** Kevin (BMS Guard Project)  
**Version:** 1.2.0 (Pro)
