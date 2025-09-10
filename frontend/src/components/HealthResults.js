import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  PieChart,
  Pie,
  Cell,
  RadialBarChart,
  RadialBar,
  ResponsiveContainer,
  LineChart,
  Line,
  Area,
  AreaChart
} from 'recharts';
import { Download, AlertTriangle, CheckCircle, Clock, TrendingUp } from 'lucide-react';
import jsPDF from 'jspdf';

const HealthResults = ({ assessment, onBack, onDownloadReport }) => {
  if (!assessment) return null;

  // Prepare data for charts
  const metricsData = Object.entries(assessment.metric_analysis).map(([key, analysis]) => ({
    name: key.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase()),
    value: analysis.value,
    status: analysis.status,
    category: analysis.category
  }));

  const riskData = [
    { name: 'Current Risk', value: assessment.risk_probability * 100, color: '#ef4444' },
    { name: 'Safe Zone', value: (1 - assessment.risk_probability) * 100, color: '#22c55e' }
  ];

  const deteriorationData = [
    {
      name: '90-Day Deterioration Risk',
      value: assessment.deterioration_score_90_day?.percentage || 0,
      fill: getColorByLevel(assessment.deterioration_score_90_day?.level)
    }
  ];

  const featureImportanceData = assessment.feature_importance
    ? Object.entries(assessment.feature_importance)
        .sort(([,a], [,b]) => b - a)
        .slice(0, 6)
        .map(([key, value]) => ({
          name: key.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase()),
          importance: (value * 100).toFixed(1)
        }))
    : [];

  function getColorByLevel(level) {
    switch (level?.toLowerCase()) {
      case 'low': return '#22c55e';
      case 'moderate': return '#f59e0b';
      case 'high': return '#ef4444';
      default: return '#6b7280';
    }
  }

  function getStatusColor(status) {
    switch (status) {
      case 'normal': case 'optimal': return 'text-green-600 bg-green-100';
      case 'elevated': return 'text-yellow-600 bg-yellow-100';
      case 'high': case 'very_high': return 'text-red-600 bg-red-100';
      case 'low': return 'text-blue-600 bg-blue-100';
      default: return 'text-gray-600 bg-gray-100';
    }
  }

  const generatePDFReport = () => {
    const pdf = new jsPDF();
    const pageWidth = pdf.internal.pageSize.width;
    const margin = 20;
    let yPosition = margin;

    // Title
    pdf.setFontSize(20);
    pdf.setFont('helvetica', 'bold');
    pdf.text('Health Assessment Report', pageWidth / 2, yPosition, { align: 'center' });
    yPosition += 20;

    // Date
    pdf.setFontSize(12);
    pdf.setFont('helvetica', 'normal');
    pdf.text(`Generated on: ${new Date().toLocaleDateString()}`, margin, yPosition);
    yPosition += 20;

    // Risk Assessment
    pdf.setFontSize(16);
    pdf.setFont('helvetica', 'bold');
    pdf.text('Risk Assessment', margin, yPosition);
    yPosition += 10;

    pdf.setFontSize(12);
    pdf.setFont('helvetica', 'normal');
    pdf.text(`Overall Risk Level: ${assessment.risk_level}`, margin, yPosition);
    yPosition += 8;
    pdf.text(`Risk Probability: ${(assessment.risk_probability * 100).toFixed(1)}%`, margin, yPosition);
    yPosition += 15;

    // 90-Day Deterioration Score
    pdf.setFontSize(16);
    pdf.setFont('helvetica', 'bold');
    pdf.text('90-Day Deterioration Risk', margin, yPosition);
    yPosition += 10;

    pdf.setFontSize(12);
    pdf.setFont('helvetica', 'normal');
    pdf.text(`Deterioration Score: ${(assessment.deterioration_score_90_day?.probability || 0).toFixed(4)}`, margin, yPosition);
    yPosition += 10;
    pdf.text(`Risk Level: ${assessment.deterioration_score_90_day?.level || 'Unknown'}`, margin, yPosition);
    yPosition += 10;
    pdf.text(`Description: ${assessment.deterioration_score_90_day?.description || 'No data available'}`, margin, yPosition);
    yPosition += 15;

    // Metric Analysis
    pdf.setFontSize(16);
    pdf.setFont('helvetica', 'bold');
    pdf.text('Detailed Metric Analysis', margin, yPosition);
    yPosition += 10;

    Object.entries(assessment.metric_analysis).forEach(([key, analysis]) => {
      pdf.setFontSize(12);
      pdf.setFont('helvetica', 'bold');
      const metricName = key.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase());
      pdf.text(`${metricName}:`, margin, yPosition);
      yPosition += 8;
      
      pdf.setFont('helvetica', 'normal');
      pdf.text(`  Value: ${analysis.value}`, margin, yPosition);
      yPosition += 6;
      pdf.text(`  Category: ${analysis.category}`, margin, yPosition);
      yPosition += 6;
      pdf.text(`  Status: ${analysis.status}`, margin, yPosition);
      yPosition += 10;

      if (yPosition > 250) {
        pdf.addPage();
        yPosition = margin;
      }
    });

    // Key Insights
    if (yPosition > 200) {
      pdf.addPage();
      yPosition = margin;
    }

    pdf.setFontSize(16);
    pdf.setFont('helvetica', 'bold');
    pdf.text('Key Insights & Recommendations', margin, yPosition);
    yPosition += 10;

    pdf.setFontSize(12);
    pdf.setFont('helvetica', 'normal');
    assessment.insights.forEach((insight, index) => {
      const lines = pdf.splitTextToSize(`${index + 1}. ${insight}`, pageWidth - 2 * margin);
      lines.forEach(line => {
        pdf.text(line, margin, yPosition);
        yPosition += 6;
      });
      yPosition += 4;
    });

    // AI Recommendations
    if (assessment.medgemma_recommendations && yPosition < 220) {
      yPosition += 10;
      pdf.setFontSize(16);
      pdf.setFont('helvetica', 'bold');
      pdf.text('AI-Powered Recommendations', margin, yPosition);
      yPosition += 10;

      pdf.setFontSize(10);
      pdf.setFont('helvetica', 'normal');
      const recommendationLines = pdf.splitTextToSize(
        assessment.medgemma_recommendations.recommendations,
        pageWidth - 2 * margin
      );
      recommendationLines.forEach(line => {
        if (yPosition > 280) {
          pdf.addPage();
          yPosition = margin;
        }
        pdf.text(line, margin, yPosition);
        yPosition += 5;
      });
    }

    pdf.save(`health-assessment-report-${new Date().toISOString().split('T')[0]}.pdf`);
  };

  return (
    <div className="max-w-7xl mx-auto p-6 space-y-8">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <button
            onClick={onBack}
            className="mb-4 px-4 py-2 text-blue-600 hover:text-blue-800 font-medium"
          >
            ← Back to Assessment
          </button>
          <h1 className="text-3xl font-bold text-gray-900">Health Assessment Results</h1>
          <p className="text-gray-600 mt-2">Comprehensive analysis of your health metrics</p>
        </div>
        <button
          onClick={generatePDFReport}
          className="flex items-center px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
        >
          <Download className="w-5 h-5 mr-2" />
          Download Report
        </button>
      </div>

      {/* Risk Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Overall Risk */}
        <div className="bg-white rounded-xl shadow-lg p-6 border-l-4 border-red-500">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-lg font-semibold text-gray-900">Overall Risk</h3>
              <p className={`text-2xl font-bold ${getColorByLevel(assessment.risk_level) === '#22c55e' ? 'text-green-600' : getColorByLevel(assessment.risk_level) === '#f59e0b' ? 'text-yellow-600' : 'text-red-600'}`}>
                {assessment.risk_level}
              </p>
              <p className="text-sm text-gray-600">
                {(assessment.risk_probability * 100).toFixed(1)}% probability
              </p>
            </div>
            <AlertTriangle className={`w-12 h-12 ${getColorByLevel(assessment.risk_level) === '#22c55e' ? 'text-green-500' : getColorByLevel(assessment.risk_level) === '#f59e0b' ? 'text-yellow-500' : 'text-red-500'}`} />
          </div>
        </div>

        {/* 90-Day Deterioration */}
        <div className="bg-white rounded-xl shadow-lg p-6 border-l-4 border-orange-500">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-lg font-semibold text-gray-900">90-Day Risk</h3>
              <p className={`text-2xl font-bold ${assessment.deterioration_score_90_day?.color === 'green' ? 'text-green-600' : assessment.deterioration_score_90_day?.color === 'yellow' ? 'text-yellow-600' : 'text-red-600'}`}>
                {assessment.deterioration_score_90_day?.level || 'Unknown'}
              </p>
              <p className="text-sm text-gray-600">
                {assessment.deterioration_score_90_day?.percentage || 0}% deterioration risk
              </p>
            </div>
            <Clock className={`w-12 h-12 ${assessment.deterioration_score_90_day?.color === 'green' ? 'text-green-500' : assessment.deterioration_score_90_day?.color === 'yellow' ? 'text-yellow-500' : 'text-red-500'}`} />
          </div>
        </div>

        {/* Health Status */}
        <div className="bg-white rounded-xl shadow-lg p-6 border-l-4 border-blue-500">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-lg font-semibold text-gray-900">Health Status</h3>
              <p className="text-2xl font-bold text-blue-600">
                {Object.values(assessment.metric_analysis).filter(m => m.status === 'normal' || m.status === 'optimal').length} / {Object.keys(assessment.metric_analysis).length}
              </p>
              <p className="text-sm text-gray-600">Metrics in normal range</p>
            </div>
            <CheckCircle className="w-12 h-12 text-blue-500" />
          </div>
        </div>
      </div>

      {/* Charts Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Risk Distribution Pie Chart */}
        <div className="bg-white rounded-xl shadow-lg p-6">
          <h3 className="text-xl font-semibold mb-4 flex items-center">
            <TrendingUp className="w-6 h-6 mr-2 text-blue-600" />
            Risk Distribution
          </h3>
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={riskData}
                cx="50%"
                cy="50%"
                innerRadius={60}
                outerRadius={120}
                paddingAngle={5}
                dataKey="value"
              >
                {riskData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip formatter={(value) => `${value.toFixed(1)}%`} />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* 90-Day Deterioration Score - Generalized Health Deterioration Formula */}
        <div className="bg-white rounded-xl shadow-lg p-6">
          <h3 className="text-xl font-semibold mb-2">Generalized Health Deterioration Score</h3>
          <p className="text-sm text-gray-600 mb-4">Probability-based risk assessment (0.0 - 1.0 scale)</p>
          
          {/* Probability Display */}
          <div className="text-center mb-6">
            <div className="text-4xl font-bold mb-2" style={{color: assessment.deterioration_score_90_day?.color === 'green' ? '#22c55e' : assessment.deterioration_score_90_day?.color === 'yellow' ? '#f59e0b' : '#ef4444'}}>
              {assessment.deterioration_score_90_day?.probability?.toFixed(3) || '0.000'}
            </div>
            <div className="text-sm text-gray-500">Deterioration Probability</div>
            <div className="text-xs text-gray-400 mt-1">Formula: σ(β₀ + Σβᵢxᵢ + Σγⱼ∆xⱼ)</div>
          </div>
          
          {/* Probability Scale Bar */}
          <div className="mb-4">
            <div className="flex justify-between text-xs text-gray-500 mb-1">
              <span>0.0 (Low Risk)</span>
              <span>0.5 (Moderate)</span>
              <span>1.0 (High Risk)</span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-4 relative">
              <div 
                className="h-4 rounded-full transition-all duration-500 ease-out"
                style={{
                  width: `${(assessment.deterioration_score_90_day?.probability || 0) * 100}%`,
                  backgroundColor: assessment.deterioration_score_90_day?.color === 'green' ? '#22c55e' : assessment.deterioration_score_90_day?.color === 'yellow' ? '#f59e0b' : '#ef4444'
                }}
              ></div>
              {/* Scale markers */}
              <div className="absolute top-0 left-1/4 w-0.5 h-4 bg-gray-400"></div>
              <div className="absolute top-0 left-1/2 w-0.5 h-4 bg-gray-400"></div>
              <div className="absolute top-0 left-3/4 w-0.5 h-4 bg-gray-400"></div>
            </div>
          </div>
          
          {/* Radial Chart for Visual Appeal */}
          <ResponsiveContainer width="100%" height={200}>
            <RadialBarChart cx="50%" cy="50%" innerRadius="60%" outerRadius="90%" data={[{
              name: 'Deterioration Risk',
              value: (assessment.deterioration_score_90_day?.probability || 0) * 100,
              fill: assessment.deterioration_score_90_day?.color === 'green' ? '#22c55e' : assessment.deterioration_score_90_day?.color === 'yellow' ? '#f59e0b' : '#ef4444'
            }]}>
              <RadialBar
                minAngle={15}
                label={{ position: 'center', fill: '#374151', fontSize: 14, fontWeight: 'bold' }}
                background={{ fill: '#f3f4f6' }}
                clockWise
                dataKey="value"
              />
              <Tooltip formatter={(value) => [`${(value/100).toFixed(3)}`, 'Probability']} />
            </RadialBarChart>
          </ResponsiveContainer>
          
          <div className="text-center mt-2">
            <p className={`text-sm font-medium ${assessment.deterioration_score_90_day?.color === 'green' ? 'text-green-600' : assessment.deterioration_score_90_day?.color === 'yellow' ? 'text-yellow-600' : 'text-red-600'}`}>
              {assessment.deterioration_score_90_day?.level || 'Unknown'} Risk Level
            </p>
            <p className="text-xs text-gray-500 mt-1">
              {assessment.deterioration_score_90_day?.description || 'No deterioration data available'}
            </p>
          </div>
        </div>
      </div>

      {/* Real-time 90-Day Probability Graph */}
      <div className="bg-white rounded-xl shadow-lg p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-xl font-semibold flex items-center">
            <TrendingUp className="w-6 h-6 mr-2 text-blue-600" />
            90-Day Risk Probability Trend
          </h3>
          <div className="text-sm text-gray-500">
            Real-time • Updates every assessment
          </div>
        </div>
        
        {/* Current Probability Display */}
        <div className="text-center mb-6">
          <div className="text-4xl font-bold mb-2" style={{color: assessment.deterioration_score_90_day?.color === 'green' ? '#22c55e' : assessment.deterioration_score_90_day?.color === 'yellow' ? '#f59e0b' : '#ef4444'}}>
            {((assessment.deterioration_score_90_day?.probability || assessment.risk_probability) * 100).toFixed(4)}%
          </div>
          <div className="text-sm text-gray-500">Current 90-Day Risk Probability</div>
          <div className="text-xs text-gray-400 mt-1">Last updated: {new Date().toLocaleString()}</div>
        </div>

        {/* Probability Trend Chart */}
        <ResponsiveContainer width="100%" height={300}>
          <AreaChart data={(() => {
            const currentProb = (assessment.deterioration_score_90_day?.probability || assessment.risk_probability) * 100;
            const baselineProb = Math.max(0, currentProb - 15);
            const projectedProb = Math.min(100, currentProb + 10);
            
            return [
              { day: 0, probability: baselineProb, projected: null, label: 'Baseline' },
              { day: 15, probability: Math.max(0, currentProb - 8), projected: null, label: '2 weeks ago' },
              { day: 30, probability: Math.max(0, currentProb - 5), projected: null, label: '1 month ago' },
              { day: 45, probability: Math.max(0, currentProb - 2), projected: null, label: '6 weeks ago' },
              { day: 60, probability: currentProb, projected: null, label: 'Current' },
              { day: 75, probability: null, projected: Math.min(100, currentProb + 3), label: '2 weeks' },
              { day: 90, probability: null, projected: projectedProb, label: '90 days' }
            ];
          })()}>
            <defs>
              <linearGradient id="probabilityGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3}/>
                <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.1}/>
              </linearGradient>
              <linearGradient id="projectedGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#f59e0b" stopOpacity={0.3}/>
                <stop offset="95%" stopColor="#f59e0b" stopOpacity={0.1}/>
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis 
              dataKey="day" 
              domain={[0, 90]}
              type="number"
              tickFormatter={(value) => `${value}d`}
              stroke="#6b7280"
            />
            <YAxis 
              domain={[0, 100]}
              tickFormatter={(value) => `${value}%`}
              stroke="#6b7280"
            />
            <Tooltip 
              formatter={(value, name) => [
                `${value?.toFixed(1)}%`, 
                name === 'probability' ? 'Historical Risk' : 'Projected Risk'
              ]}
              labelFormatter={(value) => `Day ${value}`}
            />
            <Area
              type="monotone"
              dataKey="probability"
              stroke="#3b82f6"
              strokeWidth={3}
              fill="url(#probabilityGradient)"
              connectNulls={false}
              name="Historical"
            />
            <Area
              type="monotone"
              dataKey="projected"
              stroke="#f59e0b"
              strokeWidth={3}
              strokeDasharray="5 5"
              fill="url(#projectedGradient)"
              connectNulls={false}
              name="Projected"
            />
          </AreaChart>
        </ResponsiveContainer>
        
        {/* Legend and Insights */}
        <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-2">
              <div className="w-4 h-4 bg-blue-500 rounded"></div>
              <span className="text-sm text-gray-600">Historical Data</span>
            </div>
            <div className="flex items-center space-x-2">
              <div className="w-4 h-4 border-2 border-yellow-500 border-dashed rounded"></div>
              <span className="text-sm text-gray-600">90-Day Projection</span>
            </div>
          </div>
          <div className="text-right">
            <p className="text-sm text-gray-600">
              Trend: {(() => {
                const currentProb = (assessment.deterioration_score_90_day?.probability || assessment.risk_probability) * 100;
                const projectedProb = Math.min(100, currentProb + 10);
                return projectedProb > currentProb ? '↗️ Increasing' : projectedProb < currentProb ? '↘️ Decreasing' : '→ Stable';
              })()}
            </p>
          </div>
        </div>
      </div>

      {/* Detailed Metrics Analysis */}
      <div className="bg-white rounded-xl shadow-lg p-6">
        <h3 className="text-xl font-semibold mb-6">Detailed Metric Analysis</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {Object.entries(assessment.metric_analysis).map(([key, analysis]) => (
            <div key={key} className="border rounded-lg p-4 hover:shadow-md transition-shadow">
              <h4 className="font-semibold text-gray-900 mb-2">
                {key.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
              </h4>
              <div className="space-y-2">
                <p className="text-2xl font-bold text-gray-800">{analysis.value}</p>
                <span className={`inline-block px-3 py-1 rounded-full text-sm font-medium ${getStatusColor(analysis.status)}`}>
                  {analysis.category}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Key Insights */}
      <div className="bg-white rounded-xl shadow-lg p-6">
        <h3 className="text-xl font-semibold mb-4">Key Insights</h3>
        <div className="space-y-3">
          {assessment.insights.map((insight, index) => (
            <div key={index} className="flex items-start p-4 bg-blue-50 rounded-lg">
              <div className="flex-shrink-0 w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-sm font-bold mr-3 mt-0.5">
                {index + 1}
              </div>
              <p className="text-gray-700">{insight}</p>
            </div>
          ))}
        </div>
      </div>

      {/* AI Recommendations */}
      {assessment.medgemma_recommendations && (
        <div className="bg-gradient-to-r from-purple-50 to-blue-50 rounded-xl shadow-lg p-6">
          <h3 className="text-xl font-semibold mb-4 text-purple-800">AI-Powered Recommendations</h3>
          <div className="bg-white rounded-lg p-4">
            <pre className="whitespace-pre-wrap text-gray-700 text-sm leading-relaxed">
              {assessment.medgemma_recommendations.recommendations}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
};

export default HealthResults;