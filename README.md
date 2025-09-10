# AI-Driven Risk Prediction Engine

A comprehensive healthcare risk prediction system that combines machine learning models with AI-powered explanations to assess patient risk scores and provide actionable clinical recommendations.

## 🏥 Overview

This application provides healthcare professionals with:
- **Real-time risk assessment** using machine learning models
- **AI-powered explanations** via Google's Gemini API
- **Interactive dashboards** for patient monitoring
- **Cohort-level analytics** for population health management
- **PDF export capabilities** for clinical documentation

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   React Frontend │    │  FastAPI Backend │    │   Supabase DB   │
│                 │    │                 │    │                 │
│ • Dashboard     │◄──►│ • ML Model      │◄──►│ • Patient Data  │
│ • Patient View  │    │ • Risk Scoring  │    │ • Risk Scores   │
│ • Cohort View   │    │ • AI Explanations│    │ • Recommendations│
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │   Gemini API    │
                       │                 │
                       │ • Explanations  │
                       │ • Recommendations│
                       └─────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- **Docker & Docker Compose** (recommended)
- **Node.js 18+** and **Python 3.11+** (for local development)
- **Supabase account** for database
- **Google AI Studio API key** for Gemini integration

### 1. Clone the Repository

```bash
git clone <repository-url>
cd ai-risk-prediction-engine
```

### 2. Environment Setup

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your credentials
# Required variables:
# - SUPABASE_URL
# - SUPABASE_ANON_KEY
# - SUPABASE_SERVICE_ROLE_KEY
# - GEMINI_API_KEY
```

### 3. Database Setup

1. Create a new Supabase project
2. Run the SQL commands from `init.sql` in your Supabase SQL editor
3. Update your `.env` file with Supabase credentials

### 4. Launch with Docker (Recommended)

```bash
# Build and start all services
docker-compose up --build

# Access the application
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# API Documentation: http://localhost:8000/docs
```

### 5. Local Development Setup

#### Backend Setup
```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Train and save the ML model
python model.py

# Start the FastAPI server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend Setup
```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm start
```

## 📊 Features

### 🔐 Authentication
- Secure JWT-based authentication
- Supabase integration for user management
- Protected routes and API endpoints

### 🤖 Machine Learning
- **Random Forest Classifier** for risk prediction
- **Feature Engineering** from patient vitals, labs, and medications
- **Model Evaluation** with AUROC, AUPRC, and calibration metrics
- **Synthetic Data Generation** for development and testing

### 🧠 AI-Powered Explanations
- **Google Gemini Integration** for natural language explanations
- **Risk Factor Analysis** with clinical context
- **Personalized Recommendations** based on patient data
- **Evidence-based Insights** for clinical decision support

### 📈 Interactive Dashboards
- **Patient Overview** with key metrics and trends
- **Vital Signs Visualization** (blood pressure, heart rate, weight)
- **Laboratory Results Tracking** (cholesterol, creatinine, HbA1c)
- **Medication Adherence Monitoring**
- **Risk Score Timeline** with historical trends

### 👥 Cohort Management
- **Population-level Analytics** for all patients
- **Risk Stratification** (High/Medium/Low risk categories)
- **Filtering and Sorting** capabilities
- **CSV Export** for external analysis
- **Real-time Updates** with refresh functionality

### 📄 Documentation & Export
- **PDF Report Generation** with patient summaries
- **Clinical Documentation** with AI recommendations
- **Print-friendly Layouts** for medical records
- **Data Export** in multiple formats

### 🎨 User Experience
- **Dark/Light Mode Toggle** for user preference
- **Responsive Design** for desktop and mobile
- **Loading States** and error handling
- **Intuitive Navigation** with breadcrumbs
- **Accessibility Features** following WCAG guidelines

## 🛠️ API Endpoints

### Authentication
- `POST /api/login` - User authentication

### Patient Data
- `GET /api/patient/{patient_id}/data` - Retrieve patient data
- `POST /api/patient/{patient_id}/predict` - Generate risk prediction
- `POST /api/patient/{patient_id}/explain` - Get AI explanations

### Cohort Management
- `GET /api/cohort` - Retrieve all patient risk scores

### System
- `GET /api/health` - Health check endpoint

## 🧪 Model Evaluation

Run comprehensive model evaluation:

```bash
# Generate evaluation report with plots
python evaluate_model.py
```

This generates:
- **Performance Metrics**: AUROC, AUPRC, Brier Score
- **Visualization Plots**: ROC curves, calibration plots, confusion matrix
- **Feature Importance Analysis**
- **Cross-validation Results**
- **Comprehensive Report** in Markdown format

## 📁 Project Structure

