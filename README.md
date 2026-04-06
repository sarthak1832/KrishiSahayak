# KrishiSahayak - AI Agricultural Advisory System
### Final Year Project | Maharashtra Crop Recommendation System

---

## COMPLETE SETUP GUIDE

### Prerequisites

**Mac:**
```bash
brew install openjdk@17 maven node python@3.11 postgresql@15
brew services start postgresql@15
```

**Windows:**
1. Download and install:
   - [Java JDK 17](https://adoptium.net/) (check "Add to PATH")
   - [Maven](https://maven.apache.org/download.cgi) (add `bin` to PATH)
   - [Node.js 18+](https://nodejs.org/)
   - [Python 3.11](https://www.python.org/downloads/) (check "Add to PATH")
   - [PostgreSQL 15](https://www.postgresql.org/download/windows/) (remember the password you set for `postgres` user)
   - [Git](https://git-scm.com/download/win)

2. Verify installations (open new terminal):
```cmd
java -version
mvn -version
node -v
python --version
psql --version
git --version
```

---

## STEP-BY-STEP SETUP

### STEP 1: Get Your Gemini API Key
1. Go to https://aistudio.google.com/app/apikey
2. Sign up / Log in with your Google account
3. Click "Create API key"
4. Copy the key (starts with `AIza...`)

### STEP 2: Set Environment Variables

**Mac:**
```bash
cd ~/Desktop/krishisahayak
echo 'GEMINI_API_KEY=your-actual-key-here' > .env
export GEMINI_API_KEY="your-actual-key-here"
```

**Windows (Command Prompt):**
```cmd
cd %USERPROFILE%\Desktop\krishisahayak
echo GEMINI_API_KEY=your-actual-key-here > .env
set GEMINI_API_KEY=your-actual-key-here
```

**Windows (PowerShell):**
```powershell
cd $env:USERPROFILE\Desktop\krishisahayak
"GEMINI_API_KEY=your-actual-key-here" | Out-File .env -Encoding ascii
$env:GEMINI_API_KEY = "your-actual-key-here"
```

### STEP 3: Setup PostgreSQL Database

**Mac:**
```bash
bash setup-db.sh
```

**Windows:**
```cmd
setup-db.bat
```

### STEP 4: Setup ML Service

**Mac:**
```bash
cd ~/Desktop/krishisahayak/ml-service
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python data/generate_dataset.py
python training/train_model.py
```

**Windows:**
```cmd
cd %USERPROFILE%\Desktop\krishisahayak\ml-service
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python data/generate_dataset.py
python training/train_model.py
```

### STEP 5: Setup Spring Boot Backend
```bash
# Open new terminal
cd backend
mvn spring-boot:run
# Running at http://localhost:8080
```

### STEP 6: Setup React Frontend
```bash
# Open new terminal
cd frontend
npm install
npm run dev
# Running at http://localhost:5173
```

### Quick Start (after first-time setup)

**Mac:** `./start.sh`
**Windows:** `start.bat`

**Stop all:**
**Mac:** `./stop.sh`
**Windows:** `stop.bat`

### STEP 7: Open in Browser
- **Frontend**: http://localhost:5173
- **API Docs (ML)**: http://localhost:8000/docs
- **Backend**: http://localhost:8080

---

## PROJECT STRUCTURE

```
krishisahayak/
├── frontend/               # React + Vite + Tailwind
│   ├── src/
│   │   ├── pages/          # Home, Prediction, Chatbot, Dashboard
│   │   ├── components/     # Navbar, CropCard, VoiceInput, ImageUpload
│   │   ├── context/        # AuthContext (JWT management)
│   │   ├── i18n/           # en.json, hi.json, mr.json
│   │   └── utils/api.js    # Axios + fetch configurations
│   └── package.json
│
├── backend/                # Spring Boot REST API
│   └── src/main/java/com/krishisahayak/
│       ├── entity/         # User, Prediction (JPA entities)
│       ├── controller/     # AuthController, PredictionController
│       ├── service/        # AuthService, JwtService, PredictionService
│       ├── repository/     # JPA repositories
│       ├── config/         # SecurityConfig, AppConfig
│       └── filter/         # JwtAuthFilter
│
├── ml-service/             # Python FastAPI + Gemini AI
│   ├── app/
│   │   ├── main.py         # FastAPI app
│   │   ├── routers/
│   │   │   ├── predict.py  # Crop prediction endpoint
│   │   │   ├── chat.py     # Gemini AI chatbot (streaming)
│   │   │   └── ocr.py      # Soil report image OCR
│   │   └── models/
│   │       └── crop_model.py  # ML model loader
│   ├── data/generate_dataset.py  # 50K Maharashtra record generator
│   └── training/train_model.py   # RF + XGBoost training
│
├── start.sh / start.bat    # Start all services
├── stop.sh / stop.bat      # Stop all services
├── setup-db.sh / setup-db.bat  # One-time PostgreSQL setup
└── .env                    # Environment variables (not committed)
```

---

## API ENDPOINTS

### ML Service (Port 8000)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/predict` | POST | Get crop recommendations |
| `/api/chat` | POST | AI chatbot (Gemini) |
| `/api/chat/stream` | POST | Streaming chat |
| `/api/ocr/extract-soil` | POST | Extract soil data from image |
| `/api/districts` | GET | List supported districts |
| `/api/crops` | GET | List all supported crops |

### Backend (Port 8080)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/auth/register` | POST | Register new user |
| `/api/auth/login` | POST | Login, get JWT token |
| `/api/predict` | POST | Crop prediction (saves to DB) |
| `/api/predictions/history` | GET | User's prediction history |

---

## DATASET DETAILS

Maharashtra crop dataset with 50,000 records across 36 districts.

| Feature | Range | Source |
|---------|-------|--------|
| N (Nitrogen) | 20-250 kg/ha | ICAR recommendations |
| P (Phosphorus) | 20-100 kg/ha | Soil Health Card data |
| K (Potassium) | 20-200 kg/ha | TNAU fertility rating chart |
| pH | 5.0-8.5 | District soil profiles |
| Temperature | 10-44 C | IMD climate normals |
| Humidity | 30-95% | IMD seasonal data |
| Rainfall | 300-4000 mm | Konkan to Vidarbha range |
| District | 36 districts | All Maharashtra |
| Crops | 15 crops | Rice, Wheat, Jowar, Bajra, Maize, Cotton, Sugarcane, Soybean, Tur, Gram, Onion, Tomato, Mango, Grapes, Orange |

**Data Sources:**
- ICAR (Indian Council of Agricultural Research) nutrient recommendations
- Maharashtra Agriculture Dept soil profiles
- Soil Health Card scheme data patterns
- IMD (India Meteorological Department) climate data

---

## AI CHATBOT (Gemini 1.5 Flash)

- **Streaming**: Real-time text via Server-Sent Events
- **Multilingual**: Auto-detects English/Hindi/Marathi
- **Context-aware**: Conversation history for follow-ups
- **Maharashtra specialized**: System prompt with district-specific crop knowledge
- **Voice input**: Web Speech API for speech-to-text

---

## TROUBLESHOOTING

### "GEMINI_API_KEY not set"
**Mac:** `export GEMINI_API_KEY="your-key-here"`
**Windows:** `set GEMINI_API_KEY=your-key-here`

### "Connection refused" on port 8080
```bash
cd backend && mvn spring-boot:run
```

### "No trained model found"
**Mac:**
```bash
cd ml-service && source venv/bin/activate
python data/generate_dataset.py && python training/train_model.py
```
**Windows:**
```cmd
cd ml-service && venv\Scripts\activate
python data/generate_dataset.py && python training/train_model.py
```

### PostgreSQL connection error
**Mac:**
```bash
brew services list | grep postgresql
brew services start postgresql@15
```
**Windows:**
```cmd
net start postgresql-x64-15
```

---

*Made for Maharashtra Farmers | Powered by Gemini AI + Random Forest/XGBoost*
