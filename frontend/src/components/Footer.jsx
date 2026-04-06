import { Sprout } from 'lucide-react'

export default function Footer() {
  return (
    <footer className="bg-krishi-900 text-krishi-200 py-8 mt-auto">
      <div className="max-w-7xl mx-auto px-4 text-center">
        <div className="flex items-center justify-center gap-2 mb-2">
          <Sprout className="w-5 h-5" />
          <span className="font-bold">KrishiSahayak</span>
        </div>
        <p className="text-sm text-krishi-400">
          AI Agricultural Advisory System for Maharashtra Farmers
        </p>
        <p className="text-xs text-krishi-600 mt-2">
          🌾 शेतकरी समृद्ध तर महाराष्ट्र समृद्ध | Powered by AI + Gemini 1.5 Flash
        </p>
      </div>
    </footer>
  )
}
