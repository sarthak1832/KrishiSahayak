import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { Sprout, Brain, Globe, MapPin, MessageCircle, ArrowRight } from 'lucide-react'

const STATS = [
  { label: 'Districts Covered', value: '36', icon: '📍' },
  { label: 'Crops Supported', value: '15+', icon: '🌾' },
  { label: 'Training Records', value: '50,000', icon: '📊' },
  { label: 'Languages', value: '3', icon: '🗣️' },
]

const CROPS = [
  { name: 'Cotton', emoji: '🌼', region: 'Vidarbha' },
  { name: 'Sugarcane', emoji: '🎋', region: 'W. Maharashtra' },
  { name: 'Orange', emoji: '🍊', region: 'Nagpur' },
  { name: 'Grapes', emoji: '🍇', region: 'Nashik' },
  { name: 'Onion', emoji: '🧅', region: 'Nashik' },
  { name: 'Mango', emoji: '🥭', region: 'Konkan' },
  { name: 'Soybean', emoji: '🟡', region: 'Marathwada' },
  { name: 'Rice', emoji: '🌾', region: 'Konkan' },
]

export default function Home() {
  const { t } = useTranslation()

  return (
    <div className="animate-fade-in">
      {/* Hero Section */}
      <section className="bg-gradient-to-br from-krishi-700 via-krishi-600 to-krishi-500 text-white py-20 px-4">
        <div className="max-w-4xl mx-auto text-center">
          <div className="flex justify-center mb-4">
            <span className="text-6xl">🌾</span>
          </div>
          <h1 className="text-4xl md:text-5xl font-bold mb-4">
            {t('home.hero_title')}
          </h1>
          <p className="text-xl text-krishi-100 mb-8 max-w-2xl mx-auto">
            {t('home.hero_subtitle')}
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Link
              to="/predict"
              className="bg-white text-krishi-700 font-bold px-8 py-3 rounded-xl hover:bg-krishi-50 transition flex items-center justify-center gap-2"
            >
              {t('home.hero_cta')}
              <ArrowRight className="w-5 h-5" />
            </Link>
            <Link
              to="/chatbot"
              className="border-2 border-white text-white font-bold px-8 py-3 rounded-xl hover:bg-krishi-600 transition flex items-center justify-center gap-2"
            >
              <MessageCircle className="w-5 h-5" />
              Ask AI Assistant
            </Link>
          </div>
        </div>
      </section>

      {/* Stats Bar */}
      <section className="bg-krishi-800 text-white py-6">
        <div className="max-w-4xl mx-auto px-4 grid grid-cols-2 md:grid-cols-4 gap-4 text-center">
          {STATS.map((stat) => (
            <div key={stat.label}>
              <div className="text-2xl">{stat.icon}</div>
              <div className="text-2xl font-bold text-krishi-300">{stat.value}</div>
              <div className="text-sm text-krishi-400">{stat.label}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Features */}
      <section className="py-16 px-4 max-w-6xl mx-auto">
        <h2 className="text-3xl font-bold text-center text-gray-800 mb-12">
          {t('home.features_title')}
        </h2>
        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
          {[
            { icon: <Brain className="w-8 h-8 text-krishi-600" />, title: t('home.feature1_title'), desc: t('home.feature1_desc') },
            { icon: <Globe className="w-8 h-8 text-blue-500" />, title: t('home.feature2_title'), desc: t('home.feature2_desc') },
            { icon: <MapPin className="w-8 h-8 text-red-500" />, title: t('home.feature3_title'), desc: t('home.feature3_desc') },
            { icon: <MessageCircle className="w-8 h-8 text-purple-500" />, title: t('home.feature4_title'), desc: t('home.feature4_desc') },
          ].map((f, i) => (
            <div key={i} className="bg-white rounded-xl p-6 shadow-md hover:shadow-lg transition text-center">
              <div className="flex justify-center mb-3">{f.icon}</div>
              <h3 className="font-bold text-gray-800 mb-2">{f.title}</h3>
              <p className="text-sm text-gray-600">{f.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Maharashtra Crops Grid */}
      <section className="py-12 px-4 bg-krishi-50">
        <div className="max-w-4xl mx-auto">
          <h2 className="text-2xl font-bold text-center text-gray-800 mb-8">
            🗺️ Maharashtra's Major Crops
          </h2>
          <div className="grid grid-cols-4 md:grid-cols-8 gap-3">
            {CROPS.map((crop) => (
              <Link to="/predict" key={crop.name}
                className="bg-white rounded-xl p-3 text-center shadow-sm hover:shadow-md transition hover:scale-105">
                <div className="text-2xl mb-1">{crop.emoji}</div>
                <div className="text-xs font-semibold text-gray-700">{crop.name}</div>
                <div className="text-xs text-gray-400">{crop.region}</div>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-16 px-4 text-center">
        <div className="max-w-2xl mx-auto bg-gradient-to-r from-krishi-600 to-krishi-700 text-white rounded-2xl p-10 shadow-xl">
          <h2 className="text-3xl font-bold mb-3">Ready to optimize your harvest? 🌱</h2>
          <p className="text-krishi-100 mb-6">Enter your soil data and get AI-powered crop recommendations in seconds</p>
          <Link to="/predict"
            className="bg-white text-krishi-700 font-bold px-8 py-3 rounded-xl hover:bg-krishi-50 transition inline-flex items-center gap-2">
            Start Free Analysis <ArrowRight className="w-5 h-5" />
          </Link>
        </div>
      </section>
    </div>
  )
}
