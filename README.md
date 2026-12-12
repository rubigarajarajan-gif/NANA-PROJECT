# 🏥 NANA – Smart Emergency Room Management System

**NANA** is a web-based Smart Emergency Room Management System designed to improve emergency patient management, hospital resource allocation, and ambulance coordination.

The application helps hospital staff monitor patient conditions, prioritize emergency cases, manage bed availability, track medication schedules, and coordinate incoming ambulances through a centralized dashboard.

---

## 📌 Project Overview

Emergency departments often face challenges such as:

- Difficulty prioritizing patients based on emergency severity.
- Delays in identifying available hospital beds.
- Lack of real-time patient condition monitoring.
- Medication schedule management difficulties.
- Poor coordination between ambulances and hospitals.

NANA aims to address these challenges by providing a centralized platform for emergency patient management and resource coordination.

---

## ✨ Key Features

### 1. 🩺 Smart Patient Triage
- Registers patients with their medical details and vital signs.
- Evaluates patient conditions using a severity scoring mechanism.
- Considers age, heart rate, oxygen saturation, blood pressure, respiratory rate, temperature, GCS, and pain score.
- Categorizes patients into four priority levels:
  - Critical
  - Urgent
  - Moderate
  - Stable
- Automatically prioritizes the emergency queue based on severity scores.

### 2. 📊 Real-Time Emergency Dashboard
- Displays patient statistics and emergency department status.
- Monitors critical, waiting, and in-care patients.
- Displays emergency alerts.
- Updates dashboard information periodically.
- Provides a visual representation of emergency department activity.

### 3. 🛏️ Hospital Bed Management
- Monitors bed availability across different hospital wards.
- Tracks bed statuses:
  - Free
  - Occupied
  - Reserved
  - Cleaning
- Assigns available beds when patients move into care.

### 4. 💊 Medication Reminder System
- Allows staff to add medication schedules for patients.
- Tracks upcoming medication doses.
- Generates reminders before scheduled medication times.
- Identifies overdue medications.

### 5. ⏱️ Patient Waiting Time Prediction
- Estimates patient waiting times based on emergency severity.
- Considers current emergency queue conditions.
- Takes bed availability into account.
- Provides approximate waiting time information.

### 6. 🚑 Ambulance Coordination
- Provides a dedicated interface for paramedics.
- Collects patient information and vital signs at the emergency scene.
- Uses geographical distance to evaluate nearby hospitals.
- Matches hospitals based on medical specialties.
- Evaluates hospital availability using simulated bed information.
- Displays hospital rankings and estimated arrival times.
- Supports pre-assignment of beds and doctors.

---

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend development and application logic |
| Flask | Web framework and routing |
| HTML5 | Frontend structure |
| CSS3 | User interface design |
| JavaScript | Dynamic interactions and live updates |
| Jinja2 | Dynamic HTML rendering |

---

## 🏗️ Project Architecture

The application follows a simple client-server architecture.

1. **Frontend:** HTML, CSS, and JavaScript provide the user interface.
2. **Backend:** Python and Flask process requests and implement application logic.
3. **Triage Engine:** Evaluates patient information and calculates severity scores.
4. **Resource Management:** Handles hospital beds and medication schedules.
5. **Ambulance Module:** Performs hospital matching and ambulance coordination.
6. **Dashboard:** Displays patient information, alerts, and hospital statistics.

---

## 📂 Project Structure

```text
NANA/
│
├── app.py
│
├── static/
│   └── style.css
│
├── templates/
│   ├── index.html
│   ├── dashboard.html
│   ├── ambulance.html
│   └── dispatch_result.html
│
└── README.md
```

---

## ⚙️ Installation and Setup

Follow these steps to run the project locally.

### Step 1: Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### Step 2: Navigate to the Project Directory

```bash
cd NANA
```

### Step 3: Install Flask

```bash
pip install flask
```

### Step 4: Run the Application

```bash
python app.py
```

### Step 5: Open in Browser

Visit:

```text
http://localhost:5000
```

The application dashboard will be available locally.

---

## 🔄 Application Workflow

1. Register a patient by entering personal details and vital signs.
2. The triage engine evaluates the patient's condition.
3. The patient receives a severity score and priority category.
4. Patients are organized in the emergency queue.
5. Hospital staff monitor patients through the dashboard.
6. Available beds are assigned when patients move into care.
7. Medication reminders help staff track scheduled doses.
8. Paramedics can submit patient information through the ambulance module.
9. The system evaluates hospitals and displays suitable options.

---

## 🎯 Project Objectives

- Improve emergency patient prioritization.
- Simplify emergency department operations.
- Improve visibility of hospital bed availability.
- Support medication schedule monitoring.
- Reduce coordination delays between ambulances and hospitals.
- Provide a centralized platform for emergency department management.

---

## 🚀 Future Enhancements

- Database integration using MySQL or PostgreSQL.
- User authentication and role-based access control.
- Integration with real hospital information systems.
- Real-time GPS-based ambulance tracking.
- Machine learning-based patient risk prediction.
- Secure electronic medical record management.
- Integration with hospital notification systems.

---

## ⚠️ Disclaimer

NANA is an academic/project prototype developed for demonstrating emergency department workflow management.

The triage scoring, survival estimates, waiting time predictions, and hospital matching mechanisms are illustrative and have not been clinically validated. Hospital availability and some operational data are simulated.

This application is not intended for real-world medical diagnosis, treatment decisions, or emergency dispatch without validation and appropriate professional oversight.

---

## 👨‍💻 Author

**Developed as a Hospital Emergency Management Project.**

---

## ⭐ Support

If you find this project interesting, consider giving the repository a star ⭐.
