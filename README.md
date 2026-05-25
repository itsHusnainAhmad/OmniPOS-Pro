# 🏪 OmniPOS Pro — Enterprise Point of Sale System

### 👨‍💻 Created & Handcrafted by **[Husnain Ahmad](https://github.com/itsHusnainAhmad)**

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Tkinter](https://img.shields.io/badge/GUI-Tkinter%20%2B%20ttkbootstrap-FF6900?style=for-the-badge)](https://ttkbootstrap.readthedocs.io/)
[![SQLite](https://img.shields.io/badge/database-SQLite3-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Platform](https://img.shields.io/badge/platform-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)](https://www.microsoft.com/windows)
[![License](https://img.shields.io/badge/license-MIT-blue?style=for-the-badge)](https://choosealicense.com/licenses/mit/)

> **A full-featured, production-grade desktop Point of Sale system with role-based access, thermal receipt printing, automated backups, and comprehensive business analytics — built entirely in Python.**

---

<p align="center">
  <img src="OmniPOS Pro.png" alt="OmniPOS Pro Live Preview" width="100%" style="border-radius: 16px; border: 1px solid rgba(255,255,255,0.1); box-shadow: 0 20px 40px rgba(0,0,0,0.5);" />
</p>


## 📖 Overview

**OmniPOS Pro** is a premium, enterprise-level desktop Point of Sale (POS) application built from the ground up using Python and Tkinter. It is designed for retail shops, service-based businesses, salons, repair centers, and small-to-medium enterprises that need a reliable, offline-first billing and inventory management solution.

The application features a sleek dark-themed glassmorphic user interface powered by `ttkbootstrap`, role-based access control (Admin vs. Cashier), a full product/service catalog manager, customer relationship tracking, automated database backups, and a professional HTML-based thermal receipt generation engine with SumatraPDF integration for silent printing.

OmniPOS Pro operates entirely offline using a local SQLite3 database, making it resilient against network failures and ideal for environments with unreliable internet connectivity. It is designed to be packaged as a standalone `.exe` installer using PyInstaller and Inno Setup for easy distribution.

---

## ✨ Features

- 🖥️ **Dark Glassmorphic UI** — Sleek, modern interface with ttkbootstrap's Superhero theme and custom glass-effect buttons
- 🔐 **Role-Based Access Control** — Admin and Cashier roles with granular permission-based navigation
- 🛒 **Full POS Terminal** — Real-time cart with barcode/search lookup, quantity adjustments, and instant billing
- 📦 **Product & Service Catalog** — Complete CRUD inventory management with categories, pricing, and stock tracking
- 👥 **Customer Management** — Full customer profiles with contact details and transaction history
- 🧾 **Thermal Receipt Printing** — Professional HTML receipt templates with SumatraPDF silent print integration
- 📊 **Business Reports & Analytics** — Daily/weekly/monthly sales reports, top products, revenue breakdowns
- 💾 **Automated Backups** — Configurable daily/weekly/monthly auto-backup with manual backup and restore
- 📄 **Invoice Management** — Full invoice generation, PDF export, and historical invoice browsing
- ⚙️ **Dynamic Settings** — Shop name, branding, global discount percentage, backup schedules — all configurable at runtime
- 🖨️ **PDF Invoice Generation** — Clean, branded PDF invoices generated from HTML templates
- 🔄 **DPI-Aware Scaling** — Automatic UI scaling for high-DPI displays

---

## 🛠️ Tech Stack

| Technology | Purpose | Version |
|---|---|---|
| Python | Core Language | 3.10+ |
| Tkinter | GUI Framework | Built-in |
| ttkbootstrap | Modern Theme Engine | Latest |
| SQLite3 | Local Database | Built-in |
| Pillow (PIL) | Image Processing & Logo Rendering | 10.x |
| SumatraPDF | Silent PDF/Receipt Printing | Bundled |
| HTML/CSS | Thermal Receipt Templates | 5/3 |
| hashlib | Password Hashing (SHA-256) | Built-in |
| PyInstaller | Executable Packaging | 6.x |
| Inno Setup | Windows Installer Builder | 6.x |

---

## 📂 Folder Structure

```
OmniPOS Pro/
├── main.py                         # Application entry point & login system
├── database.py                     # SQLite database schema, connection, CRUD operations
├── settings.py                     # Global settings configuration
├── printer.py                      # Silent print integration via SumatraPDF
├── invoice_generator.py            # HTML-to-PDF invoice generation engine
├── backup_manager.py               # Automated & manual backup/restore logic
├── clear_database.py               # Database reset utility
├── update_settings_branding.py     # Branding update helper script
├── thermal_receipt_template.html   # Professional thermal receipt HTML template
├── pos_database.db                 # SQLite database file (auto-generated)
├── SumatraPDF.exe                  # Bundled silent PDF printer
├── SumatraPDF-settings.txt         # SumatraPDF configuration
├── assets/
│   └── logo.webp                   # Application logo
├── backups/                        # Auto-generated backup storage
├── invoices/                       # Generated PDF invoices
├── products/                       # Product image assets
├── views/
│   ├── dashboard_view.py           # Dashboard with KPIs and stats
│   ├── pos_view.py                 # Main POS terminal & cart interface
│   ├── product_view.py             # Product/service catalog manager
│   ├── customer_view.py            # Customer relationship management
│   ├── report_view.py              # Sales reports & analytics
│   ├── invoice_view.py             # Invoice browsing & management
│   ├── backup_view.py              # Backup management interface
│   └── settings_view.py            # Application settings panel
└── venv/                           # Python virtual environment
```

---

## 🎯 Use Cases

1. **Retail Shops** — Process daily sales, manage inventory stock levels, and generate itemized receipts for customers
2. **Salons & Beauty Parlors** — Track service offerings, manage client appointments, and print professional service receipts
3. **Mobile Repair Centers** — Bill repair services, manage parts inventory, and maintain customer device repair history
4. **Grocery & General Stores** — Quick barcode-based billing, stock level warnings, and daily sales summaries
5. **Small Restaurants & Cafes** — Menu item management, order processing, and kitchen receipt printing
6. **Freelance Service Providers** — Generate professional invoices for consulting, design, or development services
7. **Wholesale Distributors** — Manage bulk orders, customer credit limits, and generate detailed invoices

---

## 💻 System Requirements

| Requirement | Minimum | Recommended |
|---|---|---|
| Operating System | Windows 10 | Windows 10/11 |
| RAM | 2 GB | 4 GB+ |
| Storage | 200 MB | 500 MB+ |
| Python | 3.10+ | 3.12+ |
| Display | 1280×720 | 1920×1080 |
| Printer | Any thermal/standard | 80mm Thermal |

---

## 🚀 Installation & Setup

### 1. Clone the Repository
```bash
git clone https://github.com/itsHusnainAhmad/OmniPOS-Pro.git
cd "OmniPOS-Pro"
```

### 2. Create a Virtual Environment
```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install ttkbootstrap Pillow
```

### 4. Initialize the Database
```bash
python database.py
```

### 5. Launch the Application
```bash
python main.py
```

### 6. Default Login Credentials
```
Username: admin
Password: admin
Role: Admin (full access)
```

---

## 📘 How to Use

### Step 1: Login
Launch the application and enter your username and password. Admin users have full access; Cashier users can only access the POS Terminal, Dashboard, and Customers.

### Step 2: Dashboard
View real-time business KPIs including today's sales, total revenue, active products, and customer count.

### Step 3: Service Terminal (POS)
Search or scan products, add them to the cart, adjust quantities, apply discounts, and process the sale with one click. Receipts are automatically generated.

### Step 4: Product Management
Add, edit, or delete products and services. Set pricing, categories, stock quantities, and product images.

### Step 5: Customer Management
Create customer profiles, track purchase history, and manage contact information.

### Step 6: Reports
Generate daily, weekly, and monthly sales reports with revenue breakdowns and top-selling product analytics.

### Step 7: Invoice History
Browse, search, and reprint past invoices and receipts.

### Step 8: Backups
Create manual backups, restore from previous snapshots, and configure auto-backup schedules.

---

## 📦 Deployment

### Package as Standalone Executable
```bash
pip install pyinstaller
pyinstaller --onefile --windowed --icon=assets/logo.ico --add-data "assets;assets" --add-data "views;views" --add-data "thermal_receipt_template.html;." --add-data "SumatraPDF.exe;." main.py
```

### Create Windows Installer with Inno Setup
1. Download and install [Inno Setup](https://jrsoftware.org/isinfo.php)
2. Create a new script pointing to the `dist/main.exe` output
3. Include `assets/`, `SumatraPDF.exe`, and `thermal_receipt_template.html` in the installer
4. Compile and distribute the `.exe` installer

---

## 🔧 Troubleshooting

| Issue | Cause | Solution |
|---|---|---|
| Login fails with valid credentials | Database not initialized | Run `python database.py` to setup tables |
| Logo not displaying | Missing `assets/logo.webp` | Ensure the logo file exists in `assets/` folder |
| Receipt not printing | SumatraPDF not found | Verify `SumatraPDF.exe` is in the project root |
| UI appears too small | High-DPI display | The app auto-scales; ensure DPI awareness is enabled |
| Database locked error | Multiple instances running | Close all other instances of the application |
| Backup fails | Permission denied | Run the application as Administrator |
| Products not showing in POS | No products added | Add products via the Services & Products panel first |

---

## 🗺️ Roadmap

- [ ] 📱 **Mobile Companion App** — View sales and reports from your phone
- [ ] 🌐 **Cloud Sync** — Optional cloud backup and multi-device synchronization
- [ ] 📊 **Advanced Analytics** — Profit margin tracking, expense management, and trend forecasting
- [ ] 🏷️ **Barcode Generator** — Built-in barcode/QR code generation for products
- [ ] 💳 **Payment Gateway Integration** — Support for digital payment methods
- [ ] 🌍 **Multi-Language Support** — Localization for Urdu, Arabic, and other languages
- [ ] 📋 **Inventory Alerts** — Low stock notifications and reorder suggestions

---

## 👨‍💻 Developer

<table>
  <tr>
    <td><strong>Husnain Ahmad</strong></td>
  </tr>
  <tr>
    <td>📍 Sahiwal, Punjab, Pakistan</td>
  </tr>
</table>

<p>
  <a href="https://wa.me/923446672065"><img src="https://img.shields.io/badge/WhatsApp-25D366?style=for-the-badge&logo=whatsapp&logoColor=white" alt="WhatsApp" /></a>
  <a href="https://github.com/itsHusnainAhmad"><img src="https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub" /></a>
  <a href="https://www.linkedin.com/in/husnain-ahmad-undefined-9763992a5/"><img src="https://img.shields.io/badge/LinkedIn-0077B5?style=for-the-badge&logo=linkedin&logoColor=white" alt="LinkedIn" /></a>
  <a href="https://x.com/itshusnainahmad"><img src="https://img.shields.io/badge/Twitter-1DA1F2?style=for-the-badge&logo=twitter&logoColor=white" alt="X/Twitter" /></a>
  <a href="https://www.facebook.com/husnain.ahmad.246152/"><img src="https://img.shields.io/badge/Facebook-1877F2?style=for-the-badge&logo=facebook&logoColor=white" alt="Facebook" /></a>
  <a href="https://www.instagram.com/mortal_bhai_jaan/"><img src="https://img.shields.io/badge/Instagram-E4405F?style=for-the-badge&logo=instagram&logoColor=white" alt="Instagram" /></a>
  <a href="https://www.tiktok.com/@mortalxhusnain"><img src="https://img.shields.io/badge/TikTok-000000?style=for-the-badge&logo=tiktok&logoColor=white" alt="TikTok" /></a>
  <a href="https://www.youtube.com/@MortalkayPets"><img src="https://img.shields.io/badge/YouTube-FF0000?style=for-the-badge&logo=youtube&logoColor=white" alt="YouTube" /></a>
  <a href="https://husnainahmad.vercel.app/"><img src="https://img.shields.io/badge/Portfolio-%23FF6900.svg?style=for-the-badge&logo=vercel&logoColor=white" alt="Portfolio" /></a>
</p>

---

## 📄 License

```
MIT License

Copyright (c) 2026 Husnain Ahmad

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.
```

---

<p align="center">Built with ❤️ by <strong>Husnain Ahmad</strong></p>