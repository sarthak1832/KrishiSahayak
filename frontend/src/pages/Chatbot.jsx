/**
 * Chatbot Page
 * ============
 * Full-featured AI chatbot powered by Gemini 2.5 Flash.
 *
 * Features:
 * - Real-time streaming responses (text appears as it's generated)
 * - Voice input (speech-to-text)
 * - Multilingual (En/Hi/Mr)
 * - Conversation history for context
 * - Quick suggestion buttons
 */

import { useState, useRef, useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { Send, Bot, User, Sprout, ImagePlus, X, Loader } from 'lucide-react'
import VoiceInput from '../components/VoiceInput'
import { chatApi } from '../utils/api'
import { useAuth } from '../context/AuthContext'

export default function Chatbot() {
  const { t, i18n } = useTranslation()
  const { user } = useAuth()
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [suggestions, setSuggestions] = useState([])
  const [imageFile, setImageFile] = useState(null)
  const [imagePreview, setImagePreview] = useState(null)
  const messagesEndRef = useRef(null)
  const imageInputRef = useRef(null)

  // Scroll to bottom on new message
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }
  useEffect(scrollToBottom, [messages])

  // Load suggestions when component mounts or language changes
  useEffect(() => {
    chatApi.getSuggestions(i18n.language, user?.district)
      .then(res => setSuggestions(res.data.suggestions))
      .catch(() => {})
  }, [i18n.language, user?.district])

  const handleImageSelect = (e) => {
    const file = e.target.files[0]
    if (!file) return
    setImageFile(file)
    const reader = new FileReader()
    reader.onload = (ev) => setImagePreview(ev.target.result)
    reader.readAsDataURL(file)
  }

  const clearImage = () => {
    setImageFile(null)
    setImagePreview(null)
    if (imageInputRef.current) imageInputRef.current.value = ''
  }

  const sendMessage = async (text) => {
    if ((!text.trim() && !imageFile) || isLoading) return

    const userMessage = { role: 'user', content: text, image: imagePreview }
    setMessages(prev => [...prev, userMessage])
    setInput('')
    setIsLoading(true)

    const assistantMessageId = Date.now()
    setMessages(prev => [...prev, { role: 'assistant', content: '', id: assistantMessageId, streaming: true }])

    // If image is attached, use image endpoint (non-streaming)
    if (imageFile) {
      const currentImage = imageFile
      clearImage()
      try {
        const res = await chatApi.sendImage(currentImage, text, i18n.language, user?.district)
        setMessages(prev => prev.map(m =>
          m.id === assistantMessageId
            ? { ...m, content: res.data.response, streaming: false }
            : m
        ))
      } catch (err) {
        const detail = err.response?.data?.detail || err.message
        const isRateLimit = err.response?.status === 429 || /rate.limit|quota|429/i.test(detail)
        const errorMsg = isRateLimit
          ? '⏳ API rate limit reached. Please wait 1-2 minutes and try again.'
          : `❌ ${detail}`
        setMessages(prev => prev.map(m =>
          m.id === assistantMessageId
            ? { ...m, content: errorMsg, streaming: false }
            : m
        ))
      }
      setIsLoading(false)
      return
    }

    // Stream text response
    await chatApi.streamMessage(
      {
        message: text,
        history: messages.filter(m => !m.image).map(m => ({ role: m.role, content: m.content })),
        language: i18n.language,
        district: user?.district,
      },
      (chunk) => {
        setMessages(prev => prev.map(m =>
          m.id === assistantMessageId
            ? { ...m, content: m.content + chunk }
            : m
        ))
      },
      () => {
        setMessages(prev => prev.map(m =>
          m.id === assistantMessageId ? { ...m, streaming: false } : m
        ))
        setIsLoading(false)
      },
      (error) => {
        const isRateLimit = /rate.limit|quota|429|wait.*minute/i.test(error)
        const errorMsg = isRateLimit
          ? '⏳ API rate limit reached. Please wait 1-2 minutes and try again.'
          : `❌ ${error}`
        setMessages(prev => prev.map(m =>
          m.id === assistantMessageId
            ? { ...m, content: errorMsg, streaming: false }
            : m
        ))
        setIsLoading(false)
      }
    )
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    sendMessage(input)
  }

  return (
    <div className="max-w-4xl mx-auto px-4 py-6">
      {/* Header */}
      <div className="text-center mb-6">
        <h1 className="text-3xl font-bold text-krishi-800 flex items-center justify-center gap-2">
          <Bot className="w-8 h-8" />
          {t('chatbot.title')}
        </h1>
        <p className="text-gray-600 mt-1">{t('chatbot.subtitle')}</p>
        <p className="text-xs text-krishi-600 mt-1">Powered by Gemini 2.5 Flash AI</p>
      </div>

      {/* Chat Window */}
      <div className="bg-white rounded-2xl shadow-lg flex flex-col h-[60vh]">
        {/* Messages area */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {/* Welcome message */}
          {messages.length === 0 && (
            <div className="text-center py-8">
              <span className="text-5xl">🌾</span>
              <p className="text-gray-500 mt-3 text-lg">
                नमस्कार! I'm KrishiSahayak AI.
              </p>
              <p className="text-gray-400 text-sm mt-1">
                Ask me about crops, soil, fertilizers, or farming schemes!
              </p>

              {/* Suggestion chips */}
              {suggestions.length > 0 && (
                <div className="flex flex-wrap justify-center gap-2 mt-4">
                  {suggestions.slice(0, 4).map((s, i) => (
                    <button
                      key={i}
                      onClick={() => sendMessage(s)}
                      className="text-xs bg-krishi-50 border border-krishi-200 text-krishi-700 px-3 py-1.5 rounded-full hover:bg-krishi-100 transition"
                    >
                      {s}
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Chat messages */}
          {messages.map((msg, i) => (
            <div
              key={msg.id || i}
              className={`flex gap-3 chat-bubble ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}
            >
              {/* Avatar */}
              <div className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center ${
                msg.role === 'user' ? 'bg-krishi-600' : 'bg-krishi-100'
              }`}>
                {msg.role === 'user'
                  ? <User className="w-4 h-4 text-white" />
                  : <Sprout className="w-4 h-4 text-krishi-700" />
                }
              </div>

              {/* Bubble */}
              <div className={`max-w-[75%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                msg.role === 'user'
                  ? 'bg-krishi-600 text-white rounded-tr-none'
                  : 'bg-gray-100 text-gray-800 rounded-tl-none'
              }`}>
                {msg.image && (
                  <img src={msg.image} alt="Uploaded" className="max-h-40 rounded-lg mb-2" />
                )}
                <span className={msg.streaming ? 'typing-cursor' : ''}>
                  {msg.content || (msg.streaming ? '' : '...')}
                </span>
              </div>
            </div>
          ))}

          <div ref={messagesEndRef} />
        </div>

        {/* Input area */}
        <div className="border-t p-4">
          {/* Image preview */}
          {imagePreview && (
            <div className="flex items-center gap-2 mb-2 bg-gray-50 rounded-lg p-2">
              <img src={imagePreview} alt="Upload preview" className="h-16 rounded" />
              <span className="text-xs text-gray-500 flex-1">{t('predict.image_upload_hint')}</span>
              <button type="button" onClick={clearImage} className="text-gray-400 hover:text-red-500">
                <X className="w-4 h-4" />
              </button>
            </div>
          )}

          <form onSubmit={handleSubmit} className="flex gap-2">
            <VoiceInput
              onTranscript={(text) => setInput(text)}
              language={i18n.language}
            />
            {/* Image upload button */}
            <input
              ref={imageInputRef}
              type="file"
              accept="image/*"
              className="hidden"
              onChange={handleImageSelect}
            />
            <button
              type="button"
              onClick={() => imageInputRef.current?.click()}
              disabled={isLoading}
              className="text-gray-500 hover:text-krishi-600 px-2 py-2 rounded-xl border border-gray-300 hover:border-krishi-400 transition disabled:opacity-50"
              title={t('predict.image_upload')}
            >
              <ImagePlus className="w-4 h-4" />
            </button>
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={imageFile ? t('chatbot.image_prompt') : t('chatbot.placeholder')}
              disabled={isLoading}
              className="flex-1 border border-gray-300 rounded-xl px-4 py-2 focus:outline-none focus:ring-2 focus:ring-krishi-500 text-sm"
            />
            <button
              type="submit"
              disabled={isLoading || (!input.trim() && !imageFile)}
              className="bg-krishi-600 text-white px-4 py-2 rounded-xl hover:bg-krishi-700 disabled:opacity-50 transition"
            >
              {isLoading ? <Loader className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
            </button>
          </form>

          <p className="text-xs text-gray-400 text-center mt-2">
            💬 Type in English, हिंदी, or मराठी — AI responds in your language
          </p>
        </div>
      </div>
    </div>
  )
}
