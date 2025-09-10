import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import axios from 'axios';
import { patientAPI } from '../utils/api';
import HealthResults from './HealthResults';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  BarChart,
  Bar,
  Area,
  AreaChart
} from 'recharts';
import {
  ArrowLeft,
  RefreshCw,
  Download,
  AlertTriangle,
  TrendingUp,
  CheckCircle,
  Activity,
  Heart,
  Droplets,
  Scale,
  Pill,
  FileText,
  Calendar,
  User
} from 'lucide-react';
import jsPDF from 'jspdf';

function PatientDetail() {
  const { patientId } = useParams();
  const [patientData, setPatientData] = useState(null);
  const [riskPrediction, setRiskPrediction] = useState(null);
  const [recommendations, setRecommendations] = useState(null);
  const [realtimeAssessment, setRealtimeAssessment] = useState(null);
  const [loading, setLoading] = useState(true);
  const [predicting, setPredicting] = useState(false);
  const [explaining, setExplaining] = useState(false);
  const [assessmentLoading, setAssessmentLoading] = useState(false);
  const [error, setError] = useState('');
  const [activeTab, setActiveTab] = useState('vitals');
  const [showRealtimeView, setShowRealtimeView] = useState(false);

  const fetchPatientData = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`/api/patient/${patientId}/data`);
      setPatientData(response.data);
      setError('');
    } catch (err) {
      console.error('Error fetching patient data:', err);
      setError('Failed to load patient data');
    } finally {
      setLoading(false);
    }
  };

  const predictRisk = async () => {
    try {
      setPredicting(true);
      const response = await axios.post(`/api/patient/${patientId}/predict`);
      setRiskPrediction(response.data);
    } catch (err) {
      console.error('Error predicting risk:', err);
      setError('Failed to predict risk');
    } finally {
      setPredicting(false);
    }
  };

  const explainRisk = async () => {
    try {
      setExplaining(true);
      const response = await axios.post(`/api/patient/${patientId}/explain`);
      setRecommendations(response.data);
    } catch (err) {
      console.error('Error explaining risk:', err);
      setError('Failed to explain risk');
    } finally {
      setExplaining(false);
    }
  };

  const fetchRealtimeAssessment = async () => {
    try {
      setAssessmentLoading(true);
      const response = await patientAPI.getRealtimeAssessment(patientId);
      setRealtimeAssessment(response.data);
      setError('');
    } catch (err) {
      console.error('Error fetching real-time assessment:', err);
      setError('Failed to load real-time assessment');
    } finally {
      setAssessmentLoading(false);
    }
  };

  const toggleRealtimeView = () => {
    setShowRealtimeView(!showRealtimeView);
    if (!showRealtimeView && !realtimeAssessment) {
      fetchRealtimeAssessment();
    }
  };

  useEffect(() => {
    if (patientId) {
      fetchPatientData();
    }
  }, [patientId]);

  const getRiskLevel = (score) => {
    if (score > 0.7) return {
      level: 'High',
      color: 'text-danger-700 dark:text-danger-300',
      bg: 'bg-danger-100 dark:bg-danger-900/30',
      icon: AlertTriangle
    };
    if (score > 0.4) return {
      level: 'Medium',
      color: 'text-warning-700 dark:text-warning-300',
      bg: 'bg-warning-100 dark:bg-warning-900/30',
      icon: TrendingUp
    };
    return {
      level: 'Low',
      color: 'text-success-700 dark:text-success-300',
      bg: 'bg-success-100 dark:bg-success-900/30',
      icon: CheckCircle
    };
  };

  const formatChartData = (data, dateField, valueFields) => {
    return data.map(item => {
      const formatted = {
        date: new Date(item[dateField]).toLocaleDateString('en-US', {
          month: 'short',
          day: 'numeric'
        })
      };
      
      valueFields.forEach(field => {
        if (field === 'blood_pressure' && item[field]) {
          formatted.systolic = item[field].systolic;
          formatted.diastolic = item[field].diastolic;
        } else {
          formatted[field] = item[field];
        }
      });
      
      return formatted;
    });
  };

  const exportToPDF = () => {
    const pdf = new jsPDF();
    const pageWidth = pdf.internal.pageSize.width;
    const margin = 20;
    let yPosition = margin;

    // Title
    pdf.setFontSize(20);
    pdf.text('Patient Risk Assessment Report', margin, yPosition);
    yPosition += 20;

    // Patient Info
    if (patientData?.patient) {
      pdf.setFontSize(14);
      pdf.text(`Patient: ${patientData.patient.name}`, margin, yPosition);
      yPosition += 10;
      pdf.text(`DOB: ${new Date(patientData.patient.dob).toLocaleDateString()}`, margin, yPosition);
      yPosition += 10;
      pdf.text(`Gender: ${patientData.patient.gender}`, margin, yPosition);
      yPosition += 20;
    }

    // Risk Score
    if (riskPrediction) {
      const risk = getRiskLevel(riskPrediction.risk_score);
      pdf.setFontSize(16);
      pdf.text('Risk Assessment', margin, yPosition);
      yPosition += 15;
      pdf.setFontSize(12);
      pdf.text(`Risk Score: ${(riskPrediction.risk_score * 100).toFixed(4)}%`, margin, yPosition);
      yPosition += 10;
      pdf.text(`Risk Level: ${risk.level}`, margin, yPosition);
      yPosition += 10;
      pdf.text(`Generated: ${new Date(riskPrediction.date).toLocaleDateString()}`, margin, yPosition);
      yPosition += 20;
    }

    // Recommendations
    if (recommendations) {
      pdf.setFontSize(16);
      pdf.text('AI Recommendations', margin, yPosition);
      yPosition += 15;
      pdf.setFontSize(12);
      
      const splitText = pdf.splitTextToSize(recommendations.recommendation, pageWidth - 2 * margin);
      pdf.text(splitText, margin, yPosition);
      yPosition += splitText.length * 5 + 10;
      
      pdf.text('Explanation:', margin, yPosition);
      yPosition += 10;
      const splitExplanation = pdf.splitTextToSize(recommendations.explanation, pageWidth - 2 * margin);
      pdf.text(splitExplanation, margin, yPosition);
    }

    // Save PDF
    pdf.save(`patient-${patientId}-report-${new Date().toISOString().split('T')[0]}.pdf`);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900 p-6">
        <div className="max-w-7xl mx-auto">
          <div className="animate-pulse">
            <div className="h-8 bg-gray-200 dark:bg-gray-700 rounded w-1/4 mb-6"></div>
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="lg:col-span-2">
                <div className="card p-6 mb-6">
                  <div className="h-64 bg-gray-200 dark:bg-gray-700 rounded"></div>
                </div>
              </div>
              <div>
                <div className="card p-6">
                  <div className="h-32 bg-gray-200 dark:bg-gray-700 rounded"></div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (error && !patientData) {
    return (
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900 p-6">
        <div className="max-w-7xl mx-auto">
          <div className="text-center py-12">
            <AlertTriangle className="h-12 w-12 text-danger-500 mx-auto mb-4" />
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
              Error Loading Patient Data
            </h2>
            <p className="text-gray-600 dark:text-gray-400 mb-4">{error}</p>
            <button onClick={fetchPatientData} className="btn-primary">
              Try Again
            </button>
          </div>
        </div>
      </div>
    );
  }

  const vitalsData = patientData?.vitals ? formatChartData(
    patientData.vitals,
    'date',
    ['blood_pressure', 'heart_rate', 'weight', 'glucose']
  ) : [];

  const labsData = patientData?.labs ? formatChartData(
    patientData.labs,
    'date',
    ['cholesterol', 'creatinine', 'hba1c']
  ) : [];

  const medicationsData = patientData?.medications ? formatChartData(
    patientData.medications,
    'date',
    ['adherence']
  ) : [];

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900 p-6">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div className="flex items-center space-x-4">
            <Link to="/cohort" className="btn-outline p-2">
              <ArrowLeft className="h-4 w-4" />
            </Link>
            <div>
              <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                {patientData?.patient?.name || 'Patient Details'}
              </h1>
              <p className="text-gray-600 dark:text-gray-400 mt-1">
                Patient ID: {patientId}
              </p>
            </div>
          </div>
          <div className="flex items-center space-x-4">
            <button
              onClick={toggleRealtimeView}
              disabled={!patientData}
              className={`btn-outline flex items-center space-x-2 ${showRealtimeView ? 'bg-primary-100 dark:bg-primary-900 text-primary-700 dark:text-primary-300' : ''}`}
            >
              <Activity className="h-4 w-4" />
              <span>{showRealtimeView ? 'Hide' : 'Show'} Real-time Assessment</span>
            </button>
            <button
              onClick={exportToPDF}
              disabled={!patientData}
              className="btn-outline flex items-center space-x-2"
            >
              <Download className="h-4 w-4" />
              <span>Export PDF</span>
            </button>
            <button
              onClick={fetchPatientData}
              disabled={loading}
              className="btn-primary flex items-center space-x-2"
            >
              <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
              <span>Refresh</span>
            </button>
          </div>
        </div>

        {error && (
          <div className="bg-danger-50 dark:bg-danger-900/20 border border-danger-200 dark:border-danger-800 rounded-md p-4 mb-6">
            <p className="text-danger-700 dark:text-danger-300">{error}</p>
          </div>
        )}

        {/* Real-time Assessment Section */}
        {showRealtimeView && (
          <div className="mb-6">
            <div className="card p-6">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center space-x-3">
                  <Activity className="h-6 w-6 text-primary-600" />
                  <h2 className="text-xl font-semibold text-gray-900 dark:text-white">
                    Real-time Health Assessment
                  </h2>
                </div>
                {assessmentLoading && (
                  <div className="flex items-center space-x-2 text-gray-500">
                    <RefreshCw className="h-4 w-4 animate-spin" />
                    <span className="text-sm">Loading assessment...</span>
                  </div>
                )}
              </div>
              
              {realtimeAssessment ? (
                <HealthResults 
                  healthData={realtimeAssessment} 
                  showTitle={false}
                />
              ) : assessmentLoading ? (
                <div className="animate-pulse space-y-4">
                  <div className="h-32 bg-gray-200 dark:bg-gray-700 rounded"></div>
                  <div className="h-24 bg-gray-200 dark:bg-gray-700 rounded"></div>
                </div>
              ) : (
                <div className="text-center py-8">
                  <Activity className="h-12 w-12 text-gray-400 mx-auto mb-4" />
                  <p className="text-gray-500 dark:text-gray-400">
                    Click "Show Real-time Assessment" to load comprehensive health analysis
                  </p>
                </div>
              )}
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Main Content */}
          <div className="lg:col-span-2 space-y-6">
            {/* Patient Info Card */}
            {patientData?.patient && (
              <div className="card p-6">
                <div className="flex items-center space-x-4 mb-4">
                  <User className="h-8 w-8 text-primary-600" />
                  <div>
                    <h2 className="text-xl font-semibold text-gray-900 dark:text-white">
                      Patient Information
                    </h2>
                  </div>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div>
                    <p className="text-sm text-gray-500 dark:text-gray-400">Date of Birth</p>
                    <p className="font-medium text-gray-900 dark:text-white">
                      {new Date(patientData.patient.dob).toLocaleDateString()}
                    </p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500 dark:text-gray-400">Gender</p>
                    <p className="font-medium text-gray-900 dark:text-white">
                      {patientData.patient.gender}
                    </p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500 dark:text-gray-400">Age</p>
                    <p className="font-medium text-gray-900 dark:text-white">
                      {new Date().getFullYear() - new Date(patientData.patient.dob).getFullYear()} years
                    </p>
                  </div>
                </div>
              </div>
            )}

            {/* Data Visualization Tabs */}
            <div className="card">
              <div className="border-b border-gray-200 dark:border-gray-700">
                <nav className="flex space-x-8 px-6">
                  {[
                    { id: 'vitals', label: 'Vitals', icon: Activity },
                    { id: 'labs', label: 'Lab Results', icon: Droplets },
                    { id: 'medications', label: 'Medications', icon: Pill }
                  ].map(({ id, label, icon: Icon }) => (
                    <button
                      key={id}
                      onClick={() => setActiveTab(id)}
                      className={`flex items-center space-x-2 py-4 px-1 border-b-2 font-medium text-sm transition-colors duration-200 ${
                        activeTab === id
                          ? 'border-primary-500 text-primary-600 dark:text-primary-400'
                          : 'border-transparent text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-300'
                      }`}
                    >
                      <Icon className="h-4 w-4" />
                      <span>{label}</span>
                    </button>
                  ))}
                </nav>
              </div>

              <div className="p-6">
                {activeTab === 'vitals' && (
                  <div className="space-y-6">
                    {vitalsData.length > 0 ? (
                      <>
                        {/* Blood Pressure Chart */}
                        <div>
                          <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-4 flex items-center">
                            <Heart className="h-5 w-5 mr-2 text-red-500" />
                            Blood Pressure
                          </h3>
                          <div className="chart-container">
                            <ResponsiveContainer width="100%" height={300}>
                              <LineChart data={vitalsData}>
                                <CartesianGrid strokeDasharray="3 3" className="opacity-30" />
                                <XAxis dataKey="date" />
                                <YAxis />
                                <Tooltip />
                                <Legend />
                                <Line
                                  type="monotone"
                                  dataKey="systolic"
                                  stroke="#ef4444"
                                  strokeWidth={2}
                                  name="Systolic"
                                />
                                <Line
                                  type="monotone"
                                  dataKey="diastolic"
                                  stroke="#f97316"
                                  strokeWidth={2}
                                  name="Diastolic"
                                />
                              </LineChart>
                            </ResponsiveContainer>
                          </div>
                        </div>

                        {/* Other Vitals */}
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                          <div>
                            <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-4 flex items-center">
                              <Activity className="h-5 w-5 mr-2 text-blue-500" />
                              Heart Rate
                            </h3>
                            <div className="chart-container">
                              <ResponsiveContainer width="100%" height={200}>
                                <AreaChart data={vitalsData}>
                                  <CartesianGrid strokeDasharray="3 3" className="opacity-30" />
                                  <XAxis dataKey="date" />
                                  <YAxis />
                                  <Tooltip />
                                  <Area
                                    type="monotone"
                                    dataKey="heart_rate"
                                    stroke="#3b82f6"
                                    fill="#3b82f6"
                                    fillOpacity={0.3}
                                  />
                                </AreaChart>
                              </ResponsiveContainer>
                            </div>
                          </div>

                          <div>
                            <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-4 flex items-center">
                              <Scale className="h-5 w-5 mr-2 text-green-500" />
                              Weight
                            </h3>
                            <div className="chart-container">
                              <ResponsiveContainer width="100%" height={200}>
                                <LineChart data={vitalsData}>
                                  <CartesianGrid strokeDasharray="3 3" className="opacity-30" />
                                  <XAxis dataKey="date" />
                                  <YAxis />
                                  <Tooltip />
                                  <Line
                                    type="monotone"
                                    dataKey="weight"
                                    stroke="#10b981"
                                    strokeWidth={2}
                                  />
                                </LineChart>
                              </ResponsiveContainer>
                            </div>
                          </div>
                        </div>
                      </>
                    ) : (
                      <div className="text-center py-8 text-gray-500 dark:text-gray-400">
                        No vitals data available
                      </div>
                    )}
                  </div>
                )}

                {activeTab === 'labs' && (
                  <div>
                    {labsData.length > 0 ? (
                      <div className="space-y-6">
                        <h3 className="text-lg font-medium text-gray-900 dark:text-white flex items-center">
                          <Droplets className="h-5 w-5 mr-2 text-purple-500" />
                          Laboratory Results
                        </h3>
                        <div className="chart-container">
                          <ResponsiveContainer width="100%" height={400}>
                            <LineChart data={labsData}>
                              <CartesianGrid strokeDasharray="3 3" className="opacity-30" />
                              <XAxis dataKey="date" />
                              <YAxis />
                              <Tooltip />
                              <Legend />
                              <Line
                                type="monotone"
                                dataKey="cholesterol"
                                stroke="#8b5cf6"
                                strokeWidth={2}
                                name="Cholesterol"
                              />
                              <Line
                                type="monotone"
                                dataKey="creatinine"
                                stroke="#06b6d4"
                                strokeWidth={2}
                                name="Creatinine"
                              />
                              <Line
                                type="monotone"
                                dataKey="hba1c"
                                stroke="#f59e0b"
                                strokeWidth={2}
                                name="HbA1c"
                              />
                            </LineChart>
                          </ResponsiveContainer>
                        </div>
                      </div>
                    ) : (
                      <div className="text-center py-8 text-gray-500 dark:text-gray-400">
                        No lab data available
                      </div>
                    )}
                  </div>
                )}

                {activeTab === 'medications' && (
                  <div>
                    {medicationsData.length > 0 ? (
                      <div className="space-y-6">
                        <h3 className="text-lg font-medium text-gray-900 dark:text-white flex items-center">
                          <Pill className="h-5 w-5 mr-2 text-indigo-500" />
                          Medication Adherence
                        </h3>
                        <div className="chart-container">
                          <ResponsiveContainer width="100%" height={300}>
                            <BarChart data={medicationsData}>
                              <CartesianGrid strokeDasharray="3 3" className="opacity-30" />
                              <XAxis dataKey="date" />
                              <YAxis domain={[0, 1]} tickFormatter={(value) => `${(value * 100).toFixed(0)}%`} />
                              <Tooltip formatter={(value) => [`${(value * 100).toFixed(1)}%`, 'Adherence']} />
                              <Bar dataKey="adherence" fill="#6366f1" />
                            </BarChart>
                          </ResponsiveContainer>
                        </div>
                      </div>
                    ) : (
                      <div className="text-center py-8 text-gray-500 dark:text-gray-400">
                        No medication data available
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Sidebar */}
          <div className="space-y-6">
            {/* Risk Prediction Card */}
            <div className="card p-6">
              <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-4">
                Risk Assessment
              </h2>
              
              {riskPrediction ? (
                <div className="space-y-4">
                  <div className="text-center">
                    <div className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
                      {(riskPrediction.risk_score * 100).toFixed(4)}%
                    </div>
                    <div className="flex justify-center">
                      {(() => {
                        const risk = getRiskLevel(riskPrediction.risk_score);
                        const RiskIcon = risk.icon;
                        return (
                          <span className={`inline-flex items-center px-3 py-1 rounded-full text-sm font-medium ${risk.bg} ${risk.color}`}>
                            <RiskIcon className="h-4 w-4 mr-1" />
                            {risk.level} Risk
                          </span>
                        );
                      })()
                      }
                    </div>
                  </div>
                  <div className="text-sm text-gray-600 dark:text-gray-400 text-center">
                    <Calendar className="h-4 w-4 inline mr-1" />
                    Generated: {new Date(riskPrediction.date).toLocaleDateString()}
                  </div>
                </div>
              ) : (
                <div className="text-center">
                  <button
                    onClick={predictRisk}
                    disabled={predicting || !patientData}
                    className="btn-primary w-full flex items-center justify-center space-x-2"
                  >
                    {predicting ? (
                      <RefreshCw className="h-4 w-4 animate-spin" />
                    ) : (
                      <TrendingUp className="h-4 w-4" />
                    )}
                    <span>{predicting ? 'Predicting...' : 'Predict Risk'}</span>
                  </button>
                </div>
              )}
            </div>

            {/* AI Recommendations Card */}
            <div className="card p-6">
              <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-4 flex items-center">
                <FileText className="h-5 w-5 mr-2" />
                AI Recommendations
              </h2>
              
              {recommendations ? (
                <div className="space-y-4">
                  <div>
                    <h3 className="font-medium text-gray-900 dark:text-white mb-2">
                      Recommendation
                    </h3>
                    <p className="text-sm text-gray-600 dark:text-gray-400 leading-relaxed">
                      {recommendations.recommendation}
                    </p>
                  </div>
                  <div>
                    <h3 className="font-medium text-gray-900 dark:text-white mb-2">
                      Explanation
                    </h3>
                    <p className="text-sm text-gray-600 dark:text-gray-400 leading-relaxed">
                      {recommendations.explanation}
                    </p>
                  </div>
                  <div className="text-xs text-gray-500 dark:text-gray-500">
                    Generated: {new Date(recommendations.date).toLocaleDateString()}
                  </div>
                </div>
              ) : (
                <div className="text-center">
                  <button
                    onClick={explainRisk}
                    disabled={explaining || !riskPrediction}
                    className="btn-outline w-full flex items-center justify-center space-x-2"
                  >
                    {explaining ? (
                      <RefreshCw className="h-4 w-4 animate-spin" />
                    ) : (
                      <FileText className="h-4 w-4" />
                    )}
                    <span>{explaining ? 'Generating...' : 'Get AI Recommendations'}</span>
                  </button>
                  {!riskPrediction && (
                    <p className="text-xs text-gray-500 dark:text-gray-400 mt-2">
                      Generate risk prediction first
                    </p>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default PatientDetail;