import { useState, useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { useAuth } from '../context/AuthContext'
import { Navigate, Link } from 'react-router-dom'
import { predictionApi } from '../utils/api'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import { History, TrendingUp, MapPin, Calendar } from 'lucide-react'

export default function Dashboard() {
  const { t } = useTranslation()
  const { user } = useAuth()
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!user) return
    predictionApi.getHistory()
      .then(res => setHistory(res.data))
      .catch(() => setHistory([]))
      .finally(() => setLoading(false))
  }, [user])

  if (!user) return <Navigate to="/login" />

  // Build chart data from history
  const cropCounts = history.reduce((acc, pred) => {
    acc[pred.topCrop] = (acc[pred.topCrop] || 0) + 1
    return acc
  }, {})
  const chartData = Object.entries(cropCounts)
    .map(([crop, count]) => ({ crop, count }))
    .sort((a, b) => b.count - a.count)
    .slice(0, 8)

  return (
    <div className="max-w-5xl mx-auto px-4 py-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-800">
          👨‍🌾 {t('dashboard.title')}
        </h1>
        <p className="text-gray-500 mt-1">
          Welcome back, <span className="font-semibold text-krishi-700">{user.name}</span>
          {user.district && ` | 📍 ${user.district}`}
        </p>
      </div>

      {/* Stats cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
        <div className="bg-krishi-50 border border-krishi-200 rounded-xl p-4 text-center">
          <History className="w-6 h-6 text-krishi-600 mx-auto mb-1" />
          <p className="text-2xl font-bold text-krishi-700">{history.length}</p>
          <p className="text-sm text-gray-500">Total Predictions</p>
        </div>
        <div className="bg-blue-50 border border-blue-200 rounded-xl p-4 text-center">
          <TrendingUp className="w-6 h-6 text-blue-600 mx-auto mb-1" />
          <p className="text-2xl font-bold text-blue-700">{chartData[0]?.crop || '-'}</p>
          <p className="text-sm text-gray-500">Most Recommended</p>
        </div>
        <div className="bg-orange-50 border border-orange-200 rounded-xl p-4 text-center">
          <MapPin className="w-6 h-6 text-orange-600 mx-auto mb-1" />
          <p className="text-2xl font-bold text-orange-700">{user.district || 'N/A'}</p>
          <p className="text-sm text-gray-500">Your District</p>
        </div>
        <div className="bg-purple-50 border border-purple-200 rounded-xl p-4 text-center">
          <Calendar className="w-6 h-6 text-purple-600 mx-auto mb-1" />
          <p className="text-2xl font-bold text-purple-700">
            {history[0]
              ? new Date(history[0].createdAt).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })
              : '-'}
          </p>
          <p className="text-sm text-gray-500">Last Prediction</p>
        </div>
      </div>

      {/* Chart */}
      {chartData.length > 0 && (
        <div className="bg-white rounded-xl shadow p-6 mb-8">
          <h2 className="text-lg font-bold text-gray-700 mb-4">📊 Your Crop Recommendations</h2>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={chartData}>
              <XAxis dataKey="crop" tick={{ fontSize: 12 }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
              <Tooltip />
              <Bar dataKey="count" fill="#16a34a" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* History table */}
      <div className="bg-white rounded-xl shadow overflow-hidden">
        <div className="p-4 border-b">
          <h2 className="text-lg font-bold text-gray-700 flex items-center gap-2">
            <History className="w-5 h-5" />
            {t('dashboard.history')}
          </h2>
        </div>

        {loading ? (
          <div className="p-8 text-center text-gray-400">Loading...</div>
        ) : history.length === 0 ? (
          <div className="p-8 text-center">
            <p className="text-gray-400 mb-4">{t('dashboard.no_history')}</p>
            <Link to="/predict"
              className="bg-krishi-600 text-white px-6 py-2 rounded-xl hover:bg-krishi-700 transition">
              Get First Recommendation
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50">
                <tr>
                  <th className="text-left px-4 py-3 text-sm font-semibold text-gray-600">{t('dashboard.date')}</th>
                  <th className="text-left px-4 py-3 text-sm font-semibold text-gray-600">{t('dashboard.district')}</th>
                  <th className="text-left px-4 py-3 text-sm font-semibold text-gray-600">{t('dashboard.top_crop')}</th>
                  <th className="text-left px-4 py-3 text-sm font-semibold text-gray-600">{t('dashboard.confidence')}</th>
                  <th className="text-left px-4 py-3 text-sm font-semibold text-gray-600">N/P/K</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {history.map((p) => (
                  <tr key={p.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3 text-sm text-gray-600">
                      {new Date(p.createdAt).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}
                    </td>
                    <td className="px-4 py-3 text-sm">{p.district}</td>
                    <td className="px-4 py-3">
                      <span className="font-semibold text-krishi-700">{p.topCrop}</span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <div className="w-20 bg-gray-200 rounded-full h-1.5">
                          <div className="h-1.5 rounded-full bg-krishi-500" style={{ width: `${p.topConfidence}%` }} />
                        </div>
                        <span className="text-xs text-gray-600">{p.topConfidence?.toFixed(1)}%</span>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-xs text-gray-500">
                      {p.nitrogen}/{p.phosphorus}/{p.potassium}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
