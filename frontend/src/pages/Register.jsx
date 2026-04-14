import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useAuth } from '../context/AuthContext'
import { Loader, Sprout } from 'lucide-react'

const DISTRICTS = [
  "Ahmednagar","Akola","Amravati","Aurangabad","Beed","Bhandara","Buldhana",
  "Chandrapur","Dhule","Gadchiroli","Gondia","Hingoli","Jalgaon","Jalna",
  "Kolhapur","Latur","Mumbai","Nagpur","Nanded","Nandurbar","Nashik",
  "Osmanabad","Palghar","Parbhani","Pune","Raigad","Ratnagiri","Sangli",
  "Satara","Sindhudurg","Solapur","Thane","Wardha","Washim","Yavatmal"
]

// ── Defined OUTSIDE component so React doesn't remount on every render ──
const Field = ({ name, label, type = 'text', required = false, value, onChange }) => (
  <div>
    <label className="block text-sm font-medium text-gray-700 mb-1">{label}</label>
    <input type={type} value={value} onChange={onChange}
      required={required}
      className="w-full border rounded-lg px-3 py-2 focus:ring-2 focus:ring-krishi-500 focus:outline-none text-sm" />
  </div>
)

export default function Register() {
  const { t } = useTranslation()
  const { register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({
    name: '', email: '', password: '', phone: '', district: '', preferredLanguage: 'en'
  })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleChange = (e) => {
    setForm(p => ({ ...p, [e.target.name]: e.target.value }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      await register(form)
      navigate('/dashboard')
    } catch (err) {
      setError(err.response?.data?.message || 'Registration failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-krishi-50 flex items-center justify-center px-4 py-8">
      <div className="bg-white rounded-2xl shadow-xl p-8 w-full max-w-md">
        <div className="text-center mb-6">
          <Sprout className="w-12 h-12 text-krishi-600 mx-auto mb-2" />
          <h1 className="text-2xl font-bold text-gray-800">{t('auth.register_title')}</h1>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <Field name="name" label={t('auth.name')} required value={form.name} onChange={handleChange} />
          <Field name="email" label={t('auth.email')} type="email" required value={form.email} onChange={handleChange} />
          <Field name="password" label={t('auth.password')} type="password" required value={form.password} onChange={handleChange} />
          <Field name="phone" label={t('auth.phone')} value={form.phone} onChange={handleChange} />

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">{t('auth.district')}</label>
            <select value={form.district} onChange={e => setForm(p => ({ ...p, district: e.target.value }))}
              className="w-full border rounded-lg px-3 py-2 focus:ring-2 focus:ring-krishi-500 focus:outline-none text-sm">
              <option value="">Select District</option>
              {DISTRICTS.map(d => <option key={d} value={d}>{d}</option>)}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">{t('auth.language')}</label>
            <select value={form.preferredLanguage} onChange={e => setForm(p => ({ ...p, preferredLanguage: e.target.value }))}
              className="w-full border rounded-lg px-3 py-2 focus:ring-2 focus:ring-krishi-500 focus:outline-none text-sm">
              <option value="en">English</option>
              <option value="hi">हिंदी</option>
              <option value="mr">मराठी</option>
            </select>
          </div>

          {error && <p className="text-red-600 text-sm bg-red-50 p-2 rounded">{error}</p>}

          <button type="submit" disabled={loading}
            className="w-full bg-krishi-600 text-white font-bold py-3 rounded-xl hover:bg-krishi-700 disabled:opacity-50 transition flex items-center justify-center gap-2">
            {loading ? <Loader className="w-4 h-4 animate-spin" /> : null}
            {t('auth.register_btn')}
          </button>
        </form>

        <p className="text-center text-sm text-gray-500 mt-4">
          {t('auth.have_account')}{' '}
          <Link to="/login" className="text-krishi-600 font-semibold hover:underline">{t('nav.login')}</Link>
        </p>
      </div>
    </div>
  )
}
