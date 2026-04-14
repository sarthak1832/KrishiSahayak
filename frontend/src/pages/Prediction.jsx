import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Loader, FlaskConical, CloudRain, MapPin, Navigation, Cloud } from 'lucide-react'
import CropCard from '../components/CropCard'
import ImageUpload from '../components/ImageUpload'
import { predictionApi } from '../utils/api'

const InputField = ({ name, label, min, max, step = '0.1', placeholder, value, onChange }) => (
  <div>
    <label className="block text-sm font-medium text-gray-700 mb-1">{label}</label>
    <input
      type="number"
      name={name}
      value={value}
      onChange={onChange}
      min={min} max={max} step={step}
      placeholder={placeholder || `${min} - ${max}`}
      required
      className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-krishi-500 focus:border-transparent"
    />
  </div>
)

const MAHARASHTRA_DISTRICTS = [
  "Ahmednagar","Akola","Amravati","Aurangabad","Beed","Bhandara","Buldhana",
  "Chandrapur","Dhule","Gadchiroli","Gondia","Hingoli","Jalgaon","Jalna",
  "Kolhapur","Latur","Mumbai","Nagpur","Nanded","Nandurbar","Nashik",
  "Osmanabad","Palghar","Parbhani","Pune","Raigad","Ratnagiri","Sangli",
  "Satara","Sindhudurg","Solapur","Thane","Wardha","Washim","Yavatmal"
]

const DEFAULT_FORM = {
  N: '', P: '', K: '', pH: '', temperature: '', humidity: '', rainfall: '', district: ''
}

