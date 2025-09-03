import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import axios from 'axios';
import { 
  Users, 
  TrendingUp, 
  AlertTriangle, 
  Activity,
  ArrowRight,
  RefreshCw
} from 'lucide-react';

function Dashboard() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [lastUpdated, setLastUpdated] = useState(null);
  const [dashboardStats, setDashboardStats] = useState({
    totalPatients: 0,
    highRiskPatients: 0,
    mediumRiskPatients: 0,
    lowRiskPatients: 0,
    averageRiskScore: 0,
    recentHighRiskPatients: []
  });

  const fetchDashboardData = async () => {
    setLoading(true);
    setError('');
    try {
      // For now, using mock data since cohort view is being removed
      // Replace this with actual API call when backend endpoint is ready
      const mockStats = {
        totalPatients: 150,
        highRiskPatients: 12,
        mediumRiskPatients: 38,
        lowRiskPatients: 100,
        averageRiskScore: 0.35,
        recentHighRiskPatients: [
          {
            patient_id: '1',
            patient_name: 'John Doe',
            latest_risk_score: 0.85,
            last_updated: new Date().toISOString()
          },
          {
            patient_id: '2',
            patient_name: 'Jane Smith',
            latest_risk_score: 0.78,
            last_updated: new Date().toISOString()
          }
        ]
      };
      setDashboardStats(mockStats);
      setLastUpdated(new Date());
    } catch (err) {
      setError('Failed to load dashboard data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

  // Extract metrics from state
  const { totalPatients, highRiskPatients, mediumRiskPatients, lowRiskPatients, averageRiskScore, recentHighRiskPatients } = dashboardStats;

  const getRiskLevel = (score) => {
    if (score > 0.7) return { level: 'High', color: 'text-danger-600', bg: 'bg-danger-100' };
    if (score > 0.4) return { level: 'Medium', color: 'text-warning-600', bg: 'bg-warning-100' };
    return { level: 'Low', color: 'text-success-600', bg: 'bg-success-100' };
  };

  // recentHighRiskPatients is now part of dashboardStats

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900 p-6">
        <div className="max-w-7xl mx-auto">
          <div className="animate-pulse">
            <div className="h-8 bg-gray-200 dark:bg-gray-700 rounded w-1/4 mb-6"></div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
              {[...Array(4)].map((_, i) => (
                <div key={i} className="card p-6">
                  <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-3/4 mb-2"></div>
                  <div className="h-8 bg-gray-200 dark:bg-gray-700 rounded w-1/2"></div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900 p-6">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
              Risk Prediction Dashboard
            </h1>
            <p className="text-gray-600 dark:text-gray-400 mt-2">
              AI-driven chronic care risk assessment and monitoring
            </p>
          </div>
          <div className="flex items-center space-x-4">
            {lastUpdated && (
              <p className="text-sm text-gray-500 dark:text-gray-400">
                Last updated: {lastUpdated.toLocaleTimeString()}
              </p>
            )}
            <button
              onClick={fetchDashboardData}
              disabled={loading}
              className="btn-outline flex items-center space-x-2"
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

        {/* Metrics Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <div className="metric-card">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600 dark:text-gray-400">
                  Total Patients
                </p>
                <p className="text-3xl font-bold text-gray-900 dark:text-white">
                  {totalPatients}
                </p>
              </div>
              <div className="h-12 w-12 bg-primary-100 dark:bg-primary-900 rounded-lg flex items-center justify-center">
                <Users className="h-6 w-6 text-primary-600 dark:text-primary-400" />
              </div>
            </div>
          </div>

          <div className="metric-card">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600 dark:text-gray-400">
                  High Risk
                </p>
                <p className="text-3xl font-bold text-danger-600">
                  {highRiskPatients}
                </p>
              </div>
              <div className="h-12 w-12 bg-danger-100 dark:bg-danger-900 rounded-lg flex items-center justify-center">
                <AlertTriangle className="h-6 w-6 text-danger-600 dark:text-danger-400" />
              </div>
            </div>
          </div>

          <div className="metric-card">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600 dark:text-gray-400">
                  Medium Risk
                </p>
                <p className="text-3xl font-bold text-warning-600">
                  {mediumRiskPatients}
                </p>
              </div>
              <div className="h-12 w-12 bg-warning-100 dark:bg-warning-900 rounded-lg flex items-center justify-center">
                <TrendingUp className="h-6 w-6 text-warning-600 dark:text-warning-400" />
              </div>
            </div>
          </div>

          <div className="metric-card">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600 dark:text-gray-400">
                  Average Risk
                </p>
                <p className="text-3xl font-bold text-gray-900 dark:text-white">
                  {averageRiskScore}
                </p>
              </div>
              <div className="h-12 w-12 bg-secondary-100 dark:bg-secondary-900 rounded-lg flex items-center justify-center">
                <Activity className="h-6 w-6 text-secondary-600 dark:text-secondary-400" />
              </div>
            </div>
          </div>
        </div>

        {/* Risk Distribution */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
          <div className="card p-6">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Risk Distribution
            </h3>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  <div className="w-4 h-4 bg-success-500 rounded"></div>
                  <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
                    Low Risk (≤ 0.4)
                  </span>
                </div>
                <span className="text-sm font-bold text-gray-900 dark:text-white">
                  {lowRiskPatients} patients
                </span>
              </div>
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  <div className="w-4 h-4 bg-warning-500 rounded"></div>
                  <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
                    Medium Risk (0.4 - 0.7)
                  </span>
                </div>
                <span className="text-sm font-bold text-gray-900 dark:text-white">
                  {mediumRiskPatients} patients
                </span>
              </div>
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  <div className="w-4 h-4 bg-danger-500 rounded"></div>
                  <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
                    High Risk (> 0.7)
                  </span>
                </div>
                <span className="text-sm font-bold text-gray-900 dark:text-white">
                  {highRiskPatients} patients
                </span>
              </div>
            </div>
          </div>

          {/* High Risk Patients */}
          <div className="card p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
                High Risk Patients
              </h3>
              <Link 
                to="/cohort" 
                className="text-primary-600 hover:text-primary-700 text-sm font-medium flex items-center space-x-1"
              >
                <span>View All</span>
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
            <div className="space-y-3">
              {recentHighRiskPatients.length > 0 ? (
                recentHighRiskPatients.map((patient) => {
                  const risk = getRiskLevel(patient.latest_risk_score);
                  return (
                    <Link
                      key={patient.patient_id}
                      to={`/patient/${patient.patient_id}`}
                      className="block p-3 rounded-lg border border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors duration-200"
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="font-medium text-gray-900 dark:text-white">
                            {patient.patient_name}
                          </p>
                          <p className="text-sm text-gray-500 dark:text-gray-400">
                            Last updated: {new Date(patient.last_updated).toLocaleDateString()}
                          </p>
                        </div>
                        <div className="text-right">
                          <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${risk.bg} ${risk.color}`}>
                            {risk.level}
                          </span>
                          <p className="text-sm font-bold text-gray-900 dark:text-white mt-1">
                            {(patient.latest_risk_score * 100).toFixed(1)}%
                          </p>
                        </div>
                      </div>
                    </Link>
                  );
                })
              ) : (
                <p className="text-gray-500 dark:text-gray-400 text-center py-4">
                  No high-risk patients found
                </p>
              )}
            </div>
          </div>
        </div>

        {/* Quick Actions */}
        <div className="card p-6">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Quick Actions
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Link
              to="/cohort"
              className="flex items-center space-x-3 p-4 rounded-lg border border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors duration-200"
            >
              <Users className="h-8 w-8 text-primary-600" />
              <div>
                <p className="font-medium text-gray-900 dark:text-white">View All Patients</p>
                <p className="text-sm text-gray-500 dark:text-gray-400">Manage patient cohort</p>
              </div>
            </Link>
            
            <button className="flex items-center space-x-3 p-4 rounded-lg border border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors duration-200">
              <TrendingUp className="h-8 w-8 text-success-600" />
              <div>
                <p className="font-medium text-gray-900 dark:text-white">Generate Report</p>
                <p className="text-sm text-gray-500 dark:text-gray-400">Export analytics</p>
              </div>
            </button>
            
            <button className="flex items-center space-x-3 p-4 rounded-lg border border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors duration-200">
              <Activity className="h-8 w-8 text-warning-600" />
              <div>
                <p className="font-medium text-gray-900 dark:text-white">Model Performance</p>
                <p className="text-sm text-gray-500 dark:text-gray-400">View metrics</p>
              </div>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Dashboard;