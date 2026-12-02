# Civora — Tamil Nadu Government Opportunity Discovery Platform

**Civora** is a complete, production-ready web application and structured backend platform designed for citizens of Tamil Nadu to discover government schemes, recruitment exams (TNPSC, TRB, USRB, MRB, TNEB), public sector jobs, important deadlines, and document management based on personal eligibility criteria.

---

## 🌟 Key Features

1. **Structured Backend REST API (`backend/server.py`)**:
   - Zero external `pip` dependencies required — built with standard Python `http.server` & `json` database.
   - Endpoints: User Registration, Login, Profile Management, Schemes/Exams/Jobs API, Document Wallet CRUD, Calendar Reminders, and AI Chatbot.

2. **Clean Document Wallet (No Pre-filled Dummy Data)**:
   - Starts clean without hardcoded dummy documents (`dummy data venam`).
   - Drag & Drop file upload + manual certificate entries (Aadhaar, Community Cert, Income Cert, Marksheets).

3. **Category Alert Color Coding (Calendar & Notifications)**:
   - 🌸 **Job Alerts**: Light Pink theme (`#FDF2F8`)
   - 🌼 **Scheme Alerts**: Light Yellow theme (`#FEFCE8`)
   - 🌿 **Exam Alerts**: Light Green theme (`#F0FDF4`)

4. **Dynamic Real-Time Notifications (No Dummy Alerts)**:
   - Starts clean without static dummy alerts. Generates live notifications when a user registers, saves profile, bookmarks opportunities, uploads documents, or sets calendar reminders.

5. **Advanced User-Friendly AI Chatbot ("Civora Sentinel")**:
   - Context-aware chatbot reading the user's active profile (Qualification, Community, Income, District, Interested Sector, Disability status).
   - Rich formatted HTML responses with bullet points, document checklists, and interactive prompt chips.

---

## 🚀 Quick Start & How to Run

### Option 1: 1-Click Batch File (Recommended)
Double-click **`RUN_APP.bat`** inside the `civora` folder. It will start the backend server and open Civora in your browser automatically!

### Option 2: Python Command Line
```bash
cd civora
python backend/server.py
```
Open **`http://localhost:5000`** in your browser.

---

## 📁 Directory Structure

```
civora/
├── index.html            # Main HTML5 Single Page Application container
├── css/
│   └── civora.css        # Single comprehensive CSS design system
├── js/
│   ├── data.js           # Authentic Tamil Nadu dataset
│   └── app.js            # Frontend state, eligibility engine & API sync
├── backend/
│   ├── server.py         # Python REST API Backend server
│   └── database.json     # JSON Database store
├── RUN_APP.bat           # 1-Click Windows Launcher Script
└── README.md             # Documentation
```
