/**
 * Chatbot Page
 * ============
 * Full-featured AI chatbot powered by Gemini 1.5 Flash.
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
import { Send, Bot, User, Sprout } from 'lucide-react'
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
  const messagesEndRef = useRef(null)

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
  }, [i18n.language])

  const sendMessage = async (text) => {
    if (!text.trim() || isLoading) return

    const userMessage = { role: 'user', content: text }
    const updatedHistory = [...messages, userMessage]

    // Add user message to chat
    setMessages(updatedHistory)
    setInput('')
    setIsLoading(true)

    // Add empty assistant message that we'll fill via streaming
    const assistantMessageId = Date.now()
    setMessages(prev => [...prev, { role: 'assistant', content: '', id: assistantMessageId, streaming: true }])

    // Stream response from Gemini API
    await chatApi.streamMessage(
      {
        message: text,
        history: messages.map(m => ({ role: m.role, content: m.content })),
        language: i18n.language,
        district: user?.district,
      },
      // onChunk: append each text piece
      (chunk) => {
        setMessages(prev => prev.map(m =>
          m.id === assistantMessageId
            ? { ...m, content: m.content + chunk }
            : m
        ))
      },
      // onDone: mark streaming complete
      () => {
        setMessages(prev => prev.map(m =>
          m.id === assistantMessageId ? { ...m, streaming: false } : m
        ))
        setIsLoading(false)
      },
      // onError
      (error) => {
        setMessages(prev => prev.map(m =>
          m.id === assistantMessageId
            ? { ...m, content: `❌ ${error}`, streaming: false }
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
        <p className="text-xs text-krishi-600 mt-1">Powered by Gemini 1.5 Flash AI</p>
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
                {/* Render message with line breaks */}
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
          <form onSubmit={handleSubmit} className="flex gap-2">
            <VoiceInput
              onTranscript={(text) => setInput(text)}
              language={i18n.language}
            />
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={t('chatbot.placeholder')}
              disabled={isLoading}
              className="flex-1 border border-gray-300 rounded-xl px-4 py-2 focus:outline-none focus:ring-2 focus:ring-krishi-500 text-sm"
            />
            <button
              type="submit"
              disabled={isLoading || !input.trim()}
              className="bg-krishi-600 text-white px-4 py-2 rounded-xl hover:bg-krishi-700 disabled:opacity-50 transition"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>

          {/* Language hint */}
          <p className="text-xs text-gray-400 text-center mt-2">
            💬 Type in English, हिंदी, or मराठी — AI responds in your language
          </p>
        </div>
      </div>
    </div>
  )
}
