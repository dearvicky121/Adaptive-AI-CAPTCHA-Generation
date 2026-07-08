# Adaptive AI CAPTCHA Authentication System

A production-structured CAPTCHA authentication platform that generates **adaptive, distorted image CAPTCHAs**, verifies them with a **Convolutional Neural Network**, and adjusts challenge difficulty in real time based on user behaviour, login history, and a rolling security score — wrapped in an enterprise-style dark dashboard.

> Built with Flask, TensorFlow/Keras, OpenCV, SQLAlchemy, and Chart.js.

---

## Table of contents

- [Features](#features)
- [Architecture](#architecture)
- [Project structure](#project-structure)
- [Installation](#installation)
- [Training the AI model](#training-the-ai-model)
- [Running the app](#running-the-app)
- [Default admin account](#default-admin-account)
- [API reference](#api-reference)
- [Security design](#security-design)
- [Screenshots](#screenshots)
- [Future scope](#future-scope)
- [License](#license)

---

## Features

**Authentication**
- Register / login / logout with hashed passwords (Werkzeug PBKDF2)
- Email verification and password reset via tokenized links
- Account lockout after repeated failed attempts
- Role-based access control (`user` / `admin`)

**Adaptive CAPTCHA engine**
- 3×3 image-grid "select all images with X" challenges
- Per-tile rotation, scale jitter, Gaussian noise, blur, and color-shift distortion, scaled to difficulty 1–5
- Adaptive Difficulty Engine: raises/lowers difficulty from recent failures, response timing, and security score
- Works out-of-the-box on a procedurally generated synthetic image dataset, and automatically upgrades to real CIFAR-10 photographs if TensorFlow can download them

**Deep learning verification**
- Compact VGG-style CNN (TensorFlow/Keras) trained on the labeled tile dataset
- Training script with early stopping, LR scheduling, and checkpointing
- Inference module used by the dashboard's "AI Prediction Panel" to benchmark solve accuracy and confidence per tile

**Security**
- Rate limiting on auth and CAPTCHA endpoints (Flask-Limiter)
- Heuristic bot detection (user-agent fingerprinting, honeypot field, mouse-movement/timing telemetry)
- Brute-force and credential-stuffing detection per email + per IP
- Rolling 0–100 security/trust score per user feeding back into the difficulty engine

**Analytics & enterprise dashboard**
- Chart.js-powered login trend, CAPTCHA difficulty distribution, and AI accuracy trend charts
- Per-user and system-wide (admin) KPI cards
- CSV and PDF (ReportLab) export for weekly/monthly reports and raw activity logs
- Dark, glassmorphic SaaS UI with responsive layout, toast notifications, and live-polled widgets

---

## Architecture

```
 ┌────────────┐     ┌───────────────┐     ┌────────────────────┐
 │  Browser    │────▶│  Flask routes │────▶│  SQLAlchemy models │
 │ (Bootstrap, │◀────│  (blueprints) │◀────│     (SQLite)       │
 │  Chart.js)  │     └──────┬────────┘     └─────────────────────┘
 └────────────┘            │
                            ▼
              ┌─────────────────────────────┐
              │   ai/captcha_engine.py       │  distortion + adaptive difficulty
              │   ai/predict.py (CNN infer)  │
              │   security/* (bot, brute     │
              │     force, rate limit, score)│
              │   analytics/stats.py         │
              │   reports/* (CSV / PDF)      │
              └─────────────────────────────┘
```

---

## Project structure

```
Adaptive-AI-CAPTCHA/
├── app.py                     # Application factory, blueprints, CLI commands
├── config.py                  # Environment-based configuration
├── requirements.txt
├── database/
│   ├── db.py                  # Shared SQLAlchemy instance
│   └── models.py               # User, LoginHistory, CaptchaHistory, PredictionLog,
│                                 # SecurityScore, UserSession, AnalyticsEvent
├── ai/
│   ├── dataset_generator.py   # Builds labeled dataset (CIFAR-10 or synthetic fallback)
│   ├── model.py                # CNN architecture (Keras Sequential)
│   ├── train.py                 # Training script (CLI + programmatic)
│   ├── predict.py               # Model loading + inference
│   └── captcha_engine.py       # Distortion pipeline + adaptive difficulty engine
├── security/
│   ├── rate_limiter.py
│   ├── bot_detection.py
│   ├── brute_force.py
│   └── security_score.py
├── analytics/
│   └── stats.py                # Aggregation queries powering charts/reports
├── reports/
│   ├── csv_export.py
│   └── pdf_export.py
├── routes/
│   ├── auth_routes.py
│   ├── dashboard_routes.py
│   ├── captcha_routes.py
│   ├── api_routes.py
│   └── admin_routes.py
├── utils/
│   ├── validators.py
│   ├── decorators.py
│   ├── email_utils.py
│   └── helpers.py
├── templates/                  # Jinja2 templates (auth, dashboard, admin, errors)
├── static/
│   ├── css/style.css           # Dark glassmorphic design system
│   └── js/                     # main.js, captcha.js, charts.js, dashboard.js
├── dataset/                     # Generated at runtime (git-ignored)
├── models/                      # Trained model + metadata (git-ignored)
└── reports/generated/           # Exported CSV/PDF files (git-ignored)
```

---

## Installation

**Requirements:** Python 3.11, pip, ~2 GB free disk (for TensorFlow).

```bash
git clone <your-fork-url> Adaptive-AI-CAPTCHA
cd Adaptive-AI-CAPTCHA

python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env            # edit SECRET_KEY, ADMIN_EMAIL/PASSWORD as needed
```

## Training the AI model

The CAPTCHA engine needs a labeled image dataset and a trained CNN before it can issue real challenges.

```bash
# 1. Generate the dataset (tries CIFAR-10 first, falls back to a synthetic
#    procedurally-rendered dataset if offline — either way, the categories
#    match config.CAPTCHA_CATEGORIES)
python -m ai.dataset_generator

# 2. Train the CNN (saves models/captcha_cnn_model.h5 + model_metadata.json)
python -m ai.train --epochs 15 --batch-size 32
```

Both steps are also available as Flask CLI commands once the app is set up:

```bash
flask --app app generate-dataset
flask --app app train-model
```

## Running the app

```bash
python app.py
# or, for production:
gunicorn -w 4 -b 0.0.0.0:8000 "app:create_app()"
```

The app auto-creates its SQLite database and seeds a default admin account on first run. Visit `http://localhost:5000`.

## Default admin account

Configured via `.env` (`ADMIN_EMAIL` / `ADMIN_PASSWORD`), defaulting to:

```
Email:    admin@adaptive-captcha.local
Password: Admin@12345
```

**Change this immediately in any real deployment.**

## API reference

| Method | Endpoint                                  | Description                                   |
|--------|--------------------------------------------|------------------------------------------------|
| POST   | `/api/captcha/challenge`                  | Issues a new adaptive CAPTCHA challenge         |
| POST   | `/api/captcha/verify`                     | Verifies a user's tile selection                |
| POST   | `/api/captcha/ai-predict`                 | Runs CNN inference over a challenge's tiles     |
| GET    | `/api/captcha/model-status`               | Whether a trained model is available            |
| GET    | `/api/stats/overview`                     | KPI overview for the current user               |
| GET    | `/api/stats/login-trend?days=14`          | Daily login success/failure series              |
| GET    | `/api/stats/difficulty-distribution`      | CAPTCHA challenges per difficulty level         |
| GET    | `/api/stats/model-accuracy?days=14`       | Daily AI prediction accuracy series              |
| GET    | `/api/security/score`                     | Current user's security score                   |
| GET    | `/api/security/ip-reputation`             | Reputation summary for the caller's IP          |

## Security design

- Passwords hashed with Werkzeug's `generate_password_hash` (PBKDF2-SHA256)
- CAPTCHA answers are **never** sent to the client — only tile images and a session token; correct indices are held server-side in memory + hashed history rows
- Honeypot field + interaction telemetry (mouse movement count, time-to-first-move) feed a rule-based bot detector
- Login and CAPTCHA endpoints are rate-limited independently of the global default
- Every login attempt (success or failure) is logged with IP/User-Agent for brute-force and IP-reputation analysis
- Account lockout after `MAX_LOGIN_ATTEMPTS` failed attempts within the configured window

## Screenshots

Add your own screenshots to `screenshots/` and reference them here, e.g.:

```markdown
![Dashboard](screenshots/dashboard.png)
![CAPTCHA generator](screenshots/captcha-generator.png)
```

## Future scope

- Swap the in-memory challenge-answer store for Redis to support multi-worker deployments
- Add WebAuthn / passkey login as an alternative to CAPTCHA-gated password login
- Expand the CNN to a fine-tuned transfer-learning backbone (MobileNetV3) for higher accuracy on real photographs
- Add organization/team accounts with per-team API keys for embedding the CAPTCHA widget in third-party sites
- Real-time anomaly detection dashboard using streaming login events (Kafka/WebSockets)

## License

MIT — see [LICENSE](LICENSE).