```
ai-risk-prediction-engine/
├── backend/                 # FastAPI backend
│   ├── main.py             # Main application file
│   ├── model.py            # ML model implementation
│   ├── requirements.txt    # Python dependencies
│   └── Dockerfile          # Backend container
├── frontend/               # React frontend
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── contexts/       # React contexts
│   │   ├── utils/          # Utility functions
│   │   └── App.js          # Main app component
│   ├── public/             # Static assets
│   ├── package.json        # Node.js dependencies
│   ├── Dockerfile          # Frontend container
│   └── nginx.conf          # Nginx configuration
├── docker-compose.yml      # Multi-container setup
├── init.sql               # Database schema
├── evaluate_model.py      # Model evaluation script
├── .env.example          # Environment template
└── README.md             # This file
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `SUPABASE_URL` | Supabase project URL | ✅ |
| `SUPABASE_ANON_KEY` | Supabase anonymous key | ✅ |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase service role key | ✅ |
| `GEMINI_API_KEY` | Google AI Studio API key | ✅ |
| `JWT_SECRET_KEY` | JWT signing secret | ✅ |
| `JWT_ALGORITHM` | JWT algorithm (default: HS256) | ❌ |
| `JWT_EXPIRATION_HOURS` | Token expiration (default: 24) | ❌ |
| `ADMIN_DEFAULT_PASSWORD` | Default admin password | ✅ |
| `FASTAPI_HOST` | Backend host (default: 0.0.0.0) | ❌ |
| `FASTAPI_PORT` | Backend port (default: 8000) | ❌ |
| `REACT_PORT` | Frontend port (default: 3000) | ❌ |

### Database Schema

The application uses the following main tables:
- `patients` - Patient demographic information
- `vitals` - Vital signs data (BP, HR, weight, glucose)
- `labs` - Laboratory results (cholesterol, creatinine, HbA1c)
- `medications` - Medication data with adherence tracking
- `risk_scores` - ML model predictions with timestamps
- `recommendations` - AI-generated explanations and recommendations

## 🚀 Deployment

### Docker Production Deployment

```bash
# Production build
docker-compose -f docker-compose.yml up --build -d

# Scale services if needed
docker-compose up --scale backend=2 --scale frontend=2
```

### Cloud Deployment Options

1. **AWS ECS/Fargate** with Application Load Balancer
2. **Google Cloud Run** for serverless deployment
3. **Azure Container Instances** for managed containers
4. **Kubernetes** for orchestrated deployment

### Environment-Specific Configurations

- **Development**: Use `.env.development`
- **Staging**: Use `.env.staging`
- **Production**: Use `.env.production`

## 🧪 Testing

### Backend Testing
```bash
cd backend
pytest tests/ -v --cov=.
```

### Frontend Testing
```bash
cd frontend
npm test
npm run test:coverage
```

### Integration Testing
```bash
# Start services
docker-compose up -d

# Run integration tests
pytest integration_tests/ -v
```

## 📈 Performance Monitoring

### Metrics to Monitor
- **API Response Times**
- **Model Prediction Latency**
- **Database Query Performance**
- **Memory and CPU Usage**
- **Error Rates and Exceptions**

### Recommended Tools
- **Prometheus + Grafana** for metrics
- **Sentry** for error tracking
- **New Relic** for APM
- **DataDog** for comprehensive monitoring

## 🔒 Security Considerations

### Data Protection
- **HIPAA Compliance** considerations for healthcare data
- **Encryption at Rest** for sensitive patient information
- **TLS/SSL** for data in transit
- **Access Controls** with role-based permissions

### API Security
- **JWT Authentication** with secure token handling
- **Rate Limiting** to prevent abuse
- **Input Validation** and sanitization
- **CORS Configuration** for cross-origin requests

### Infrastructure Security
- **Container Security** scanning
- **Network Segmentation** between services
- **Secrets Management** for API keys and credentials
- **Regular Security Updates** for dependencies

## 🤝 Contributing

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Commit changes**: `git commit -m 'Add amazing feature'`
4. **Push to branch**: `git push origin feature/amazing-feature`
5. **Open a Pull Request**

### Development Guidelines
- Follow **PEP 8** for Python code
- Use **ESLint** and **Prettier** for JavaScript
- Write **comprehensive tests** for new features
- Update **documentation** for API changes
- Follow **semantic versioning** for releases

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

### Common Issues

**Q: Model predictions are not working**
A: Ensure the ML model is trained by running `python backend/model.py`

**Q: Database connection errors**
A: Verify Supabase credentials in `.env` file and check network connectivity

**Q: AI explanations not generating**
A: Confirm Gemini API key is valid and has sufficient quota

**Q: Frontend not loading**
A: Check if backend is running and CORS is properly configured

### Getting Help

- **Documentation**: Check this README and inline code comments
- **Issues**: Open a GitHub issue for bugs or feature requests
- **Discussions**: Use GitHub Discussions for questions
- **Email**: Contact the development team

## 🙏 Acknowledgments

- **Supabase** for the excellent backend-as-a-service platform
- **Google AI** for the powerful Gemini API
- **React** and **FastAPI** communities for amazing frameworks
- **Healthcare professionals** who provided domain expertise
- **Open source contributors** who made this project possible

---

**Built with ❤️ for better healthcare outcomes**

*Last updated: January 2025*