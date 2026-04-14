# KrishiSahayak - AI Agricultural Advisory System

### Final Year Project | Maharashtra Crop Recommendation System

---

## Overview

KrishiSahayak is an event-driven agricultural advisory system for Maharashtra farmers. It combines machine learning crop prediction with an AI chatbot to provide personalized farming advice in English, Hindi, and Marathi.

**Key Features:**
- **XGBoost + Random Forest + LightGBM + CatBoost** ensemble with SHAP explainability
- **Gemini 2.5 Flash** multilingual AI chatbot with RAG grounding
- **Gemini Vision** for soil health card OCR extraction
- **Walk-forward temporal validation** (5 expanding windows, per conference paper)
- **Kafka event-driven messaging** with SQLite local queue fallback
- **Voice input** (Web Speech API) and **image upload** for crop/soil analysis
- **Gaussian rainfall augmentation** (sigma=0.19) for rainfed crop accuracy

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + Vite + Tailwind CSS + i18next |
| Backend | Spring Boot 3 + Spring Security + JWT + PostgreSQL |
| ML Service | FastAPI + XGBoost + scikit-learn + SHAP |
| AI/LLM | Google Gemini 2.5 Flash (chat, OCR, image analysis) |
| RAG | ChromaDB vector store + keyword fallback |
| Messaging | Apache Kafka + SQLite local queue |

---

## Prerequisites

```bash
# macOS (Homebrew)
brew install openjdk@17 maven node python@3.11 postgresql@15
brew services start postgresql@15
```

- **Java 17+** and Maven
- **Node.js 18+** and npm
- **Python 3.11+**
- **PostgreSQL 15+**
- **Gemini API Key** (free): https://aistudio.google.com/app/apikey

---

## Setup

### 1. Clone and configure

```bash
git clone https://github.com/YOUR_USERNAME/krishisahayak.git
cd krishisahayak

# Create .env with your Gemini API key
echo 'GEMINI_API_KEY=your-key-here' > .env
```

### 2. Setup PostgreSQL database

```bash
bash setup-db.sh
```

### 3. Setup ML Service

```bash
cd ml-service
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Generate dataset and train models
python data/generate_dataset.py
python training/train_model.py
```

### 4. Setup Spring Boot Backend

```bash
cd backend
mvn clean install -DskipTests
```

### 5. Setup React Frontend

```bash
cd frontend
npm install
```

### 6. Start everything

```bash
./start.sh    # Starts ML service, backend, and frontend
./stop.sh     # Stops all services
```

### 7. Open in browser

| Service | URL |
|---------|-----|
| Frontend | http://localhost:5173 |
| ML API Docs | http://localhost:8000/docs |
| Backend | http://localhost:8080 |

---

## Project Structure

```
krishisahayak/
├── frontend/                   # React + Vite + Tailwind CSS
│   ├── src/
│   │   ├── pages/              # Home, Prediction, Chatbot, Dashboard, Login, Register
│   │   ├── components/         # Navbar, Footer, CropCard, VoiceInput
│   │   ├── context/            # AuthContext (JWT management)
│   │   ├── i18n/               # en.json, hi.json, mr.json (trilingual)
│   │   └── utils/api.js        # Axios + SSE streaming client
│   └── package.json
│
├── backend/                    # Spring Boot REST API
│   └── src/main/java/com/krishisahayak/
│       ├── entity/             # User, Prediction (JPA entities)
│       ├── controller/         # AuthController, PredictionController
│       ├── service/            # AuthService, JwtService, PredictionService
│       ├── repository/         # JPA repositories
│       ├── config/             # SecurityConfig (CORS, JWT filter)
│       └── filter/             # JwtAuthFilter
│
├── ml-service/                 # Python FastAPI + Gemini AI
│   ├── app/
│   │   ├── main.py             # FastAPI app with lifespan init
│   │   ├── routers/
│   │   │   ├── predict.py      # Crop prediction + SHAP + Kafka events
│   │   │   ├── chat.py         # Gemini chatbot (streaming SSE + RAG)
│   │   │   └── ocr.py          # Soil report OCR (Gemini Vision)
│   │   ├── models/
│   │   │   └── crop_model.py   # ML model loader + SHAP explainer
│   │   ├── rag/
│   │   │   └── knowledge_base.py  # ChromaDB RAG pipeline
│   │   └── kafka/
│   │       └── messaging.py    # Kafka producer + SQLite fallback
│   ├── data/
│   │   ├── generate_dataset.py # 50K+ Maharashtra record generator
│   │   └── maharashtra_crop_data.csv
│   └── training/
│       └── train_model.py      # Conference paper training pipeline
│
├── start.sh                    # Start all services
├── stop.sh                     # Stop all services
├── setup-db.sh                 # One-time PostgreSQL setup
└── .env                        # GEMINI_API_KEY (not committed)
```

