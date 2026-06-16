# 🧠 AdaptLearn AI

An AI-Powered Adaptive Learning Platform that personalizes the learning experience using Knowledge Tracing, Learning Analytics, and AI Mentoring.

## 📌 Project Overview

AdaptLearn AI is an intelligent educational platform designed to help students learn more effectively through personalized recommendations, adaptive quizzes, progress tracking, and AI-powered mentoring. The system continuously analyzes learner performance and updates mastery levels for individual skills using Knowledge Tracing techniques.

The platform provides:

* Personalized learning paths
* Adaptive skill recommendations
* AI-powered mentor assistance
* Knowledge mastery tracking
* Quiz-based assessment
* Learning analytics and progress monitoring
* Dropout risk prediction and interventions

---

## 🚀 Features

### 📚 Adaptive Learning

* Skill-based learning roadmap
* Topic-wise mastery tracking
* Personalized recommendations based on performance

### 📝 Smart Quiz System

* Dynamic quiz generation
* Instant feedback and explanations
* Performance-based mastery updates

### 🤖 AI Mentor (Aria)

* Interactive AI learning assistant
* Skill explanations
* Personalized study plans
* Context-aware learning guidance

### 📊 Learning Analytics

* Mastery score visualization
* Topic-wise progress tracking
* Study time monitoring
* Quiz accuracy analysis

### ⚠️ Risk Detection

* At-risk learner identification
* Intervention alerts
* Dropout risk scoring

---

## 🏗️ System Architecture

Student → Learning Activities → Knowledge Tracing Engine → Mastery Update

↓

Recommendation Engine

↓

Adaptive Learning Path

↓

AI Mentor + Analytics Dashboard

---

## 🛠️ Tech Stack

### Backend

* Python
* Flask
* SQLite

### Frontend

* HTML5
* CSS3
* JavaScript (ES6)
* Jinja2 Templates

### AI & Machine Learning

* Groq API
* LLaMA 3
* Bayesian Knowledge Tracing (BKT)
* Learning Analytics

### Development Tools

* Git
* GitHub

---

## 📂 Project Structure

```text
AdaptLearn-AI/
│
├── app.py
├── requirements.txt
├── README.md
│
├── database/
│   └── db.py
│
├── models/
│   └── knowledge_tracing.py
│
├── routes/
│   ├── auth.py
│   ├── dashboard.py
│   ├── learning.py
│   └── mentor.py
│
├── utils/
│   ├── auth.py
│   └── ai_mentor.py
│
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   ├── learn.html
│   ├── mentor.html
│   ├── quiz.html
│   ├── login.html
│   └── register.html
│
└── static/
    ├── css/
    └── js/
```

---

## ⚙️ Installation

### 1. Clone Repository

```bash
git clone https://github.com/YOUR_USERNAME/AdaptLearn-AI.git
cd AdaptLearn-AI
```

### 2. Create Virtual Environment

```bash
python -m venv venv
```

### 3. Activate Environment

Windows:

```bash
venv\Scripts\activate
```

Linux/Mac:

```bash
source venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Environment Variables

Create a `.env` file:

```env
GROQ_API_KEY=your_groq_api_key
SECRET_KEY=your_secret_key
DATABASE_PATH=database/adaptive_learning.db
```

### 6. Initialize Database

```bash
python database/db.py
```

### 7. Run Application

```bash
python app.py
```

---

## 🎯 Domain

Educational Technology (EdTech), Artificial Intelligence, Adaptive Learning Systems, Learning Analytics, and Intelligent Tutoring Systems.

---

## 📖 Abstract

AdaptLearn AI is an intelligent adaptive learning platform designed to provide personalized and data-driven learning experiences for students pursuing Data Science and related domains. The system integrates Knowledge Tracing techniques to continuously monitor a learner’s mastery of individual skills based on quiz performance, learning activities, and engagement patterns. Using these insights, the platform generates personalized learning recommendations, identifies at-risk learners through dropout risk analysis, and delivers targeted interventions to improve learning outcomes. Additionally, an AI-powered mentor built using Large Language Models (LLMs) provides interactive doubt resolution, skill explanations, and customized study plans tailored to each student's progress. The platform combines adaptive assessments, real-time progress tracking, learning analytics, and conversational AI within a unified web application.

---

## 👨‍💻 Author

Developed as an AI-powered Adaptive Learning and Knowledge Tracing Project.

---

## 📜 License

This project is developed for educational and academic purposes.
