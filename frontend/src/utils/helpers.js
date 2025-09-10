// Date formatting utilities
export const formatDate = (date, options = {}) => {
  if (!date) return 'N/A';
  
  const defaultOptions = {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    ...options
  };
  
  return new Date(date).toLocaleDateString('en-US', defaultOptions);
};

export const formatDateTime = (date) => {
  if (!date) return 'N/A';
  
  return new Date(date).toLocaleString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  });
};

export const getRelativeTime = (date) => {
  if (!date) return 'N/A';
  
  const now = new Date();
  const targetDate = new Date(date);
  const diffInMs = now - targetDate;
  const diffInDays = Math.floor(diffInMs / (1000 * 60 * 60 * 24));
  
  if (diffInDays === 0) return 'Today';
  if (diffInDays === 1) return 'Yesterday';
  if (diffInDays < 7) return `${diffInDays} days ago`;
  if (diffInDays < 30) return `${Math.floor(diffInDays / 7)} weeks ago`;
  if (diffInDays < 365) return `${Math.floor(diffInDays / 30)} months ago`;
  return `${Math.floor(diffInDays / 365)} years ago`;
};

// Risk level utilities
export const getRiskLevel = (score) => {
  if (typeof score !== 'number' || isNaN(score)) {
    return {
      level: 'Unknown',
      color: 'text-gray-500',
      bg: 'bg-gray-100 dark:bg-gray-800',
      percentage: 'N/A'
    };
  }
  
  const percentage = `${(score * 100).toFixed(4)}%`;
  
  if (score > 0.7) {
    return {
      level: 'High',
      color: 'text-danger-700 dark:text-danger-300',
      bg: 'bg-danger-100 dark:bg-danger-900/30',
      percentage
    };
  }
  
  if (score > 0.4) {
    return {
      level: 'Medium',
      color: 'text-warning-700 dark:text-warning-300',
      bg: 'bg-warning-100 dark:bg-warning-900/30',
      percentage
    };
  }
  
  return {
    level: 'Low',
    color: 'text-success-700 dark:text-success-300',
    bg: 'bg-success-100 dark:bg-success-900/30',
    percentage
  };
};

// Data validation utilities
export const validateEmail = (email) => {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return emailRegex.test(email);
};

export const validatePassword = (password) => {
  return password && password.length >= 6;
};

// Number formatting utilities
export const formatNumber = (num, decimals = 1) => {
  if (typeof num !== 'number' || isNaN(num)) return 'N/A';
  return num.toFixed(decimals);
};

export const formatPercentage = (num, decimals = 4) => {
  if (typeof num !== 'number' || isNaN(num)) return 'N/A';
  return `${(num * 100).toFixed(decimals)}%`;
};

// Chart data utilities
export const formatChartData = (data, dateField, valueFields) => {
  if (!Array.isArray(data) || data.length === 0) return [];
  
  return data.map(item => {
    const formatted = {
      date: formatDate(item[dateField], { month: 'short', day: 'numeric' }),
      fullDate: item[dateField]
    };
    
    valueFields.forEach(field => {
      if (field === 'blood_pressure' && item[field]) {
        formatted.systolic = item[field].systolic || 0;
        formatted.diastolic = item[field].diastolic || 0;
      } else {
        formatted[field] = item[field] || 0;
      }
    });
    
    return formatted;
  }).sort((a, b) => new Date(a.fullDate) - new Date(b.fullDate));
};

// Color utilities for charts
export const chartColors = {
  primary: '#3b82f6',
  secondary: '#8b5cf6',
  success: '#10b981',
  warning: '#f59e0b',
  danger: '#ef4444',
  info: '#06b6d4',
  purple: '#8b5cf6',
  pink: '#ec4899',
  indigo: '#6366f1',
  teal: '#14b8a6'
};

// Local storage utilities
export const storage = {
  get: (key, defaultValue = null) => {
    try {
      const item = localStorage.getItem(key);
      return item ? JSON.parse(item) : defaultValue;
    } catch (error) {
      console.error(`Error getting ${key} from localStorage:`, error);
      return defaultValue;
    }
  },
  
  set: (key, value) => {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch (error) {
      console.error(`Error setting ${key} in localStorage:`, error);
    }
  },
  
  remove: (key) => {
    try {
      localStorage.removeItem(key);
    } catch (error) {
      console.error(`Error removing ${key} from localStorage:`, error);
    }
  },
  
  clear: () => {
    try {
      localStorage.clear();
    } catch (error) {
      console.error('Error clearing localStorage:', error);
    }
  }
};

// Error handling utilities
export const getErrorMessage = (error) => {
  if (error.response?.data?.error?.message) {
    return error.response.data.error.message;
  }
  
  if (error.response?.data?.detail) {
    // Handle case where detail might be an array of validation errors
    if (Array.isArray(error.response.data.detail)) {
      return error.response.data.detail.map(err => 
        `${err.loc?.join('.')}: ${err.msg}`
      ).join('; ');
    } else if (typeof error.response.data.detail === 'string') {
      return error.response.data.detail;
    } else {
      return JSON.stringify(error.response.data.detail);
    }
  }
  
  if (error.response?.data?.message) {
    return error.response.data.message;
  }
  
  if (error.message) {
    return error.message;
  }
  
  return 'An unexpected error occurred';
};

// Debounce utility
export const debounce = (func, wait) => {
  let timeout;
  return function executedFunction(...args) {
    const later = () => {
      clearTimeout(timeout);
      func(...args);
    };
    clearTimeout(timeout);
    timeout = setTimeout(later, wait);
  };
};

// Theme utilities
export const getSystemTheme = () => {
  if (typeof window !== 'undefined' && window.matchMedia) {
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  return 'light';
};

// Export utilities
export const downloadCSV = (data, filename) => {
  const csvContent = data.map(row => row.join(',')).join('\n');
  const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
  const link = document.createElement('a');
  
  if (link.download !== undefined) {
    const url = URL.createObjectURL(blob);
    link.setAttribute('href', url);
    link.setAttribute('download', filename);
    link.style.visibility = 'hidden';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  }
};

// Age calculation utility
export const calculateAge = (birthDate) => {
  if (!birthDate) return 'N/A';
  
  const today = new Date();
  const birth = new Date(birthDate);
  let age = today.getFullYear() - birth.getFullYear();
  const monthDiff = today.getMonth() - birth.getMonth();
  
  if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < birth.getDate())) {
    age--;
  }
  
  return age;
};

// Text truncation utility
export const truncateText = (text, maxLength = 100) => {
  if (!text || text.length <= maxLength) return text;
  return text.substring(0, maxLength).trim() + '...';
};

// Patient ID formatting
export const formatPatientId = (id) => {
  if (!id) return 'N/A';
  return id.length > 8 ? `${id.slice(0, 8)}...` : id;
};