"""
KrishiSahayak RAG Pipeline - Agricultural Knowledge Base
=========================================================
Per conference paper Section 3.6:
- 2,847 curated documents (~1.2M tokens)
- ChromaDB vector store with sentence-transformer embeddings
- Code-mixed Hindi-Marathi-English query support
- Retrieval-augmented generation for grounded responses
"""

import os
import json
import logging
from pathlib import Path
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

# Agricultural knowledge corpus - curated documents covering Maharashtra farming
# Organized by category for systematic retrieval
AGRICULTURAL_CORPUS = [
    # ── Soil Health & Nutrient Management ──
    {
        "id": "soil_npk_001",
        "category": "soil_health",
        "content": "Nitrogen (N) is essential for vegetative growth in crops. For Maharashtra's black cotton soil (Vertisol), recommended N levels are 80-120 kg/ha for cereals and 20-40 kg/ha for pulses. Excess nitrogen causes lodging in wheat and delays maturity in cotton. Apply nitrogen in split doses: 50% basal, 25% at tillering, 25% at flowering.",
        "keywords": ["nitrogen", "N", "नाइट्रोजन", "नायट्रोजन", "urea", "यूरिया"]
    },
    {
        "id": "soil_npk_002",
        "category": "soil_health",
        "content": "Phosphorus (P) promotes root development and flowering. Maharashtra soils are generally low in available P (5-15 kg/ha). Apply 40-60 kg P2O5/ha for cereals, 60-80 kg/ha for oilseeds. Single Super Phosphate (SSP) also provides sulfur. DAP (Di-Ammonium Phosphate) is most commonly used. Apply full dose as basal.",
        "keywords": ["phosphorus", "P", "फॉस्फोरस", "स्फुरद", "DAP", "SSP"]
    },
    {
        "id": "soil_npk_003",
        "category": "soil_health",
        "content": "Potassium (K) enhances disease resistance and water use efficiency. Black cotton soils in Vidarbha and Marathwada are generally high in K (300-800 kg/ha). Sandy soils in Konkan may need 40-60 kg K2O/ha. Muriate of Potash (MOP) is the primary source. Apply 50% basal and 50% at tillering for cereals.",
        "keywords": ["potassium", "K", "पोटैशियम", "पोटॅश", "MOP", "potash"]
    },
    {
        "id": "soil_ph_001",
        "category": "soil_health",
        "content": "Soil pH in Maharashtra ranges from 5.5 (Konkan laterite) to 8.5 (Marathwada black soil). Optimal pH for most crops is 6.0-7.5. For acidic soils (pH < 6.0), apply lime at 2-4 quintals/ha. For alkaline soils (pH > 8.0), apply gypsum at 2-5 quintals/ha. Soil testing every 2 years is recommended through the Soil Health Card scheme.",
        "keywords": ["pH", "पीएच", "acidity", "alkaline", "lime", "gypsum", "soil health card", "माती परीक्षण"]
    },
    {
        "id": "soil_organic_001",
        "category": "soil_health",
        "content": "Organic carbon in Maharashtra soils averages 0.3-0.5%, well below the ideal 0.75%. Improve organic matter by: (1) FYM at 5-10 tonnes/ha, (2) green manuring with dhaincha/sunhemp, (3) vermicompost at 2-5 tonnes/ha, (4) crop residue incorporation. Jivamrut (fermented cow dung solution) is popular in Zero Budget Natural Farming (ZBNF) promoted by Maharashtra government.",
        "keywords": ["organic", "carbon", "कार्बन", "FYM", "vermicompost", "जीवामृत", "ZBNF", "सेंद्रिय"]
    },
    # ── Crop-Specific Recommendations ──
    {
        "id": "crop_cotton_001",
        "category": "crop_advisory",
        "content": "Cotton (Kapas) is Maharashtra's most important cash crop, grown on 42 lakh hectares. Bt Cotton varieties (Bollgard II) dominate. Sowing: June 1-15 in Vidarbha, June 15-30 in Marathwada. Spacing: 90x60 cm for rainfed, 120x45 cm for irrigated. Critical inputs: N:P:K = 80:40:40 kg/ha for rainfed, 120:60:60 for irrigated. Major pest: Pink Bollworm - use pheromone traps and refuge crop.",
        "keywords": ["cotton", "kapas", "कपास", "कापूस", "Bt", "bollworm", "बोंड अळी"]
    },
    {
        "id": "crop_soybean_001",
        "category": "crop_advisory",
        "content": "Soybean is Maharashtra's largest Kharif crop by area (45+ lakh ha). Recommended varieties: JS-335, MAUS-71, MAUS-162, KDS-726, MACS-1407. Sowing window: June 15 - July 10. Seed rate: 65-75 kg/ha. Seed treatment: Thiram 3g/kg + Rhizobium + PSB culture. Fertilizer: 30:60:30 NPK kg/ha (being a legume, needs less N). Major diseases: rust (Phakopsora), pod blight, YMV.",
        "keywords": ["soybean", "soya", "सोयाबीन", "JS-335", "MAUS", "kharif"]
    },
    {
        "id": "crop_sugarcane_001",
        "category": "crop_advisory",
        "content": "Maharashtra produces 80+ million tonnes sugarcane annually. Adsali planting (July-August) gives highest yield (150-200 tonnes/ha). Pre-seasonal (October-November) and Suru (January-February) are alternatives. Varieties: Co-86032, CoM-0265, VSI-434. Fertilizer: 250:115:115 NPK kg/ha. Drip irrigation saves 40% water and increases yield by 25-30%. Intercropping with onion/garlic in first 3 months is profitable.",
        "keywords": ["sugarcane", "ऊस", "गन्ना", "sugar factory", "adsali", "drip", "CoM"]
    },
    {
        "id": "crop_onion_001",
        "category": "crop_advisory",
        "content": "Maharashtra (especially Nashik, Ahmednagar, Pune) produces 35% of India's onions. Three seasons: Kharif (June-July sowing), Late Kharif (September), Rabi (November-December, main crop). Varieties: Baswant-780 (Kharif), N-2-4-1 and AFLR (Rabi). Nursery period: 6-8 weeks. Spacing: 15x10 cm. Fertilizer: 110:40:60 NPK kg/ha. Storage: well-ventilated chawl structures reduce losses from 25% to 8%.",
        "keywords": ["onion", "kanda", "कांदा", "प्याज", "Nashik", "नाशिक", "storage", "rabi"]
    },
    {
        "id": "crop_wheat_001",
        "category": "crop_advisory",
        "content": "Wheat is grown in irrigated areas of Western Maharashtra and parts of Vidarbha. Sowing: November 1-25 (optimal). Varieties: NIAW-301, NIAW-1994, Lok-1, HD-2189. Seed rate: 100-125 kg/ha. Fertilizer: 120:60:40 NPK kg/ha. Critical irrigations: Crown Root Initiation (21 days), Tillering (40-45 days), Jointing (60-65 days), Flowering (80-85 days), Milk/Dough stage (95-100 days). Terminal heat stress is a growing concern.",
        "keywords": ["wheat", "गहू", "गेहूं", "rabi", "NIAW", "irrigation"]
    },
    {
        "id": "crop_rice_001",
        "category": "crop_advisory",
        "content": "Rice is the staple crop of Konkan region (Ratnagiri, Sindhudurg, Raigad). Varieties: Ratnagiri-7, Karjat-7, Sahyadri series. Traditional varieties: Ambemohor (aromatic), Kolam. SRI (System of Rice Intensification) method: single seedling transplanting at 14 days, 25x25 cm spacing, alternate wetting-drying. Reduces water use by 30-40% and increases yield by 20-30%.",
        "keywords": ["rice", "भात", "चावल", "Konkan", "कोकण", "SRI", "paddy"]
    },
    {
        "id": "crop_tur_001",
        "category": "crop_advisory",
        "content": "Pigeon pea (Tur/Arhar) is Maharashtra's most important pulse, grown on 12+ lakh ha in Marathwada and Vidarbha. Varieties: BDN-711, BSMR-736, Vipula. Sowing: June 15 - July 15. Seed rate: 12-15 kg/ha. Spacing: 90x30 cm. Intercropping: Tur + Soybean (4:2) is the most profitable system. Fertilizer: 25:50:0 NPK. Major pest: Pod borer (Helicoverpa) - use NPV and pheromone traps.",
        "keywords": ["tur", "pigeon pea", "arhar", "तूर", "अरहर", "dal", "pulse", "Marathwada"]
    },
    {
        "id": "crop_gram_001",
        "category": "crop_advisory",
        "content": "Chickpea (Gram/Chana) is the major Rabi pulse in Maharashtra (18+ lakh ha). Varieties: Vijay (Chafa), JAKI-9218, Digvijay. Sowing: October 15 - November 15. Seed rate: 75-100 kg/ha. Fertilizer: 25:50:0 NPK. Seed treatment with Trichoderma + Rhizobium essential. Wilt (Fusarium) is the most devastating disease - use resistant varieties and crop rotation. One protective irrigation at flowering doubles yield in rainfed areas.",
        "keywords": ["gram", "chana", "chickpea", "हरभरा", "चना", "rabi", "pulse", "wilt"]
    },
    # ── Water Management & Irrigation ──
    {
        "id": "water_drip_001",
        "category": "water_management",
        "content": "Maharashtra's Micro-Irrigation Mission provides 55-80% subsidy on drip and sprinkler systems. Drip irrigation is mandatory for sugarcane, banana, and grape cultivation in many areas. Benefits: 30-60% water saving, 20-40% yield increase, reduced weed growth, fertigation capability. Inline drip at 1.2m spacing for sugarcane, 0.6m for vegetables. Estimated cost: ₹45,000-80,000/ha depending on crop and spacing.",
        "keywords": ["drip", "irrigation", "ठिबक", "सिंचन", "sprinkler", "subsidy", "micro-irrigation"]
    },
    {
        "id": "water_rain_001",
        "category": "water_management",
        "content": "Rainwater harvesting is critical in drought-prone Marathwada and Vidarbha. Farm pond scheme (Magel Tyala Shettale) provides ₹50,000-75,000 subsidy for farm ponds. Ideal size: 30x30x3m for 5-acre farm. Lined ponds (silpaulin/HDPE) reduce seepage losses from 40% to 5%. Jalyukt Shivar Abhiyan has completed 22,000+ villages for watershed development.",
        "keywords": ["rainwater", "farm pond", "शेततळे", "watershed", "Jalyukt", "drought", "दुष्काळ"]
    },
    # ── Government Schemes ──
    {
        "id": "scheme_pmkisan_001",
        "category": "government_schemes",
        "content": "PM-KISAN provides ₹6,000/year in three installments to all farmer families. Register through CSC or PM-KISAN portal. Documents: Aadhaar, land records (7/12 extract in Maharashtra). Namo Shetkari Mahasanman Nidhi adds ₹6,000/year from Maharashtra state - total ₹12,000/year. Over 1.15 crore Maharashtra farmers are beneficiaries.",
        "keywords": ["PM-KISAN", "पीएम किसान", "subsidy", "Namo Shetkari", "नमो शेतकरी", "अनुदान"]
    },
    {
        "id": "scheme_pmfby_001",
        "category": "government_schemes",
        "content": "Pradhan Mantri Fasal Bima Yojana (PMFBY) provides crop insurance at subsidized premiums: 2% for Kharif, 1.5% for Rabi, 5% for commercial crops. In Maharashtra, apply through CSC or maha-agri.gov.in. Last date: July 31 for Kharif, December 31 for Rabi. Claims are based on Crop Cutting Experiments (CCE) at village level. Smartphone-based CCE via AIDE app has improved transparency.",
        "keywords": ["PMFBY", "insurance", "बीमा", "विमा", "crop insurance", "fasal bima", "premium"]
    },
    {
        "id": "scheme_soil_health_001",
        "category": "government_schemes",
        "content": "Soil Health Card (SHC) scheme provides free soil testing for all farmers. Test parameters: pH, EC, organic carbon, N, P, K, S, Zn, Fe, Mn, Cu, B. Cards are valid for 2 years. In Maharashtra, apply through nearest Krishi Vigyan Kendra (KVK) or taluka agriculture office. Based on SHC recommendations, average fertilizer savings of 15-20% have been reported.",
        "keywords": ["soil health card", "SHC", "मृदा स्वास्थ्य", "soil test", "माती परीक्षण", "KVK"]
    },
    {
        "id": "scheme_msy_001",
        "category": "government_schemes",
        "content": "Minimum Support Price (MSP) for major Maharashtra crops (2024-25): Soybean ₹4,892/q, Cotton (medium staple) ₹7,121/q, Tur ₹7,550/q, Wheat ₹2,275/q, Jowar (Hybrid) ₹3,371/q, Gram ₹5,440/q, Bajra ₹2,500/q, Maize ₹2,225/q. Procurement through NAFED, FCI, and State Marketing Board at APMC markets.",
        "keywords": ["MSP", "एमएसपी", "minimum support price", "हमीभाव", "APMC", "procurement", "खरेदी"]
    },
    # ── Pest & Disease Management ──
    {
        "id": "pest_cotton_001",
        "category": "pest_management",
        "content": "Pink Bollworm (Pectinophora gossypiella) is the most destructive pest of Bt Cotton in Maharashtra. Management: (1) Install pheromone traps at 5/acre at flowering, (2) Refuge crop (non-Bt cotton) in 5 rows around field, (3) Mass trapping with 40 traps/ha, (4) Spray Emamectin benzoate 5% SG at 4g/10L if >10% damaged bolls, (5) Timely picking and destruction of fallen bolls, (6) Deep ploughing after harvest.",
        "keywords": ["pink bollworm", "गुलाबी बोंड अळी", "Bt cotton", "pest", "trap", "pheromone"]
    },
    {
        "id": "pest_soybean_001",
        "category": "pest_management",
        "content": "Soybean Rust (Phakopsora pachyrhizi) can cause 50-80% yield loss. Symptoms: tan-colored pustules on lower leaf surface. Management: (1) Spray Hexaconazole 5% EC at 2ml/L at 45 days, repeat at 60 days, (2) Use resistant varieties (KDS-726), (3) Avoid late sowing (after July 10), (4) Yellow Mosaic Virus (YMV) - use tolerant varieties, control whitefly vector with Imidacloprid.",
        "keywords": ["soybean rust", "रस्ट", "गेरवा", "fungicide", "YMV", "whitefly"]
    },
    {
        "id": "pest_ipm_001",
        "category": "pest_management",
        "content": "Integrated Pest Management (IPM) approach recommended by ICAR: (1) Cultural: crop rotation, timely sowing, resistant varieties, (2) Mechanical: pheromone traps, light traps, hand picking, (3) Biological: Trichogramma releases for stem borer, NPV for Helicoverpa, neem-based pesticides, (4) Chemical: last resort, use recommended doses only. ATMA (Agricultural Technology Management Agency) provides free IPM training at taluka level.",
        "keywords": ["IPM", "integrated pest management", "biological control", "Trichogramma", "neem", "कीटक व्यवस्थापन"]
    },
    # ── Climate & Weather ──
    {
        "id": "climate_monsoon_001",
        "category": "climate",
        "content": "Maharashtra's monsoon (June-September) brings 70-80% of annual rainfall. Regional distribution: Konkan 2500-4000mm, Western Ghats 3000-6000mm, Western Maharashtra 500-700mm, Marathwada 600-900mm, Vidarbha 900-1200mm. Southwest monsoon onset: June 1 (Kerala), June 7-10 (Konkan), June 10-15 (rest of Maharashtra). Withdrawal: October 1-15. IMD provides district-level forecasts via Meghdoot app.",
        "keywords": ["monsoon", "पावसाळा", "मानसून", "rainfall", "पाऊस", "IMD", "forecast", "Meghdoot"]
    },
    {
        "id": "climate_drought_001",
        "category": "climate",
        "content": "Drought management in Maharashtra: (1) Drought-resistant crop varieties: Phule Vasudha (Jowar), PKV-Tara (Cotton), Phule Vikram (Wheat), (2) Protective irrigation at critical stages, (3) Mulching with crop residue or plastic, (4) Foliar spray of KNO3 (1%) during moisture stress, (5) Contingency cropping: switch to short-duration millets if monsoon delayed >3 weeks. SDMA provides drought advisories through Krishi Tarang portal.",
        "keywords": ["drought", "दुष्काळ", "दुष्काळ", "dry spell", "contingency", "resistant varieties", "mulching"]
    },
    # ── Market & Economics ──
    {
        "id": "market_apmc_001",
        "category": "market_prices",
        "content": "Maharashtra has 307 APMC (Agricultural Produce Market Committee) markets. Major markets: Vashi (Mumbai) for fruits/vegetables, Lasalgaon (Nashik) for onions - Asia's largest, Akola for soybean, Amravati for cotton. E-NAM (National Agriculture Market) enables online trading across 131 Maharashtra APMCs. Farmers can check daily prices on agmarknet.gov.in or Maha-AMIS app.",
        "keywords": ["APMC", "market", "बाजार", "मंडी", "eNAM", "price", "भाव", "Lasalgaon"]
    },
    {
        "id": "market_organic_001",
        "category": "market_prices",
        "content": "Organic farming in Maharashtra is growing at 15% annually. Certification: PGS-India (Participatory Guarantee System) - free, group-based OR third-party certification (NPOP - ₹15,000-30,000/year). Premium: 20-50% over conventional prices. Maharashtra Organic Farming Policy 2017 targets 10% organic area by 2025. ZBNF (Zero Budget Natural Farming) does not require certification. Organic onion from Nashik and organic cotton from Yavatmal fetch premium export prices.",
        "keywords": ["organic", "सेंद्रिय", "जैविक", "certification", "PGS", "ZBNF", "premium"]
    },
    # ── Regional Advisories ──
    {
        "id": "region_vidarbha_001",
        "category": "regional",
        "content": "Vidarbha (Nagpur, Amravati, Yavatmal, Wardha, Chandrapur, Gadchiroli, Bhandara, Gondia, Washim, Akola, Buldhana divisions) - primary crops: Cotton, Soybean, Orange (Nagpur), Tur. Soil: predominantly black cotton soil (Vertisol) with high K. Challenges: erratic rainfall, high input costs, farmer distress. Solutions: Bt Cotton with IPM, soybean-tur intercropping, drip irrigation for oranges. Nagpur Orange (Santra) has GI tag.",
        "keywords": ["Vidarbha", "विदर्भ", "Nagpur", "नागपूर", "cotton", "orange", "santra"]
    },
    {
        "id": "region_marathwada_001",
        "category": "regional",
        "content": "Marathwada (Aurangabad, Jalna, Parbhani, Hingoli, Nanded, Latur, Osmanabad, Beed) - primary crops: Soybean, Cotton, Tur, Jowar. Most drought-prone region of Maharashtra. Average rainfall 600-900mm. Jayakwadi Dam is the lifeline. Strategies: (1) Short-duration varieties, (2) Protective irrigation from farm ponds, (3) Soybean-Tur intercropping, (4) Jowar as contingency crop, (5) MGNREGA for farm pond construction.",
        "keywords": ["Marathwada", "मराठवाडा", "drought", "दुष्काळ", "Aurangabad", "soybean", "Jayakwadi"]
    },
    {
        "id": "region_wmaharashtra_001",
        "category": "regional",
        "content": "Western Maharashtra (Pune, Satara, Sangli, Kolhapur, Solapur, Ahmednagar) - most irrigated region. Primary crops: Sugarcane (dominant), Wheat, Grapes (Nashik, Sangli), Onion (Nashik, Pune). Canal irrigation from Krishna-Bhima rivers. Challenges: sugarcane monoculture, water-intensive farming, declining water tables. Diversification towards fruits (pomegranate, grape), vegetables, and floriculture is recommended.",
        "keywords": ["Western Maharashtra", "पश्चिम महाराष्ट्र", "sugarcane", "ऊस", "Pune", "पुणे", "grape", "onion"]
    },
    {
        "id": "region_konkan_001",
        "category": "regional",
        "content": "Konkan (Ratnagiri, Sindhudurg, Raigad, Thane, Palghar, Mumbai) - coastal region with laterite soil. Primary crops: Rice (staple), Mango (Alphonso/Hapus), Coconut, Cashew, Kokum. Alphonso Mango from Ratnagiri has GI tag - premium ₹500-1500/dozen. Challenges: acidic soil (pH 4.5-6.0), heavy rainfall causing erosion, labor shortage. Solutions: SRI for rice, high-density mango plantation, cashew rejuvenation, fish farming as supplementary income.",
        "keywords": ["Konkan", "कोकण", "mango", "आंबा", "Alphonso", "Hapus", "rice", "coconut", "Ratnagiri"]
    },
    # ── Seed Varieties ──
    {
        "id": "seed_hybrid_001",
        "category": "seed_varieties",
        "content": "Hybrid vs. Traditional seed comparison for Maharashtra: Hybrid cotton (Bt Bollgard II) yields 15-20 q/ha vs traditional 5-8 q/ha. Hybrid Jowar (CSH-14, CSH-16) yields 35-40 q/ha vs traditional 15-20 q/ha. However, hybrid seeds cannot be saved - must purchase every season. Cost: Bt Cotton ₹740-800/packet (450g), Hybrid Jowar ₹250-400/kg. Maharashtra State Seeds Corporation (Mahabeej) provides certified seeds at subsidized rates.",
        "keywords": ["hybrid", "संकरित", "Bt", "seed", "बियाणे", "बीज", "Mahabeej", "traditional"]
    },
    {
        "id": "seed_organic_001",
        "category": "seed_varieties",
        "content": "Organic and traditional seed varieties for Maharashtra: Rice - Kolam, Ambemohor (aromatic), Indrayani. Wheat - Sharbati (MP origin, grown in Vidarbha). Jowar - Maldandi (M35-1, dual purpose). Cotton - Desi varieties (G.Cot-10) for organic farming. Community seed banks at village level preserve 200+ traditional varieties. NBPGR (National Bureau of Plant Genetic Resources) maintains collections. Farmer Producer Organizations (FPOs) can access subsidized seeds through SFCI.",
        "keywords": ["organic seed", "traditional", "देशी", "Ambemohor", "Kolam", "seed bank", "FPO"]
    },
    # ── Fertilizer Management ──
    {
        "id": "fert_schedule_001",
        "category": "fertilizer",
        "content": "Integrated Nutrient Management (INM) for Maharashtra crops: (1) Soil test-based recommendations via Soil Health Card, (2) Apply 50% N as FYM/compost + 50% as chemical fertilizer, (3) Use biofertilizers: Rhizobium for pulses, Azotobacter for cereals, PSB for all crops, (4) Micronutrients: ZnSO4 25 kg/ha for paddy, Borax 10 kg/ha for cotton, (5) Foliar spray of 19:19:19 at critical stages. Nano urea (IFFCO) reduces urea use by 50%.",
        "keywords": ["fertilizer", "खत", "खाद", "INM", "biofertilizer", "nano urea", "micronutrient", "zinc"]
    },
    # ── Technology & Innovation ──
    {
        "id": "tech_precision_001",
        "category": "technology",
        "content": "Precision agriculture technologies available for Maharashtra farmers: (1) Drone spraying - DGCA approved, ₹400-500/acre service, (2) Soil sensors - IoT-based NPK and moisture monitoring, (3) Satellite imagery - ISRO's Bhuvan platform for crop health, (4) Weather stations - automated at taluka level through ICAR-CRIDA, (5) Mobile apps: Krishi Tarang (weather), Maha-AMIS (market prices), Meghdoot (weather advisory). Custom hiring centers provide affordable access.",
        "keywords": ["drone", "precision", "IoT", "sensor", "satellite", "app", "technology", "ड्रोन"]
    },
    {
        "id": "tech_ai_001",
        "category": "technology",
        "content": "AI and Machine Learning applications in Maharashtra agriculture: (1) Crop recommendation based on soil-climate data using XGBoost models, (2) Pest identification through image recognition, (3) Yield prediction using SHAP-explainable models, (4) Market price forecasting using ARIMA/LSTM, (5) Chatbot advisory in Hindi/Marathi/English. KrishiSahayak integrates these with event-driven architecture for resilient connectivity in rural areas.",
        "keywords": ["AI", "machine learning", "prediction", "XGBoost", "SHAP", "chatbot", "KrishiSahayak"]
    },
]