export default function Prediction() {
  const { t } = useTranslation()
  const [form, setForm] = useState(DEFAULT_FORM)
  const [loading, setLoading] = useState(false)
  const [results, setResults] = useState(null)
  const [error, setError] = useState('')
  const [weatherLoading, setWeatherLoading] = useState(false)
  const [locationLoading, setLocationLoading] = useState(false)
  const [weatherInfo, setWeatherInfo] = useState(null)

  const handleChange = (e) => {
    setForm(prev => ({ ...prev, [e.target.name]: e.target.value }))
  }

  const handleOcrExtracted = (data) => {
    setForm(prev => ({
      ...prev,
      N: data.N?.toString() || prev.N,
      P: data.P?.toString() || prev.P,
      K: data.K?.toString() || prev.K,
      pH: data.pH?.toString() || prev.pH,
    }))
  }

  // ── Detect location via GPS ───────────────────────────────────
  const detectLocation = () => {
    if (!navigator.geolocation) {
      setError(t('predict.location_unsupported'))
      return
    }
    setLocationLoading(true)
    setError('')

    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const { latitude, longitude } = pos.coords
        // Find nearest Maharashtra district
        let nearest = 'Pune'
        let minDist = Infinity
        const districtCoords = {
          "Ahmednagar": [19.09, 74.73], "Akola": [20.71, 77.00], "Amravati": [20.93, 77.78],
          "Aurangabad": [19.88, 75.34], "Beed": [18.99, 75.76], "Bhandara": [21.17, 79.65],
          "Buldhana": [20.53, 76.18], "Chandrapur": [19.97, 79.30], "Dhule": [20.90, 74.78],
          "Gadchiroli": [20.18, 80.00], "Gondia": [21.46, 80.22], "Hingoli": [19.72, 77.15],
          "Jalgaon": [21.01, 75.57], "Jalna": [19.84, 75.88], "Kolhapur": [16.70, 74.24],
          "Latur": [18.40, 76.57], "Mumbai": [19.08, 72.88], "Nagpur": [21.15, 79.09],
          "Nanded": [19.15, 77.32], "Nandurbar": [21.37, 74.24], "Nashik": [20.00, 73.78],
          "Osmanabad": [18.18, 76.04], "Palghar": [19.69, 72.77], "Parbhani": [19.27, 76.77],
          "Pune": [18.52, 73.86], "Raigad": [18.52, 73.18], "Ratnagiri": [16.99, 73.30],
          "Sangli": [16.85, 74.56], "Satara": [17.68, 74.00], "Sindhudurg": [16.35, 73.75],
          "Solapur": [17.66, 75.91], "Thane": [19.22, 72.98], "Wardha": [20.74, 78.60],
          "Washim": [20.11, 77.13], "Yavatmal": [20.39, 78.12],
        }
        for (const [name, [lat, lon]] of Object.entries(districtCoords)) {
          const d = Math.sqrt((lat - latitude) ** 2 + (lon - longitude) ** 2)
          if (d < minDist) { minDist = d; nearest = name }
        }
        setForm(prev => ({ ...prev, district: nearest }))
        setLocationLoading(false)
        fetchWeather(nearest)
      },
      () => {
        setError(t('predict.location_denied'))
        setLocationLoading(false)
      },
      { timeout: 10000 }
    )
  }

  // ── Fetch weather for district ────────────────────────────────
  const fetchWeather = async (district) => {
    if (!district) return
    setWeatherLoading(true)
    try {
      const res = await predictionApi.getWeather(district)
      const w = res.data
      setForm(prev => ({
        ...prev,
        temperature: Math.round(w.temperature).toString(),
        humidity: Math.round(w.humidity).toString(),
        rainfall: w.annual_rainfall_avg.toString(),
      }))
      setWeatherInfo(w)
    } catch {
      // Silently fail — user can fill manually
    } finally {
      setWeatherLoading(false)
    }
  }

  const handleDistrictChange = (e) => {
    const district = e.target.value
    setForm(prev => ({ ...prev, district }))
    if (district) fetchWeather(district)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    setResults(null)

    try {
      const response = await predictionApi.predict({
        N: parseFloat(form.N),
        P: parseFloat(form.P),
        K: parseFloat(form.K),
        ph: parseFloat(form.pH),
        temperature: parseFloat(form.temperature),
        humidity: parseFloat(form.humidity),
        rainfall: parseFloat(form.rainfall),
        district: form.district,
      })
      setResults(response.data)
    } catch (err) {
      setError(err.response?.data?.detail || t('predict.error_generic'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-5xl mx-auto px-4 py-8">
      <div className="text-center mb-8">
        <h1 className="text-3xl font-bold text-krishi-800">{t('predict.title')}</h1>
        <p className="text-gray-600 mt-2">{t('predict.subtitle')}</p>
      </div>

      <div className="grid md:grid-cols-2 gap-8">
        {/* Form */}
        <div className="bg-white rounded-2xl shadow-lg p-6">
          {/* Soil Image Upload */}
          <div className="mb-6">
            <ImageUpload onExtracted={handleOcrExtracted} />
          </div>

          <form onSubmit={handleSubmit} className="space-y-5">
            {/* Soil Nutrients */}
            <div>
              <h2 className="text-lg font-semibold text-gray-700 mb-3 flex items-center gap-2">
                <FlaskConical className="w-5 h-5 text-krishi-600" />
                {t('predict.soil_section')}
              </h2>
              <div className="grid grid-cols-3 gap-3">
                <InputField name="N" label={t('predict.nitrogen')} min="0" max="500" value={form.N} onChange={handleChange} />
                <InputField name="P" label={t('predict.phosphorus')} min="0" max="200" value={form.P} onChange={handleChange} />
                <InputField name="K" label={t('predict.potassium')} min="0" max="800" value={form.K} onChange={handleChange} />
              </div>
              <div className="mt-3">
                <InputField name="pH" label={t('predict.ph')} min="3" max="10" step="0.1" value={form.pH} onChange={handleChange} />
              </div>
            </div>

            {/* District + Location */}
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="text-sm font-medium text-gray-700 flex items-center gap-1">
                  <MapPin className="w-4 h-4 text-red-500" />
                  {t('predict.district')}
                </label>
                <button
                  type="button"
                  onClick={detectLocation}
                  disabled={locationLoading}
                  className="text-xs bg-blue-50 text-blue-600 px-2 py-1 rounded-full hover:bg-blue-100 transition flex items-center gap-1"
                >
                  {locationLoading ? <Loader className="w-3 h-3 animate-spin" /> : <Navigation className="w-3 h-3" />}
                  {t('predict.detect_location')}
                </button>
              </div>
              <select
                name="district"
                value={form.district}
                onChange={handleDistrictChange}
                required
                className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-krishi-500"
              >
                <option value="">{t('predict.district')}</option>
                {MAHARASHTRA_DISTRICTS.map(d => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
            </div>

            {/* Climate */}
            <div>
              <div className="flex items-center justify-between mb-3">
                <h2 className="text-lg font-semibold text-gray-700 flex items-center gap-2">
                  <CloudRain className="w-5 h-5 text-blue-500" />
                  {t('predict.climate_section')}
                </h2>
                {weatherLoading && (
                  <span className="text-xs text-blue-500 flex items-center gap-1">
                    <Loader className="w-3 h-3 animate-spin" /> {t('predict.fetching_weather')}
                  </span>
                )}
              </div>
              {weatherInfo && (
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-2 mb-3 flex items-center gap-2 text-xs text-blue-700">
                  <Cloud className="w-4 h-4" />
                  {t('predict.weather_filled')} {weatherInfo.district}
                </div>
              )}
              <div className="grid grid-cols-3 gap-3">
                <InputField name="temperature" label={t('predict.temperature')} min="5" max="50" value={form.temperature} onChange={handleChange} />
                <InputField name="humidity" label={t('predict.humidity')} min="10" max="100" value={form.humidity} onChange={handleChange} />
                <InputField name="rainfall" label={t('predict.rainfall')} min="50" max="5000" step="10" value={form.rainfall} onChange={handleChange} />
              </div>
            </div>

            {/* Submit */}
            <button
              type="submit"
              disabled={loading}
              className="w-full bg-krishi-600 text-white font-bold py-3 rounded-xl hover:bg-krishi-700 disabled:opacity-50 transition flex items-center justify-center gap-2"
            >
              {loading ? (
                <><Loader className="w-5 h-5 animate-spin" /> {t('predict.loading')}</>
              ) : (
                t('predict.submit')
              )}
            </button>
          </form>

          {error && (
            <div className="mt-4 bg-red-50 border border-red-200 rounded-lg p-3 text-red-700 text-sm">
              {error}
            </div>
          )}
        </div>

        {/* Results */}
        <div>
          {results ? (
            <div className="animate-slide-up">
              <h2 className="text-xl font-bold text-gray-800 mb-4">
                {t('predict.results_title')} — {results.district}
              </h2>
              <div className="space-y-4">
                {results.predictions.map((crop, i) => (
                  <CropCard key={crop.crop} crop={crop} rank={i + 1} />
                ))}
              </div>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-full text-gray-400 py-20">
              <span className="text-6xl mb-4">🌿</span>
              <p className="text-lg">{t('predict.empty_state')}</p>
              <p className="text-sm mt-2">{t('predict.empty_hint')}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
