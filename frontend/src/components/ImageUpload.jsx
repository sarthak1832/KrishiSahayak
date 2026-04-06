/**
 * ImageUpload Component
 * Handles soil report image upload and OCR extraction.
 */

import { useState, useRef } from 'react'
import { Upload, Loader, CheckCircle, AlertCircle } from 'lucide-react'
import { predictionApi } from '../utils/api'
import { useTranslation } from 'react-i18next'

export default function ImageUpload({ onExtracted }) {
  const { t } = useTranslation()
  const [loading, setLoading] = useState(false)
  const [status, setStatus] = useState(null) // 'success' | 'error' | null
  const [preview, setPreview] = useState(null)
  const fileRef = useRef(null)

  const handleFile = async (file) => {
    if (!file) return

    // Show preview
    const reader = new FileReader()
    reader.onload = (e) => setPreview(e.target.result)
    reader.readAsDataURL(file)

    // Call OCR API
    setLoading(true)
    setStatus(null)

    try {
      const response = await predictionApi.extractSoilData(file)
      const data = response.data

      if (data.confidence > 0.3) {
        onExtracted(data) // Pass extracted values to parent form
        setStatus('success')
      } else {
        setStatus('error')
      }
    } catch (error) {
      setStatus('error')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="border-2 border-dashed border-krishi-300 rounded-xl p-4 bg-krishi-50 text-center">
      <input
        ref={fileRef}
        type="file"
        accept="image/*"
        className="hidden"
        onChange={(e) => handleFile(e.target.files[0])}
      />

      {preview ? (
        <div className="space-y-2">
          <img src={preview} alt="Soil report" className="max-h-32 mx-auto rounded" />
          {loading && (
            <div className="flex items-center justify-center gap-2 text-krishi-700">
              <Loader className="w-4 h-4 animate-spin" />
              <span className="text-sm">Extracting soil data...</span>
            </div>
          )}
          {status === 'success' && (
            <div className="flex items-center justify-center gap-2 text-green-700">
              <CheckCircle className="w-4 h-4" />
              <span className="text-sm">Values extracted successfully!</span>
            </div>
          )}
          {status === 'error' && (
            <div className="flex items-center justify-center gap-2 text-red-600">
              <AlertCircle className="w-4 h-4" />
              <span className="text-sm">Could not extract. Please enter values manually.</span>
            </div>
          )}
        </div>
      ) : (
        <button
          type="button"
          onClick={() => fileRef.current?.click()}
          className="flex flex-col items-center gap-2 w-full hover:text-krishi-700"
        >
          <Upload className="w-8 h-8 text-krishi-400" />
          <span className="text-sm font-medium text-krishi-700">{t('predict.upload_soil')}</span>
          <span className="text-xs text-gray-500">{t('predict.upload_hint')}</span>
        </button>
      )}
    </div>
  )
}
