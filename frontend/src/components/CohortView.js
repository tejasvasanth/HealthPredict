import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import axios from 'axios';
import { 
  Search, 
  Filter, 
  Download, 
  Eye, 
  RefreshCw,
  AlertTriangle,
  TrendingUp,
  CheckCircle
} from 'lucide-react';

function CohortView() {
  const [patients, setPatients] = useState([]);
  const [filteredPatients, setFilteredPatients] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [riskFilter, setRiskFilter] = useState('all');
  const [sortBy, setSortBy] = useState('risk_desc');

  const fetchPatients = async () => {
    try {
      setLoading(true);
      const response = await axios.get('/api/cohort');
      setPatients(response.data);
      setError('');
    } catch (err) {
      console.error('Error fetching patients:', err);
      setError('Failed to load patient data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPatients();
  }, []);

  // Filter and sort patients
  useEffect(() => {
    let filtered = [...patients];

    // Apply search filter
    if (searchTerm) {
      filtered = filtered.filter(patient => 
        patient.patient_name.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }

    // Apply risk filter
    if (riskFilter !== 'all') {
      filtered = filtered.filter(patient => {
        const score = patient.latest_risk_score;
        switch (riskFilter) {
          case 'high':
            return score > 0.7;
          case 'medium':
            return score > 0.4 && score <= 0.7;
          case 'low':
            return score <= 0.4;
          default:
            return true;
        }
      });
    }

    // Apply sorting
    filtered.sort((a, b) => {
      switch (sortBy) {
        case 'risk_desc':
          return b.latest_risk_score - a.latest_risk_score;
        case 'risk_asc':
          return a.latest_risk_score - b.latest_risk_score;
        case 'name_asc':
          return a.patient_name.localeCompare(b.patient_name);
        case 'name_desc':
          return b.patient_name.localeCompare(a.patient_name);
        case 'date_desc':
          return new Date(b.last_updated) - new Date(a.last_updated);
        case 'date_asc':
          return new Date(a.last_updated) - new Date(b.last_updated);
        default:
          return 0;
      }
    });

    setFilteredPatients(filtered);
  }, [patients, searchTerm, riskFilter, sortBy]);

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

  const exportData = () => {
    const csvContent = [
      ['Patient Name', 'Risk Score', 'Risk Level', 'Last Updated'],
      ...filteredPatients.map(patient => {
        const risk = getRiskLevel(patient.latest_risk_score);
        return [
          patient.patient_name,
          (patient.latest_risk_score * 100).toFixed(1) + '%',
          risk.level,
          new Date(patient.last_updated).toLocaleDateString()
        ];
      })
    ].map(row => row.join(',')).join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `cohort-risk-scores-${new Date().toISOString().split('T')[0]}.csv`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(url);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900 p-6">
        <div className="max-w-7xl mx-auto">
          <div className="animate-pulse">
            <div className="h-8 bg-gray-200 dark:bg-gray-700 rounded w-1/4 mb-6"></div>
            <div className="card p-6">
              <div className="space-y-4">
                {[...Array(5)].map((_, i) => (
                  <div key={i} className="h-16 bg-gray-200 dark:bg-gray-700 rounded"></div>
                ))}
              </div>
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
              Patient Cohort
            </h1>
            <p className="text-gray-600 dark:text-gray-400 mt-2">
              Monitor risk scores across all patients
            </p>
          </div>
          <div className="flex items-center space-x-4">
            <button
              onClick={exportData}
              className="btn-outline flex items-center space-x-2"
            >
              <Download className="h-4 w-4" />
              <span>Export CSV</span>
            </button>
            <button
              onClick={fetchPatients}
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

        {/* Filters */}
        <div className="card p-6 mb-6">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            {/* Search */}
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
              <input
                type="text"
                placeholder="Search patients..."
                className="input pl-10"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
              />
            </div>

            {/* Risk Filter */}
            <div className="relative">
              <Filter className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
              <select
                className="input pl-10 appearance-none"
                value={riskFilter}
                onChange={(e) => setRiskFilter(e.target.value)}
              >
                <option value="all">All Risk Levels</option>
                <option value="high">High Risk</option>
                <option value="medium">Medium Risk</option>
                <option value="low">Low Risk</option>
              </select>
            </div>

            {/* Sort */}
            <select
              className="input"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
            >
              <option value="risk_desc">Risk Score (High to Low)</option>
              <option value="risk_asc">Risk Score (Low to High)</option>
              <option value="name_asc">Name (A to Z)</option>
              <option value="name_desc">Name (Z to A)</option>
              <option value="date_desc">Recently Updated</option>
              <option value="date_asc">Oldest Updated</option>
            </select>

            {/* Results count */}
            <div className="flex items-center text-sm text-gray-600 dark:text-gray-400">
              Showing {filteredPatients.length} of {patients.length} patients
            </div>
          </div>
        </div>

        {/* Patient Table */}
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
              <thead className="bg-gray-50 dark:bg-gray-800">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                    Patient
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                    Risk Score
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                    Risk Level
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                    Last Updated
                  </th>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white dark:bg-gray-900 divide-y divide-gray-200 dark:divide-gray-700">
                {filteredPatients.length > 0 ? (
                  filteredPatients.map((patient) => {
                    const risk = getRiskLevel(patient.latest_risk_score);
                    const RiskIcon = risk.icon;
                    
                    return (
                      <tr key={patient.patient_id} className="hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors duration-200">
                        <td className="px-6 py-4 whitespace-nowrap">
                          <div className="text-sm font-medium text-gray-900 dark:text-white">
                            {patient.patient_name}
                          </div>
                          <div className="text-sm text-gray-500 dark:text-gray-400">
                            ID: {patient.patient_id.slice(0, 8)}...
                          </div>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          <div className="text-sm font-bold text-gray-900 dark:text-white">
                            {(patient.latest_risk_score * 100).toFixed(1)}%
                          </div>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${risk.bg} ${risk.color}`}>
                            <RiskIcon className="h-3 w-3 mr-1" />
                            {risk.level}
                          </span>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-400">
                          {new Date(patient.last_updated).toLocaleDateString()}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                          <Link
                            to={`/patient/${patient.patient_id}`}
                            className="inline-flex items-center px-3 py-1 border border-transparent text-sm leading-4 font-medium rounded-md text-primary-600 hover:text-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 transition-colors duration-200"
                          >
                            <Eye className="h-4 w-4 mr-1" />
                            View Details
                          </Link>
                        </td>
                      </tr>
                    );
                  })
                ) : (
                  <tr>
                    <td colSpan="5" className="px-6 py-12 text-center">
                      <div className="text-gray-500 dark:text-gray-400">
                        {searchTerm || riskFilter !== 'all' ? (
                          <div>
                            <p className="text-lg font-medium mb-2">No patients found</p>
                            <p className="text-sm">Try adjusting your search or filter criteria</p>
                          </div>
                        ) : (
                          <div>
                            <p className="text-lg font-medium mb-2">No patients available</p>
                            <p className="text-sm">Patient data will appear here once loaded</p>
                          </div>
                        )}
                      </div>
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Summary Stats */}
        {filteredPatients.length > 0 && (
          <div className="mt-6 grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="card p-4">
              <div className="text-center">
                <p className="text-2xl font-bold text-danger-600">
                  {filteredPatients.filter(p => p.latest_risk_score > 0.7).length}
                </p>
                <p className="text-sm text-gray-600 dark:text-gray-400">High Risk</p>
              </div>
            </div>
            <div className="card p-4">
              <div className="text-center">
                <p className="text-2xl font-bold text-warning-600">
                  {filteredPatients.filter(p => p.latest_risk_score > 0.4 && p.latest_risk_score <= 0.7).length}
                </p>
                <p className="text-sm text-gray-600 dark:text-gray-400">Medium Risk</p>
              </div>
            </div>
            <div className="card p-4">
              <div className="text-center">
                <p className="text-2xl font-bold text-success-600">
                  {filteredPatients.filter(p => p.latest_risk_score <= 0.4).length}
                </p>
                <p className="text-sm text-gray-600 dark:text-gray-400">Low Risk</p>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default CohortView;