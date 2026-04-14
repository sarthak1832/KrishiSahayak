/**
 * KrishiSahayak API Utilities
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

// ── Interceptor: Attach JWT token ────────────────────────────────
backendApi.interceptors.request.use((config) => {
  const token = localStorage.getItem('krishi_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// ── Interceptor: Handle 401 ──────────────────────────────────────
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
  predict: (data) => backendApi.post('/api/predict', data),
  getHistory: () => backendApi.get('/api/predictions/history'),
  getDistricts: () => mlApi.get('/api/districts'),
  getWeather: (district) => mlApi.get(`/api/weather?district=${encodeURIComponent(district)}`),
  extractSoilData: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return mlApi.post('/api/ocr/extract-soil', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 60000,
    });
  },
};

// ── Chat APIs ─────────────────────────────────────────────────────
export const chatApi = {
  sendMessage: (data) => mlApi.post('/api/chat', data),

  getSuggestions: (language, district) =>
    mlApi.get(`/api/chat/suggestions?language=${language}${district ? `&district=${district}` : ''}`),

  sendImage: (file, message, language, district) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('message', message || 'Analyze this image and provide agricultural advice.');
    formData.append('language', language || 'en');
    if (district) formData.append('district', district);
    return mlApi.post('/api/chat/image', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 60000,
    });
  },

  streamMessage: async (data, onChunk, onDone, onError) => {
    try {
      const mlUrl = import.meta.env.VITE_ML_SERVICE_URL || 'http://localhost:8000';
      const response = await fetch(`${mlUrl}/api/chat/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      });

      if (!response.ok) throw new Error(`HTTP ${response.status}`);

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const parsed = JSON.parse(line.slice(6));
              if (parsed.error) { onError?.(parsed.error); return; }
              if (parsed.done) { onDone?.(); return; }
              if (parsed.text) onChunk(parsed.text);
            } catch { /* skip malformed */ }
          }
        }
      }
      onDone?.();
    } catch (error) {
      onError?.(error.message || 'Connection failed. Is the ML service running?');
    }
  }
};
