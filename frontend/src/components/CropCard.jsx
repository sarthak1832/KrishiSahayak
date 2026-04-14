/**
 * CropCard - Displays a single crop recommendation
 * Shows crop name, confidence bar, season, and details
 */
import { useTranslation } from 'react-i18next'
import { ChevronDown, ChevronUp, Droplets, Clock, TrendingUp, Sprout } from 'lucide-react'
import { useState } from 'react'

export default function CropCard({ crop, rank }) {
  const { t } = useTranslation()
  const [expanded, setExpanded] = useState(rank === 1) // First card expanded by default

  const rankColors = {
    1: 'border-yellow-400 bg-yellow-50',
    2: 'border-gray-300 bg-gray-50',
    3: 'border-amber-600 bg-amber-50',
  }

  const rankBadge = {
    1: '🥇',
    2: '🥈',
    3: '🥉',
  }

  const confidenceColor = crop.confidence >= 70
    ? 'bg-krishi-500'
    : crop.confidence >= 50
      ? 'bg-yellow-500'
      : 'bg-orange-500'

  return (
    <div className={`border-2 rounded-xl overflow-hidden shadow-md transition-all ${rankColors[rank] || 'border-gray-200 bg-white'}`}>
      {/* Header */}
      <div
        className="flex items-center justify-between p-4 cursor-pointer"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-center gap-3">
          <span className="text-3xl">{crop.emoji || '🌱'}</span>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-lg">{rankBadge[rank]}</span>
              <h3 className="text-xl font-bold text-gray-800">{crop.crop}</h3>
            </div>
            {/* Confidence bar */}
            <div className="flex items-center gap-2 mt-1">
              <div className="w-32 bg-gray-200 rounded-full h-2">
                <div
                  className={`h-2 rounded-full ${confidenceColor} transition-all duration-500`}
                  style={{ width: `${crop.confidence}%` }}
                />
              </div>
              <span className="text-sm font-semibold text-gray-600">{crop.confidence}%</span>
            </div>
          </div>
        </div>
        {expanded ? <ChevronUp className="text-gray-500" /> : <ChevronDown className="text-gray-500" />}
      </div>

      {/* Expanded Details */}
      {expanded && (
        <div className="px-4 pb-4 space-y-3 animate-fade-in">
          {/* Quick info row */}
          <div className="grid grid-cols-3 gap-3">
            <div className="bg-white rounded-lg p-2 text-center shadow-sm">
              <Clock className="w-4 h-4 text-krishi-600 mx-auto mb-1" />
              <p className="text-xs text-gray-500">{t('predict.duration')}</p>
              <p className="text-sm font-semibold">{crop.duration_days} days</p>
            </div>
            <div className="bg-white rounded-lg p-2 text-center shadow-sm">
              <Droplets className="w-4 h-4 text-blue-500 mx-auto mb-1" />
              <p className="text-xs text-gray-500">{t('predict.water_need')}</p>
              <p className="text-sm font-semibold">{crop.water_need}</p>
            </div>
            <div className="bg-white rounded-lg p-2 text-center shadow-sm">
              <TrendingUp className="w-4 h-4 text-green-600 mx-auto mb-1" />
              <p className="text-xs text-gray-500">{t('predict.price')}</p>
              <p className="text-xs font-semibold">{crop.market_price_range}</p>
            </div>
          </div>

          {/* Season */}
          <div className="bg-white rounded-lg p-3 shadow-sm">
            <p className="text-sm font-medium text-gray-600">
              🗓️ {t('predict.season')}: <span className="text-krishi-700 font-semibold">{crop.season}</span>
            </p>
          </div>

          {/* Growth stages timeline */}
          {crop.growth_stages?.length > 0 && (
            <div className="bg-white rounded-lg p-3 shadow-sm">
              <p className="text-sm font-semibold text-gray-700 mb-2">📈 Growth Stages</p>
              <div className="flex flex-wrap gap-1">
                {crop.growth_stages.map((stage, i) => (
                  <span key={i} className="text-xs bg-krishi-100 text-krishi-800 px-2 py-1 rounded-full">
                    {i + 1}. {stage}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Seed Varieties */}
          {crop.varieties && crop.varieties.length > 0 && (
            <div className="bg-white rounded-lg p-3 shadow-sm">
              <p className="text-sm font-semibold text-gray-700 mb-2 flex items-center gap-1">
                <Sprout className="w-4 h-4 text-krishi-600" /> {t('predict.varieties_title')}
              </p>
              <div className="grid grid-cols-1 gap-1.5">
                {crop.varieties.map((v, i) => (
                  <div key={i} className="flex items-center justify-between bg-krishi-50 rounded-lg px-3 py-1.5">
                    <span className="text-xs font-medium text-gray-800">{v.name}</span>
                    <span className="text-xs text-krishi-700 bg-krishi-100 px-2 py-0.5 rounded-full">{v.type}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* SHAP Feature Explanations */}
          {crop.shap_explanation?.length > 0 && (
            <div className="bg-white rounded-lg p-3 shadow-sm">
              <p className="text-sm font-semibold text-gray-700 mb-2">{t('predict.shap_title')}</p>
              <div className="space-y-1.5">
                {crop.shap_explanation.slice(0, 5).map((s, i) => {
                  const maxImportance = crop.shap_explanation[0]?.importance || 1
                  const pct = Math.min((s.importance / maxImportance) * 100, 100)
                  return (
                    <div key={i} className="flex items-center gap-2">
                      <span className="text-xs text-gray-600 w-28 truncate">{s.feature}</span>
                      <div className="flex-1 bg-gray-100 rounded-full h-2">
                        <div className="h-2 rounded-full bg-purple-500 transition-all" style={{ width: `${pct}%` }} />
                      </div>
                      <span className="text-xs text-gray-500 w-10 text-right">{s.importance.toFixed(2)}</span>
                    </div>
                  )
                })}
              </div>
              <p className="text-xs text-gray-400 mt-1">{t('predict.shap_hint')}</p>
            </div>
          )}

          {/* Tips */}
          {crop.tips && (
            <div className="bg-krishi-50 border border-krishi-200 rounded-lg p-3">
              <p className="text-sm text-krishi-800">
                💡 <span className="font-semibold">Tip:</span> {crop.tips}
              </p>
            </div>
          )}

          {/* Demo mode warning */}
          {crop.demo_mode && (
            <div className="bg-yellow-50 border border-yellow-300 rounded-lg p-2">
              <p className="text-xs text-yellow-700">⚠️ Demo mode - Train model for real predictions</p>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