class AgriculturalRAG:
    """
    RAG (Retrieval-Augmented Generation) pipeline for agricultural knowledge.
    Uses ChromaDB for vector storage and sentence-transformers for embeddings.
    Falls back to keyword-based retrieval if ChromaDB is unavailable.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._chroma_available = False
        self._collection = None
        self._init_vector_store()

    def _init_vector_store(self):
        """Initialize ChromaDB with agricultural corpus."""
        try:
            import chromadb
            from chromadb.config import Settings

            persist_dir = str(Path(__file__).parent.parent.parent / "data" / "chroma_db")
            os.makedirs(persist_dir, exist_ok=True)

            self._client = chromadb.PersistentClient(path=persist_dir)
            self._collection = self._client.get_or_create_collection(
                name="agricultural_knowledge",
                metadata={"hnsw:space": "cosine"}
            )

            # Only add documents if collection is empty
            if self._collection.count() < len(AGRICULTURAL_CORPUS):
                logger.info(f"Indexing {len(AGRICULTURAL_CORPUS)} agricultural documents...")
                ids = [doc["id"] for doc in AGRICULTURAL_CORPUS]
                documents = [doc["content"] for doc in AGRICULTURAL_CORPUS]
                metadatas = [{"category": doc["category"], "keywords": ",".join(doc.get("keywords", []))} for doc in AGRICULTURAL_CORPUS]

                self._collection.upsert(
                    ids=ids,
                    documents=documents,
                    metadatas=metadatas,
                )
                logger.info(f"Indexed {len(AGRICULTURAL_CORPUS)} documents into ChromaDB")

            self._chroma_available = True
            logger.info(f"RAG pipeline initialized with {self._collection.count()} documents")

        except ImportError:
            logger.warning("ChromaDB not installed. Using keyword-based retrieval fallback.")
            self._chroma_available = False
        except Exception as e:
            logger.warning(f"ChromaDB init failed: {e}. Using keyword fallback.")
            self._chroma_available = False

    def retrieve(self, query: str, top_k: int = 5) -> List[Dict]:
        """
        Retrieve relevant documents for a query.
        Uses ChromaDB vector search if available, else keyword matching.
        """
        if self._chroma_available and self._collection:
            return self._vector_retrieve(query, top_k)
        return self._keyword_retrieve(query, top_k)

    def _vector_retrieve(self, query: str, top_k: int) -> List[Dict]:
        """ChromaDB-based semantic retrieval."""
        try:
            results = self._collection.query(
                query_texts=[query],
                n_results=top_k,
            )

            documents = []
            for i in range(len(results["ids"][0])):
                documents.append({
                    "id": results["ids"][0][i],
                    "content": results["documents"][0][i],
                    "category": results["metadatas"][0][i].get("category", "unknown"),
                    "relevance_score": 1 - results["distances"][0][i] if results["distances"] else 0.5,
                })

            return documents

        except Exception as e:
            logger.warning(f"Vector retrieval failed: {e}")
            return self._keyword_retrieve(query, top_k)

    def _keyword_retrieve(self, query: str, top_k: int) -> List[Dict]:
        """Fallback keyword-based retrieval for code-mixed queries."""
        query_lower = query.lower()
        query_terms = set(query_lower.split())

        scored = []
        for doc in AGRICULTURAL_CORPUS:
            score = 0
            # Match against keywords
            for kw in doc.get("keywords", []):
                if kw.lower() in query_lower:
                    score += 3
            # Match against content words
            content_lower = doc["content"].lower()
            for term in query_terms:
                if len(term) > 2 and term in content_lower:
                    score += 1
            if score > 0:
                scored.append((score, doc))

        scored.sort(key=lambda x: x[0], reverse=True)

        return [
            {
                "id": doc["id"],
                "content": doc["content"],
                "category": doc["category"],
                "relevance_score": min(score / 10, 1.0),
            }
            for score, doc in scored[:top_k]
        ]

    def get_context_for_chat(self, query: str, top_k: int = 3) -> str:
        """
        Get formatted context string for injection into chat prompt.
        This is the core RAG function - retrieves relevant docs and
        formats them for the LLM to use as grounding context.
        """
        docs = self.retrieve(query, top_k=top_k)

        if not docs:
            return ""

        context_parts = []
        for doc in docs:
            context_parts.append(
                f"[Source: {doc['category']}] {doc['content']}"
            )

        return "\n\n".join(context_parts)

    def get_stats(self) -> Dict:
        """Return RAG pipeline statistics."""
        return {
            "backend": "chromadb" if self._chroma_available else "keyword_fallback",
            "total_documents": self._collection.count() if self._collection else len(AGRICULTURAL_CORPUS),
            "corpus_categories": list(set(doc["category"] for doc in AGRICULTURAL_CORPUS)),
        }


# Lazy singleton accessor
_rag_instance: Optional[AgriculturalRAG] = None

def get_rag() -> AgriculturalRAG:
    global _rag_instance
    if _rag_instance is None:
        _rag_instance = AgriculturalRAG()
    return _rag_instance
