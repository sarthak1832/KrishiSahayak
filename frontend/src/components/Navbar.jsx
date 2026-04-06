import { Link, useLocation } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useAuth } from '../context/AuthContext'
import { Sprout, Menu, X, Globe } from 'lucide-react'
import { useState } from 'react'

const LANGUAGES = [
  { code: 'en', label: 'English' },
  { code: 'hi', label: 'हिंदी' },
  { code: 'mr', label: 'मराठी' },
]

export default function Navbar() {
  const { t, i18n } = useTranslation()
  const { user, logout } = useAuth()
  const location = useLocation()
  const [menuOpen, setMenuOpen] = useState(false)

  const isActive = (path) => location.pathname === path

  const changeLanguage = (code) => {
    i18n.changeLanguage(code)
    localStorage.setItem('krishi_lang', code)
  }

  return (
    <nav className="bg-krishi-700 text-white shadow-lg sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4">
        <div className="flex items-center justify-between h-16">
          {/* Logo */}
          <Link to="/" className="flex items-center gap-2 font-bold text-xl">
            <Sprout className="w-7 h-7 text-krishi-200" />
            <span>KrishiSahayak</span>
          </Link>

          {/* Desktop Navigation */}
          <div className="hidden md:flex items-center gap-6">
            <Link to="/" className={`hover:text-krishi-200 transition ${isActive('/') ? 'text-krishi-200 font-semibold' : ''}`}>
              {t('nav.home')}
            </Link>
            <Link to="/predict" className={`hover:text-krishi-200 transition ${isActive('/predict') ? 'text-krishi-200 font-semibold' : ''}`}>
              {t('nav.predict')}
            </Link>
            <Link to="/chatbot" className={`hover:text-krishi-200 transition ${isActive('/chatbot') ? 'text-krishi-200 font-semibold' : ''}`}>
              {t('nav.chatbot')}
            </Link>
            {user && (
              <Link to="/dashboard" className={`hover:text-krishi-200 transition ${isActive('/dashboard') ? 'text-krishi-200 font-semibold' : ''}`}>
                {t('nav.dashboard')}
              </Link>
            )}

            {/* Language Switcher */}
            <div className="relative group">
              <button className="flex items-center gap-1 hover:text-krishi-200">
                <Globe className="w-4 h-4" />
                <span className="text-sm">{i18n.language.toUpperCase()}</span>
              </button>
              <div className="absolute right-0 top-8 bg-white text-gray-800 rounded-lg shadow-lg py-1 hidden group-hover:block min-w-28">
                {LANGUAGES.map(lang => (
                  <button
                    key={lang.code}
                    onClick={() => changeLanguage(lang.code)}
                    className={`block w-full text-left px-4 py-2 hover:bg-krishi-50 text-sm ${i18n.language === lang.code ? 'text-krishi-700 font-semibold' : ''}`}
                  >
                    {lang.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Auth Buttons */}
            {user ? (
              <div className="flex items-center gap-3">
                <span className="text-krishi-200 text-sm">👋 {user.name}</span>
                <button
                  onClick={logout}
                  className="bg-red-500 hover:bg-red-600 px-3 py-1.5 rounded-lg text-sm transition"
                >
                  {t('nav.logout')}
                </button>
              </div>
            ) : (
              <div className="flex gap-2">
                <Link to="/login" className="hover:text-krishi-200 text-sm">{t('nav.login')}</Link>
                <Link to="/register" className="bg-krishi-500 hover:bg-krishi-400 px-3 py-1.5 rounded-lg text-sm transition">
                  {t('nav.register')}
                </Link>
              </div>
            )}
          </div>

          {/* Mobile menu toggle */}
          <button className="md:hidden" onClick={() => setMenuOpen(!menuOpen)}>
            {menuOpen ? <X /> : <Menu />}
          </button>
        </div>

        {/* Mobile Menu */}
        {menuOpen && (
          <div className="md:hidden pb-4 space-y-2">
            <Link to="/" onClick={() => setMenuOpen(false)} className="block py-2">{t('nav.home')}</Link>
            <Link to="/predict" onClick={() => setMenuOpen(false)} className="block py-2">{t('nav.predict')}</Link>
            <Link to="/chatbot" onClick={() => setMenuOpen(false)} className="block py-2">{t('nav.chatbot')}</Link>
            {user && <Link to="/dashboard" onClick={() => setMenuOpen(false)} className="block py-2">{t('nav.dashboard')}</Link>}
            <div className="flex gap-2 pt-2">
              {LANGUAGES.map(lang => (
                <button key={lang.code} onClick={() => changeLanguage(lang.code)}
                  className={`px-3 py-1 rounded text-sm ${i18n.language === lang.code ? 'bg-krishi-500' : 'bg-krishi-800'}`}>
                  {lang.label}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </nav>
  )
}
