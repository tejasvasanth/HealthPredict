import asyncio
import json
import logging
import os
from typing import Dict, Any, Optional
from datetime import datetime
import google.generativeai as genai

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MedGemmaService:
    """
    Service class for integrating with Google Gemini AI model.
    Provides medical recommendations based on patient health data.
    """
    
    def __init__(self):
        # Initialize Gemini API
        self.api_key = os.getenv("GEMINI_API_KEY")
        if self.api_key:
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel('gemini-1.5-flash')
            logger.info("MedGemma service initialized with Gemini API")
        else:
            logger.warning("GEMINI_API_KEY not found, will use fallback recommendations")
            self.model = None
        
        self.system_prompt = "You are a helpful medical expert. Provide concise, personalized health recommendations based on the patient's health assessment data. Use bullet points (•) instead of asterisks. Keep recommendations brief and actionable. Structure as: PRIORITY ACTIONS (max 4 items), LIFESTYLE (max 4 items), SEEK MEDICAL CARE FOR (max 2 items). Avoid lengthy explanations."
        self.max_tokens = 2048
    
    async def generate_recommendations(self, patient_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate personalized health recommendations using MedGemma AI.
        
        Args:
            patient_data: Dictionary containing patient health assessment data
            
        Returns:
            Dictionary containing AI-generated recommendations and metadata
        """
        try:
            # Format patient data for the AI model
            formatted_message = self._format_patient_data(patient_data)
            
            # For now, we'll simulate the Gradio client call since we need to install it properly
            # In production, this would use the actual Gradio client
            recommendations = await self._call_medgemma_api(formatted_message)
            
            return {
                "success": True,
                "recommendations": recommendations,
                "generated_at": datetime.utcnow().isoformat(),
                "model": "gemini-1.5-flash"
            }
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {str(e)}")
            return {
                "success": False,
                "error": f"Failed to generate recommendations: {str(e)}",
                "recommendations": self._get_fallback_recommendations(patient_data)
            }
    
    def _format_patient_data(self, patient_data: Dict[str, Any]) -> str:
        """
        Format patient health data into a structured message for the AI model.
        """
        # Extract key health metrics
        age = patient_data.get('age', 'Unknown')
        gender = patient_data.get('gender', 'Unknown')
        bmi = patient_data.get('bmi', 'Unknown')
        blood_pressure = patient_data.get('blood_pressure', 'Unknown')
        cholesterol = patient_data.get('cholesterol', 'Unknown')
        glucose = patient_data.get('glucose', 'Unknown')
        smoking = patient_data.get('smoking', 'Unknown')
        exercise = patient_data.get('exercise_frequency', 'Unknown')
        chronic_conditions = patient_data.get('chronic_conditions', [])
        risk_score = patient_data.get('deterioration_risk', 'Unknown')
        
        message = f"""
        Patient Health Assessment Summary:
        
        Demographics:
        - Age: {age}
        - Gender: {gender}
        
        Vital Signs & Metrics:
        - BMI: {bmi}
        - Blood Pressure: {blood_pressure}
        - Cholesterol Level: {cholesterol}
        - Glucose Level: {glucose}
        
        Lifestyle Factors:
        - Smoking Status: {smoking}
        - Exercise Frequency: {exercise}
        
        Medical History:
        - Chronic Conditions: {', '.join(chronic_conditions) if chronic_conditions else 'None reported'}
        
        Risk Assessment:
        - Deterioration Risk Score: {risk_score}
        
        Please provide concise personalized health recommendations in this format:
        
        PRIORITY ACTIONS: (max 4 bullet points)
        LIFESTYLE: (max 4 bullet points)
        SEEK MEDICAL CARE FOR: (max 2 bullet points)
        
        Use bullet points (•) not asterisks. Keep each point brief and actionable.
        """
        
        return message.strip()
    
    async def _call_medgemma_api(self, message: str) -> str:
        """
        Call the Gemini API for medical recommendations.
        """
        try:
            if not self.model:
                logger.warning("Gemini model not available, using fallback recommendations")
                return self._get_enhanced_fallback_recommendations(message)
            
            # Combine system prompt with user message
            full_prompt = f"{self.system_prompt}\n\n{message}"
            
            # Generate content using Gemini
            response = await asyncio.to_thread(self.model.generate_content, full_prompt)
            
            if response and response.text:
                return response.text.strip()
            else:
                logger.warning("Empty response from Gemini API, using fallback")
                return self._get_enhanced_fallback_recommendations(message)
                
        except Exception as api_error:
            logger.error(f"Gemini API call failed: {str(api_error)}")
            return self._get_enhanced_fallback_recommendations(message)
    
    def _get_enhanced_fallback_recommendations(self, message: str) -> str:
        """
        Generate enhanced fallback recommendations based on the patient message.
        """
        # Extract key health indicators from the message for more targeted advice
        recommendations = []
        
        # Priority Actions (max 3-4 items)
        recommendations.append("PRIORITY ACTIONS:")
        recommendations.append("• Schedule health checkup with your physician")
        
        # Check for specific conditions mentioned in the message
        if "blood pressure" in message.lower() or "hypertension" in message.lower():
            recommendations.append("• Monitor blood pressure daily, reduce sodium intake")
        
        if "diabetes" in message.lower() or "glucose" in message.lower():
            recommendations.append("• Monitor glucose levels, maintain consistent meal schedule")
        
        if "cholesterol" in message.lower():
            recommendations.append("• Follow heart-healthy diet, increase fiber intake")
        
        recommendations.append("• Begin appropriate exercise routine")
        
        # Lifestyle (max 4 items)
        recommendations.append("\nLIFESTYLE:")
        recommendations.append("• Mediterranean diet with fruits, vegetables, whole grains")
        recommendations.append("• 150 minutes moderate exercise weekly")
        recommendations.append("• 7-9 hours sleep, stress management")
        recommendations.append("• Stay hydrated (8-10 glasses water daily)")
        
        # When to seek care (condensed)
        recommendations.append("\nSEEK MEDICAL CARE FOR:")
        recommendations.append("• Chest pain, shortness of breath, dizziness")
        recommendations.append("• Sudden symptom changes or worsening conditions")
        
        recommendations.append("\nNote: Consult healthcare professionals for personalized advice.")
        
        return "\n".join(recommendations)
    
    def _get_fallback_recommendations(self, patient_data: Dict[str, Any]) -> str:
        """
        Provide basic fallback recommendations when AI service is unavailable.
        """
        return """GENERAL HEALTH RECOMMENDATIONS:

PRIORITY ACTIONS:
• Schedule annual health checkups
• Monitor vital signs regularly
• Track symptoms or changes

LIFESTYLE:
• Maintain balanced diet and regular exercise
• Get adequate sleep (7-9 hours)
• Manage stress effectively
• Avoid smoking, limit alcohol

SEEK CARE FOR:
• Concerning symptoms or condition changes
• Questions about your health status

Note: AI recommendations temporarily unavailable. Consult healthcare professionals for personalized advice."""

# Global service instance
medgemma_service = MedGemmaService()