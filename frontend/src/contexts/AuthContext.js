import React, { createContext, useContext, useState, useEffect } from 'react';
import axios from 'axios';

const AuthContext = createContext();

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [hasCompletedAssessment, setHasCompletedAssessment] = useState(
    localStorage.getItem('hasCompletedAssessment') === 'true'
  );

  // Configure axios defaults
  useEffect(() => {
    if (token) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
    } else {
      delete axios.defaults.headers.common['Authorization'];
    }
  }, [token]);

  // Check for existing session on mount
  useEffect(() => {
    const checkAuth = async () => {
      const storedToken = localStorage.getItem('token');
      const storedUser = localStorage.getItem('user');
      
      if (storedToken && storedUser) {
        try {
          setToken(storedToken);
          setUser(JSON.parse(storedUser));
        } catch (error) {
          console.error('Error parsing stored user data:', error);
          localStorage.removeItem('token');
          localStorage.removeItem('user');
        }
      }
      setLoading(false);
    };

    checkAuth();
  }, []);

  const login = async (patientId) => {
    try {
      const response = await axios.post('/api/login', {
        patient_id: patientId
      });

      const { access_token, user_id, patient_id } = response.data;
      
      const userData = {
        id: user_id,
        patient_id: patient_id
      };

      setToken(access_token);
      setUser(userData);
      
      localStorage.setItem('token', access_token);
      localStorage.setItem('user', JSON.stringify(userData));
      
      return { success: true };
    } catch (error) {
      console.error('Login error:', error);
      return { 
        success: false, 
        error: error.response?.data?.error?.message || error.response?.data?.detail || 'Login failed' 
      };
    }
  };

  const logout = () => {
    setUser(null);
    setToken(null);
    setHasCompletedAssessment(false);
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    localStorage.removeItem('hasCompletedAssessment');
    delete axios.defaults.headers.common['Authorization'];
  };

  const markAssessmentCompleted = () => {
    setHasCompletedAssessment(true);
    localStorage.setItem('hasCompletedAssessment', 'true');
  };

  const value = {
    user,
    token,
    login,
    logout,
    loading,
    hasCompletedAssessment,
    markAssessmentCompleted
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}