---

## Conference Paper Implementation

### Training Pipeline (`ml-service/training/train_model.py`)
- **Walk-forward temporal validation** with 5 expanding windows (2021-2025)
- **4 models**: XGBoost, Random Forest, LightGBM, CatBoost
- **Gaussian rainfall augmentation** (sigma=0.19) for rainfed crops
- **SHAP TreeExplainer** with bootstrap stability analysis
- **Temporal leakage comparison**: random CV vs walk-forward
- **Holm-corrected Wilcoxon signed-rank tests** for statistical significance

### RAG Pipeline (`ml-service/app/rag/knowledge_base.py`)
- 35 curated agricultural documents (soil, crops, pests, schemes, regional advice)
- ChromaDB vector store with sentence-transformer embeddings
- Keyword fallback for code-mixed Hindi-Marathi-English queries

### Kafka Messaging (`ml-service/app/kafka/messaging.py`)
- Event-driven architecture (prediction events, chat events, advisories)
- SQLite local queue for offline resilience
- Automatic replay when Kafka reconnects

---

## API Endpoints

### ML Service (Port 8000)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/predict` | POST | Crop recommendations with SHAP explanations |
| `/api/chat/stream` | POST | Streaming AI chatbot (SSE) with RAG |
| `/api/chat` | POST | Non-streaming AI chatbot |
| `/api/chat/image` | POST | Image analysis with Gemini Vision |
| `/api/ocr/extract-soil` | POST | OCR soil health card extraction |
| `/api/districts` | GET | List 36 Maharashtra districts |
| `/api/crops` | GET | List supported crops |
| `/api/weather` | GET | Weather data for district |
| `/api/model-info` | GET | Model metadata + SHAP summary |
| `/api/rag-info` | GET | RAG pipeline status |
| `/api/kafka-status` | GET | Kafka messaging status |

### Backend (Port 8080)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/auth/register` | POST | User registration |
| `/api/auth/login` | POST | Login (returns JWT) |
| `/api/predict` | POST | Prediction (proxied, saved to DB) |
| `/api/predictions/history` | GET | User's prediction history |

---

## Dataset

Maharashtra crop dataset with 50,000+ records across 36 districts.

| Feature | Range | Source |
|---------|-------|--------|
| Nitrogen (N) | 20-350 kg/ha | ICAR recommendations |
| Phosphorus (P) | 3-55 kg/ha | Soil Health Card data |
| Potassium (K) | 105-2200 kg/ha | TNAU fertility rating |
| pH | 5.0-9.7 | District soil profiles |
| Temperature | 10-44 C | IMD climate normals |
| Humidity | 30-95% | IMD seasonal data |
| Rainfall | 300-4000 mm | Konkan to Vidarbha range |

---

## Troubleshooting

### "GEMINI_API_KEY not set"
```bash
echo 'GEMINI_API_KEY=your-key-here' > .env
```

### "Connection refused" on port 8080
```bash
cd backend && mvn spring-boot:run
```

### "No trained model found"
```bash
cd ml-service && source venv/bin/activate
python data/generate_dataset.py && python training/train_model.py
```

### PostgreSQL connection error
```bash
brew services start postgresql@15
# Or for EDB installer:
sudo launchctl load /Library/LaunchDaemons/postgresql-15.plist
```

### Gemini API rate limit (429)
The free tier has daily limits. The system auto-retries with `gemini-2.0-flash` as fallback. If both are exhausted, wait for quota reset at midnight Pacific Time or upgrade at https://ai.google.dev/pricing.

---

*Made for Maharashtra Farmers | XGBoost + SHAP + Gemini 2.5 Flash AI*
