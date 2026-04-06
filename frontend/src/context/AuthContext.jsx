/**
 * AuthContext
 * ===========
 * Global authentication state using React Context API.
 *
 * React Context = A way to share data across many components
 * without passing props down through every level.
 *
 * Usage:
 *   const { user, login, logout } = useAuth();
 */

import React, { createContext, useContext, useState, useEffect } from 'react';
import { authApi } from '../utils/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  // Restore user from localStorage on page refresh
  useEffect(() => {
    const savedUser = localStorage.getItem('krishi_user');
    const savedToken = localStorage.getItem('krishi_token');
    if (savedUser && savedToken) {
      setUser(JSON.parse(savedUser));
    }
    setLoading(false);
  }, []);

  const login = async (email, password) => {
    const response = await authApi.login({ email, password });
    const data = response.data;

    // Save token and user to localStorage
    localStorage.setItem('krishi_token', data.token);
    localStorage.setItem('krishi_user', JSON.stringify({
      id: data.userId,
      name: data.name,
      email: data.email,
      district: data.district,
      preferredLanguage: data.preferredLanguage,
    }));

    setUser({
      id: data.userId,
      name: data.name,
      email: data.email,
      district: data.district,
      preferredLanguage: data.preferredLanguage,
    });

    return data;
  };

  const register = async (formData) => {
    const response = await authApi.register(formData);
    const data = response.data;

    localStorage.setItem('krishi_token', data.token);
    localStorage.setItem('krishi_user', JSON.stringify({
      id: data.userId,
      name: data.name,
      email: data.email,
      district: data.district,
      preferredLanguage: data.preferredLanguage,
    }));

    setUser({
      id: data.userId,
      name: data.name,
      email: data.email,
      district: data.district,
      preferredLanguage: data.preferredLanguage,
    });

    return data;
  };

  const logout = () => {
    localStorage.removeItem('krishi_token');
    localStorage.removeItem('krishi_user');
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, login, register, logout, loading }}>
      {children}
    </AuthContext.Provider>
  );
}

// Custom hook for easy access
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
