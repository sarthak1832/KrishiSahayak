/**
 * KrishiSahayak API Utilities
 * =============================
 * Axios configuration for calling backend and ML service APIs.
 */

import axios from 'axios';

// ── Backend API (Spring Boot :8080) ─────────────────────────────
export const backendApi = axios.create({
  baseURL: import.meta.env.VITE_BACKEND_URL || 'http://localhost:8080',
  timeout: 30000,
});

// ── ML Service API (FastAPI :8000) ──────────────────────────────
export const mlApi = axios.create({
  baseURL: import.meta.env.VITE_ML_SERVICE_URL || 'http://localhost:8000',
  timeout: 30000,
});

// ── Interceptor: Attach JWT token to every request ──────────────
backendApi.interceptors.request.use((config) => {
  const token = localStorage.getItem('krishi_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// ── Interceptor: Handle 401 (token expired) ──────────────────────
backendApi.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('krishi_token');
      localStorage.removeItem('krishi_user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// ── Auth APIs ────────────────────────────────────────────────────
export const authApi = {
  login: (data) => backendApi.post('/api/auth/login', data),
  register: (data) => backendApi.post('/api/auth/register', data),
};

// ── Prediction APIs ──────────────────────────────────────────────
export const predictionApi = {
  // Get crop recommendation (goes through backend → ML service)
  predict: (data) => backendApi.post('/api/predict', data),

  // Get user's prediction history
  getHistory: () => backendApi.get('/api/predictions/history'),

  // Get list of Maharashtra districts
  getDistricts: () => mlApi.get('/api/districts'),

  // Upload soil report image for OCR
  extractSoilData: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return mlApi.post('/api/ocr/extract-soil', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
  },
};

// ── Chat APIs ─────────────────────────────────────────────────────
export const chatApi = {
  // Non-streaming chat
  sendMessage: (data) => mlApi.post('/api/chat', data),

  // Get starter suggestions
  getSuggestions: (language, district) =>
    mlApi.get(`/api/chat/suggestions?language=${language}${district ? `&district=${district}` : ''}`),

  /**
   * Streaming chat with Gemini API.
   *
   * Returns a ReadableStream. The caller reads chunks and updates UI.
   *
   * @param {object} data - { message, history, language, district }
   * @param {function} onChunk - Called with each text chunk
   * @param {function} onDone - Called when stream ends
   */
  streamMessage: async (data, onChunk, onDone, onError) => {
    try {
      const mlUrl = import.meta.env.VITE_ML_SERVICE_URL || 'http://localhost:8000';
      const response = await fetch(`${mlUrl}/api/chat/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const parsed = JSON.parse(line.slice(6));
              if (parsed.error) {
                onError?.(parsed.error);
                return;
              }
              if (parsed.done) {
                onDone?.();
                return;
              }
              if (parsed.text) {
                onChunk(parsed.text);
              }
            } catch (e) {
              // Skip malformed chunks
            }
          }
        }
      }

      onDone?.();
    } catch (error) {
      onError?.(error.message);
    }
  }
};
