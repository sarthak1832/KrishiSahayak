/**
 * VoiceInput Component
 * ====================
 * Uses browser's Web Speech API for voice-to-text.
 * Works in Chrome, Edge, Safari (not Firefox).
 *
 * When user clicks mic button:
 * 1. Browser asks for microphone permission
 * 2. Speech recognition starts
 * 3. Recognized text is passed to parent component
 */

import { useState, useEffect, useRef, useCallback } from 'react'
import { Mic, MicOff, Loader } from 'lucide-react'
import { useTranslation } from 'react-i18next'

export default function VoiceInput({ onTranscript, language = 'en' }) {
  const { t } = useTranslation()
  const [isListening, setIsListening] = useState(false)
  const [isSupported, setIsSupported] = useState(false)
  const recognitionRef = useRef(null)
  const onTranscriptRef = useRef(onTranscript)

  // Keep ref in sync so the recognition callback always uses the latest handler
  useEffect(() => {
    onTranscriptRef.current = onTranscript
  }, [onTranscript])

  // Language codes for SpeechRecognition API
  const langCodes = { en: 'en-IN', hi: 'hi-IN', mr: 'mr-IN' }

  useEffect(() => {
    // Check if browser supports speech recognition
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
    if (SpeechRecognition) {
      setIsSupported(true)

      const recognition = new SpeechRecognition()
      recognition.continuous = false
      recognition.interimResults = false
      recognition.lang = langCodes[language] || 'en-IN'

      recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript
        onTranscriptRef.current(transcript)
        setIsListening(false)
      }

      recognition.onerror = () => setIsListening(false)
      recognition.onend = () => setIsListening(false)

      recognitionRef.current = recognition
    }

    return () => recognitionRef.current?.stop()
  }, [language])

  const toggleVoice = () => {
    if (!isSupported) {
      alert('Voice input not supported in this browser. Please use Chrome.')
      return
    }

    if (isListening) {
      recognitionRef.current?.stop()
      setIsListening(false)
    } else {
      recognitionRef.current.lang = langCodes[language] || 'en-IN'
      recognitionRef.current.start()
      setIsListening(true)
    }
  }

  if (!isSupported) {
    return null  // Don't show button if not supported
  }

  return (
    <button
      type="button"
      onClick={toggleVoice}
      className={`flex items-center gap-2 px-3 py-2 rounded-lg transition-all ${
        isListening
          ? 'bg-red-500 text-white animate-pulse'
          : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
      }`}
      title={isListening ? t('chatbot.voice_stop') : t('chatbot.voice_start')}
    >
      {isListening ? (
        <>
          <MicOff className="w-4 h-4" />
          <span className="text-sm">{t('chatbot.voice_stop')}</span>
        </>
      ) : (
        <>
          <Mic className="w-4 h-4" />
          <span className="text-sm">{t('chatbot.voice_start')}</span>
        </>
      )}
    </button>
  )
}
