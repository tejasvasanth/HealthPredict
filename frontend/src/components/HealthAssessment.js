import React, { useState } from 'react';
import axios from 'axios';
import { useAuth } from '../contexts/AuthContext';
import HealthResults from './HealthResults';

const HealthAssessment = () => {
  const { user, markAssessmentCompleted } = useAuth();
  const [healthMetrics, setHealthMetrics] = useState({
    // Basic Demographics
    age: '35',
    gender: 'Male',
    height: '1.75',
    weight: '70',
    
    // Vital Signs
    systolic_bp: '120',
    diastolic_bp: '80',
    heart_rate: '72',
    
    // Laboratory Values
    glucose: '90',
    cholesterol: '180',
    creatinine: '1.0',
    hba1c: '5.5',
    
    // General Health Assessment
    general_health: 'Good',
    
    // Medical History - Cardiovascular
    had_heart_attack: false,
    had_angina: false,
    had_stroke: false,
    
    // Medical History - Chronic Conditions
    had_diabetes: 'No',
    had_asthma: false,
    had_copd: false,
    had_kidney_disease: false,
    had_arthritis: false,
    had_skin_cancer: false,
    had_depressive_disorder: false,
    
    // Functional Status
    deaf_or_hard_of_hearing: false,
    blind_or_vision_difficulty: false,
    difficulty_concentrating: false,
    difficulty_walking: false,
    difficulty_dressing_bathing: false,
    difficulty_errands: false,
    
    // Lifestyle Factors
    smoker_status: 'Never smoked',
    ecigarette_usage: 'Never used e-cigarettes in my entire life',
    alcohol_drinkers: false,
    
    // Preventive Care
    chest_scan: false,
    hiv_testing: false,
    flu_vax_last_12: false,
    pneumo_vax_ever: false,
    tetanus_last_10_tdap: 'No',
    high_risk_last_year: false,
    
    // Race/Ethnicity (optional)
    race_ethnicity_category: 'Not specified',
    
    // Medication Adherence
    medication_adherence: 0.8
  });

  const [assessment, setAssessment] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [showResults, setShowResults] = useState(false);

  const handleInputChange = (e) => {
    const { name, value, type, checked } = e.target;
    setHealthMetrics(prev => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      // Validate required fields
      const requiredFields = [
        'age', 'gender', 'height', 'weight', 'systolic_bp', 'diastolic_bp', 
        'heart_rate', 'glucose', 'cholesterol', 'creatinine', 'hba1c'
      ];
      
      const missingFields = requiredFields.filter(field => 
        !healthMetrics[field] || healthMetrics[field] === ''
      );
      
      if (missingFields.length > 0) {
        setError(`Please fill in all required fields: ${missingFields.join(', ')}`);
        setLoading(false);
        return;
      }

      // Convert string values to numbers where needed
      const processedMetrics = {
        ...healthMetrics,
        age: parseInt(healthMetrics.age),
        height: parseFloat(healthMetrics.height),
        systolic_bp: parseFloat(healthMetrics.systolic_bp),
        diastolic_bp: parseFloat(healthMetrics.diastolic_bp),
        heart_rate: parseFloat(healthMetrics.heart_rate),
        weight: parseFloat(healthMetrics.weight),
        glucose: parseFloat(healthMetrics.glucose),
        cholesterol: parseFloat(healthMetrics.cholesterol),
        creatinine: parseFloat(healthMetrics.creatinine),
        hba1c: parseFloat(healthMetrics.hba1c),
        medication_adherence: parseFloat(healthMetrics.medication_adherence)
      };
      
      // Validate numeric ranges
      if (processedMetrics.age < 1 || processedMetrics.age > 120) {
        setError('Age must be between 1 and 120 years');
        setLoading(false);
        return;
      }
      
      if (processedMetrics.height < 0.5 || processedMetrics.height > 3.0) {
        setError('Height must be between 0.5 and 3.0 meters');
        setLoading(false);
        return;
      }
      
      if (processedMetrics.weight < 20 || processedMetrics.weight > 300) {
        setError('Weight must be between 20 and 300 kg');
        setLoading(false);
        return;
      }

      const response = await axios.post('http://localhost:8000/api/health/assess', processedMetrics, {
        timeout: 120000 // 2 minutes timeout to handle model training
      });
      setAssessment(response.data);
      setShowResults(true);
      markAssessmentCompleted(); // Mark assessment as completed for Analysis tab access
    } catch (err) {
      console.error('Health assessment error:', err);
      console.error('Error response data:', err.response?.data);
      
      let errorMessage = 'Failed to assess health metrics';
      
      if (err.response?.data?.error?.message) {
        errorMessage = err.response.data.error.message;
      } else if (err.response?.data?.detail) {
        // Handle case where detail might be an array of validation errors
        if (Array.isArray(err.response.data.detail)) {
          errorMessage = err.response.data.detail.map(error => 
            `${error.loc?.join('.')}: ${error.msg}`
          ).join('; ');
        } else if (typeof err.response.data.detail === 'string') {
          errorMessage = err.response.data.detail;
        } else {
          errorMessage = JSON.stringify(err.response.data.detail);
        }
      } else if (err.response?.data?.message) {
        errorMessage = err.response.data.message;
      } else if (err.message) {
        errorMessage = err.message;
      }
      
      // Ensure errorMessage is always a string
      setError(String(errorMessage));
    } finally {
      setLoading(false);
    }
  };

  const getRiskColor = (riskLevel) => {
    switch (riskLevel?.toLowerCase()) {
      case 'low': return 'text-green-600 bg-green-100';
      case 'moderate': return 'text-yellow-600 bg-yellow-100';
      case 'high': return 'text-red-600 bg-red-100';
      default: return 'text-gray-600 bg-gray-100';
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'normal': case 'optimal': return 'text-green-600';
      case 'elevated': return 'text-yellow-600';
      case 'high': case 'very_high': return 'text-red-600';
      case 'low': return 'text-blue-600';
      default: return 'text-gray-600';
    }
  };

  const handleBackToAssessment = () => {
    setShowResults(false);
  };

  // Show results page if assessment is complete and showResults is true
  if (showResults && assessment) {
    return (
      <HealthResults 
        assessment={assessment} 
        onBack={handleBackToAssessment}
      />
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-purple-50">
      <div className="max-w-6xl mx-auto p-6">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 bg-gradient-to-r from-blue-600 to-purple-600 rounded-full mb-4">
            <svg className="w-8 h-8 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <h1 className="text-4xl font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent mb-2">
            Health Assessment
          </h1>
          <p className="text-gray-600 text-lg">Comprehensive analysis of your health metrics</p>
        </div>
        
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Input Form */}
          <div className="bg-white rounded-2xl shadow-xl p-8 border border-gray-100">
            <h2 className="text-2xl font-bold text-gray-800 mb-6">Enter Your Health Metrics</h2>
          
          <form onSubmit={handleSubmit} className="space-y-8">
            {/* Basic Demographics */}
            <div className="bg-gray-50 p-4 rounded-lg">
              <h3 className="text-lg font-semibold text-gray-800 mb-4">Basic Demographics</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Age</label>
                  <input
                    type="number"
                    name="age"
                    value={healthMetrics.age}
                    onChange={handleInputChange}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Gender</label>
                  <select
                    name="gender"
                    value={healthMetrics.gender}
                    onChange={handleInputChange}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    required
                  >
                    <option value="">Select Gender</option>
                    <option value="Male">Male</option>
                    <option value="Female">Female</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Height (meters)</label>
                  <input
                    type="number"
                    step="0.01"
                    name="height"
                    value={healthMetrics.height}
                    onChange={handleInputChange}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Weight (kg)</label>
                  <input
                    type="number"
                    step="0.1"
                    name="weight"
                    value={healthMetrics.weight}
                    onChange={handleInputChange}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    required
                  />
                </div>
              </div>
            </div>

            {/* Vital Signs */}
            <div className="bg-gray-50 p-4 rounded-lg">
              <h3 className="text-lg font-semibold text-gray-800 mb-4">Vital Signs</h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Systolic BP</label>
                  <input
                    type="number"
                    name="systolic_bp"
                    value={healthMetrics.systolic_bp}
                    onChange={handleInputChange}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Diastolic BP</label>
                  <input
                    type="number"
                    name="diastolic_bp"
                    value={healthMetrics.diastolic_bp}
                    onChange={handleInputChange}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Heart Rate (bpm)</label>
                  <input
                    type="number"
                    name="heart_rate"
                    value={healthMetrics.heart_rate}
                    onChange={handleInputChange}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    required
                  />
                </div>
              </div>
            </div>

            {/* Laboratory Values */}
            <div className="bg-gray-50 p-4 rounded-lg">
              <h3 className="text-lg font-semibold text-gray-800 mb-4">Laboratory Values</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Glucose (mg/dL)</label>
                  <input
                    type="number"
                    name="glucose"
                    value={healthMetrics.glucose}
                    onChange={handleInputChange}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Cholesterol (mg/dL)</label>
                  <input
                    type="number"
                    name="cholesterol"
                    value={healthMetrics.cholesterol}
                    onChange={handleInputChange}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Creatinine (mg/dL)</label>
                  <input
                    type="number"
                    step="0.01"
                    name="creatinine"
                    value={healthMetrics.creatinine}
                    onChange={handleInputChange}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">HbA1c (%)</label>
                  <input
                    type="number"
                    step="0.1"
                    name="hba1c"
                    value={healthMetrics.hba1c}
                    onChange={handleInputChange}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    required
                  />
                </div>
              </div>
            </div>

            {/* General Health */}
             <div className="bg-gray-50 p-4 rounded-lg">
               <h3 className="text-lg font-semibold text-gray-800 mb-4">General Health Assessment</h3>
               <div>
                 <label className="block text-sm font-medium text-gray-700 mb-2">General Health</label>
                 <select
                   name="general_health"
                   value={healthMetrics.general_health}
                   onChange={handleInputChange}
                   className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                 >
                   <option value="Excellent">Excellent</option>
                   <option value="Very good">Very good</option>
                   <option value="Good">Good</option>
                   <option value="Fair">Fair</option>
                   <option value="Poor">Poor</option>
                 </select>
               </div>
             </div>

             {/* Medical History - Cardiovascular */}
             <div className="bg-gray-50 p-4 rounded-lg">
               <h3 className="text-lg font-semibold text-gray-800 mb-4">Cardiovascular History</h3>
               <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                 <div className="flex items-center">
                   <input
                     type="checkbox"
                     name="had_heart_attack"
                     checked={healthMetrics.had_heart_attack}
                     onChange={handleInputChange}
                     className="mr-2"
                   />
                   <label className="text-sm text-gray-700">Heart Attack</label>
                 </div>
                 <div className="flex items-center">
                   <input
                     type="checkbox"
                     name="had_angina"
                     checked={healthMetrics.had_angina}
                     onChange={handleInputChange}
                     className="mr-2"
                   />
                   <label className="text-sm text-gray-700">Angina</label>
                 </div>
                 <div className="flex items-center">
                   <input
                     type="checkbox"
                     name="had_stroke"
                     checked={healthMetrics.had_stroke}
                     onChange={handleInputChange}
                     className="mr-2"
                   />
                   <label className="text-sm text-gray-700">Stroke</label>
                 </div>
               </div>
             </div>

             {/* Medical History - Chronic Conditions */}
             <div className="bg-gray-50 p-4 rounded-lg">
               <h3 className="text-lg font-semibold text-gray-800 mb-4">Chronic Conditions</h3>
               <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                 <div>
                   <label className="block text-sm font-medium text-gray-700 mb-2">Diabetes</label>
                   <select
                     name="had_diabetes"
                     value={healthMetrics.had_diabetes}
                     onChange={handleInputChange}
                     className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                   >
                     <option value="No">No</option>
                     <option value="Yes">Yes</option>
                     <option value="No, pre-diabetes or borderline diabetes">Pre-diabetes</option>
                     <option value="Yes, but female told only during pregnancy">Gestational only</option>
                   </select>
                 </div>
                 <div className="grid grid-cols-2 gap-2">
                   <div className="flex items-center">
                     <input
                       type="checkbox"
                       name="had_asthma"
                       checked={healthMetrics.had_asthma}
                       onChange={handleInputChange}
                       className="mr-2"
                     />
                     <label className="text-sm text-gray-700">Asthma</label>
                   </div>
                   <div className="flex items-center">
                     <input
                       type="checkbox"
                       name="had_copd"
                       checked={healthMetrics.had_copd}
                       onChange={handleInputChange}
                       className="mr-2"
                     />
                     <label className="text-sm text-gray-700">COPD</label>
                   </div>
                   <div className="flex items-center">
                     <input
                       type="checkbox"
                       name="had_kidney_disease"
                       checked={healthMetrics.had_kidney_disease}
                       onChange={handleInputChange}
                       className="mr-2"
                     />
                     <label className="text-sm text-gray-700">Kidney Disease</label>
                   </div>
                   <div className="flex items-center">
                     <input
                       type="checkbox"
                       name="had_arthritis"
                       checked={healthMetrics.had_arthritis}
                       onChange={handleInputChange}
                       className="mr-2"
                     />
                     <label className="text-sm text-gray-700">Arthritis</label>
                   </div>
                   <div className="flex items-center">
                     <input
                       type="checkbox"
                       name="had_skin_cancer"
                       checked={healthMetrics.had_skin_cancer}
                       onChange={handleInputChange}
                       className="mr-2"
                     />
                     <label className="text-sm text-gray-700">Skin Cancer</label>
                   </div>
                   <div className="flex items-center">
                     <input
                       type="checkbox"
                       name="had_depressive_disorder"
                       checked={healthMetrics.had_depressive_disorder}
                       onChange={handleInputChange}
                       className="mr-2"
                     />
                     <label className="text-sm text-gray-700">Depression</label>
                   </div>
                 </div>
               </div>
             </div>

             {/* Functional Status */}
             <div className="bg-gray-50 p-4 rounded-lg">
               <h3 className="text-lg font-semibold text-gray-800 mb-4">Functional Status</h3>
               <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                 <div className="flex items-center">
                   <input
                     type="checkbox"
                     name="deaf_or_hard_of_hearing"
                     checked={healthMetrics.deaf_or_hard_of_hearing}
                     onChange={handleInputChange}
                     className="mr-2"
                   />
                   <label className="text-sm text-gray-700">Hearing Difficulty</label>
                 </div>
                 <div className="flex items-center">
                   <input
                     type="checkbox"
                     name="blind_or_vision_difficulty"
                     checked={healthMetrics.blind_or_vision_difficulty}
                     onChange={handleInputChange}
                     className="mr-2"
                   />
                   <label className="text-sm text-gray-700">Vision Difficulty</label>
                 </div>
                 <div className="flex items-center">
                   <input
                     type="checkbox"
                     name="difficulty_concentrating"
                     checked={healthMetrics.difficulty_concentrating}
                     onChange={handleInputChange}
                     className="mr-2"
                   />
                   <label className="text-sm text-gray-700">Difficulty Concentrating</label>
                 </div>
                 <div className="flex items-center">
                   <input
                     type="checkbox"
                     name="difficulty_walking"
                     checked={healthMetrics.difficulty_walking}
                     onChange={handleInputChange}
                     className="mr-2"
                   />
                   <label className="text-sm text-gray-700">Difficulty Walking</label>
                 </div>
                 <div className="flex items-center">
                   <input
                     type="checkbox"
                     name="difficulty_dressing_bathing"
                     checked={healthMetrics.difficulty_dressing_bathing}
                     onChange={handleInputChange}
                     className="mr-2"
                   />
                   <label className="text-sm text-gray-700">Difficulty Dressing/Bathing</label>
                 </div>
                 <div className="flex items-center">
                   <input
                     type="checkbox"
                     name="difficulty_errands"
                     checked={healthMetrics.difficulty_errands}
                     onChange={handleInputChange}
                     className="mr-2"
                   />
                   <label className="text-sm text-gray-700">Difficulty with Errands</label>
                 </div>
               </div>
             </div>

             {/* Lifestyle Factors */}
             <div className="bg-gray-50 p-4 rounded-lg">
               <h3 className="text-lg font-semibold text-gray-800 mb-4">Lifestyle Factors</h3>
               <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                 <div>
                   <label className="block text-sm font-medium text-gray-700 mb-2">Smoking Status</label>
                   <select
                     name="smoker_status"
                     value={healthMetrics.smoker_status}
                     onChange={handleInputChange}
                     className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                   >
                     <option value="Never smoked">Never smoked</option>
                     <option value="Former smoker">Former smoker</option>
                     <option value="Current smoker - now smokes every day">Current daily smoker</option>
                     <option value="Current smoker - now smokes some days">Current occasional smoker</option>
                   </select>
                 </div>
                 <div>
                   <label className="block text-sm font-medium text-gray-700 mb-2">E-cigarette Usage</label>
                   <select
                     name="ecigarette_usage"
                     value={healthMetrics.ecigarette_usage}
                     onChange={handleInputChange}
                     className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                   >
                     <option value="Never used e-cigarettes in my entire life">Never used</option>
                     <option value="Use them every day">Daily use</option>
                     <option value="Use them some days">Occasional use</option>
                     <option value="Not at all (right now)">Not currently</option>
                   </select>
                 </div>
                 <div className="flex items-center">
                   <input
                     type="checkbox"
                     name="alcohol_drinkers"
                     checked={healthMetrics.alcohol_drinkers}
                     onChange={handleInputChange}
                     className="mr-2"
                   />
                   <label className="text-sm text-gray-700">Alcohol Drinker</label>
                 </div>
               </div>
             </div>

             {/* Preventive Care */}
             <div className="bg-gray-50 p-4 rounded-lg">
               <h3 className="text-lg font-semibold text-gray-800 mb-4">Preventive Care</h3>
               <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                 <div className="flex items-center">
                   <input
                     type="checkbox"
                     name="chest_scan"
                     checked={healthMetrics.chest_scan}
                     onChange={handleInputChange}
                     className="mr-2"
                   />
                   <label className="text-sm text-gray-700">Recent Chest Scan</label>
                 </div>
                 <div className="flex items-center">
                   <input
                     type="checkbox"
                     name="hiv_testing"
                     checked={healthMetrics.hiv_testing}
                     onChange={handleInputChange}
                     className="mr-2"
                   />
                   <label className="text-sm text-gray-700">HIV Testing</label>
                 </div>
                 <div className="flex items-center">
                   <input
                     type="checkbox"
                     name="flu_vax_last_12"
                     checked={healthMetrics.flu_vax_last_12}
                     onChange={handleInputChange}
                     className="mr-2"
                   />
                   <label className="text-sm text-gray-700">Flu Vaccine (Last 12 months)</label>
                 </div>
                 <div className="flex items-center">
                   <input
                     type="checkbox"
                     name="pneumo_vax_ever"
                     checked={healthMetrics.pneumo_vax_ever}
                     onChange={handleInputChange}
                     className="mr-2"
                   />
                   <label className="text-sm text-gray-700">Pneumonia Vaccine</label>
                 </div>
                 <div>
                   <label className="block text-sm font-medium text-gray-700 mb-2">Tetanus Vaccine (Last 10 years)</label>
                   <select
                     name="tetanus_last_10_tdap"
                     value={healthMetrics.tetanus_last_10_tdap}
                     onChange={handleInputChange}
                     className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                   >
                     <option value="No">No</option>
                     <option value="Yes, received Tdap">Yes, Tdap</option>
                     <option value="Yes, received tetanus shot but not sure what type">Yes, unsure type</option>
                   </select>
                 </div>
                 <div className="flex items-center">
                   <input
                     type="checkbox"
                     name="high_risk_last_year"
                     checked={healthMetrics.high_risk_last_year}
                     onChange={handleInputChange}
                     className="mr-2"
                   />
                   <label className="text-sm text-gray-700">High Risk Activities (Last Year)</label>
                 </div>
               </div>
             </div>

             {/* Additional Information */}
             <div className="bg-gray-50 p-4 rounded-lg">
               <h3 className="text-lg font-semibold text-gray-800 mb-4">Additional Information</h3>
               <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                 <div>
                   <label className="block text-sm font-medium text-gray-700 mb-2">Race/Ethnicity (Optional)</label>
                   <select
                     name="race_ethnicity_category"
                     value={healthMetrics.race_ethnicity_category}
                     onChange={handleInputChange}
                     className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                   >
                     <option value="Not specified">Not specified</option>
                     <option value="White only, Non-Hispanic">White, Non-Hispanic</option>
                     <option value="Black only, Non-Hispanic">Black, Non-Hispanic</option>
                     <option value="Hispanic">Hispanic</option>
                     <option value="Asian only, Non-Hispanic">Asian, Non-Hispanic</option>
                     <option value="Other race only, Non-Hispanic">Other, Non-Hispanic</option>
                     <option value="Multiracial, Non-Hispanic">Multiracial, Non-Hispanic</option>
                   </select>
                 </div>
                 <div>
                   <label className="block text-sm font-medium text-gray-700 mb-2">Medication Adherence (0-1)</label>
                   <input
                     type="number"
                     step="0.1"
                     min="0"
                     max="1"
                     name="medication_adherence"
                     value={healthMetrics.medication_adherence}
                     onChange={handleInputChange}
                     className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                   />
                 </div>
               </div>
             </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-gradient-to-r from-blue-600 to-purple-600 text-white py-4 px-6 rounded-xl font-semibold text-lg hover:from-blue-700 hover:to-purple-700 focus:outline-none focus:ring-4 focus:ring-blue-300 disabled:opacity-50 disabled:cursor-not-allowed transform hover:scale-[1.02] transition-all duration-200 shadow-lg"
            >
              {loading ? (
                <div className="flex items-center justify-center">
                  <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                  <div className="flex flex-col items-center">
                    <span>Assessing Health...</span>
                    <span className="text-xs mt-1 opacity-75">This may take up to 2 minutes if the model is training</span>
                  </div>
                </div>
              ) : (
                'Assess Health'
              )}
            </button>
          </form>

          {error && (
            <div className="mt-6 p-4 bg-red-50 border-l-4 border-red-400 text-red-700 rounded-lg shadow-sm">
              <div className="flex items-center">
                <svg className="w-5 h-5 mr-2" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                </svg>
                {error}
              </div>
            </div>
          )}
        </div>

        {/* Action Buttons - shown after completing assessment */}
           {assessment && !showResults && (
             <div className="mt-8 flex flex-col sm:flex-row gap-4 justify-center">
               <button
                 onClick={() => setShowResults(true)}
                 className="px-8 py-4 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-xl font-semibold text-lg hover:from-blue-700 hover:to-purple-700 focus:outline-none focus:ring-4 focus:ring-blue-300 transform hover:scale-[1.02] transition-all duration-200 shadow-lg flex items-center justify-center"
               >
                 <svg className="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                   <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                 </svg>
                 View Detailed Results
               </button>
               <button
                 onClick={() => {
                   setAssessment(null);
                   setShowResults(false);
                   setHealthMetrics({
                     age: '',
                     gender: '',
                     systolic_bp: '',
                     diastolic_bp: '',
                     heart_rate: '',
                     weight: '',
                     glucose: '',
                     cholesterol: '',
                     creatinine: '',
                     hba1c: '',
                     medication_adherence: 0.8
                   });
                 }}
                 className="px-8 py-4 bg-gradient-to-r from-gray-600 to-gray-700 text-white rounded-xl font-semibold text-lg hover:from-gray-700 hover:to-gray-800 focus:outline-none focus:ring-4 focus:ring-gray-300 transform hover:scale-[1.02] transition-all duration-200 shadow-lg flex items-center justify-center"
               >
                 <svg className="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                   <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                 </svg>
                 New Assessment
               </button>
             </div>
           )}
      </div>
       </div>
     </div>
   );
};

export default HealthAssessment;