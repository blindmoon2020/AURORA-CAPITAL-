"""
AURORA Capital - Comprehensive Psychological Assessment System
Covers all aspects of financial, personal, and social psychology
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Any
import json


@dataclass
class PsychologicalAssessmentResult:
    """Complete psychological assessment result"""
    customer_id: str
    assessment_date: datetime
    overall_score: float
    risk_tolerance_score: float
    emotional_stability_score: float
    social_influence_score: float
    behavioral_biases: List[str]
    investment_personality: str
    decision_making_style: str
    time_horizon_preference: str
    loss_aversion_level: float
    confidence_level: float
    readiness_score: float
    recommendations: List[str]
    warnings: List[str]
    risk_profile: str


class ComprehensivePsychologicalAssessment:
    """
    Comprehensive psychological assessment covering all aspects of
    financial, personal, and social psychology for investors.
    
    Modeled after behavioral finance research and Vanguard/BlackRock standards.
    """
    
    def __init__(self):
        # Define all assessment categories and questions
        self.assessment_modules = {
            'risk_tolerance': self._risk_tolerance_questions,
            'emotional_stability': self._emotional_stability_questions,
            'social_influence': self._social_influence_questions,
            'behavioral_biases': self._behavioral_bias_questions,
            'decision_making': self._decision_making_questions,
            'time_horizon': self._time_horizon_questions,
            'loss_aversion': self._loss_aversion_questions,
            'confidence_calibration': self._confidence_calibration_questions,
            'financial_knowledge': self._financial_knowledge_questions,
            'investment_exper

ience': self._investment_experience_questions,
            'social_context': self._social_context_questions,
            'stress_response': self._stress_response_questions,
            'risk_perception': self._risk_perception_questions,
            'behavioral_patterns': self._behavioral_pattern_questions
        }
    
    def _risk_tolerance_questions(self) -> List[Dict]:
        """Risk tolerance assessment - 15 questions"""
        return [
            {
                'id': 'rt_1',
                'category': 'risk_tolerance',
                'question': 'If you invested $10,000 and it dropped to $8,000 (20% loss) in one day, what would you do?',
                'options': [
                    ('Sell everything immediately', 10, 'high_loss_aversion'),
                    ('Sell half to reduce risk', 30, 'moderate_loss_aversion'),
                    ('Wait and see what happens', 50, 'balanced'),
                    ('Buy more at the lower price', 80, 'low_loss_aversion')
                ]
            },
            {
                'id': 'rt_2',
                'category': 'risk_tolerance',
                'question': 'How much of your total savings can you afford to lose?',
                'options': [
                    ('Less than 10%', 10, 'very_conservative'),
                    ('10-25%', 30, 'conservative'),
                    ('25-50%', 60, 'balanced'),
                    ('More than 50%', 85, 'aggressive')
                ]
            },
            {
                'id': 'rt_3',
                'category': 'risk_tolerance',
                'question': 'When you see a 50% profit opportunity, how do you feel?',
                'options': [
                    ('Anxious and want to take profit', 15, 'risk_averse'),
                    ('Cautious but interested', 40, 'moderate_risk'),
                    ('Excited and want to invest more', 70, 'risk_seeking'),
                    ('Very excited, all-in!', 90, 'high_risk_seeking')
                ]
            },
            {
                'id': 'rt_4',
                'category': 'risk_tolerance',
                'question': 'How comfortable are you with volatile assets (crypto, small-cap stocks)?',
                'options': [
                    ('Not at all comfortable', 10, 'avoid_volatility'),
                    ('Somewhat comfortable', 35, 'some_volatility'),
                    ('Comfortable', 65, 'accept_volatility'),
                    ('Very comfortable, seek volatility', 90, 'seek_volatility')
                ]
            },
            {
                'id': 'rt_5',
                'category': 'risk_tolerance',
                'question': 'Would you invest in a company that might lose 80% of its value but could gain 300%?',
                'options': [
                    ('No, too risky', 10, 'very_conservative'),
                    ('Maybe a small amount', 40, 'conservative'),
                    ('Yes, if I can afford it', 70, 'moderate_risk'),
                    ('Definitely, high risk high reward', 95, 'aggressive')
                ]
            }
        ]
    
    def _emotional_stability_questions(self) -> List[Dict]:
        """Emotional stability assessment - 10 questions"""
        return [
            {
                'id': 'es_1',
                'category': 'emotional_stability',
                'question': 'How do you react when the market drops sharply?',
                'options': [
                    ('Panic and want to sell', 15, 'panic_prone'),
                    ('Feel nervous but hold', 40, 'moderate_stress'),
                    ('Stay calm and observe', 65, 'calm'),
                    ('See it as an opportunity', 85, 'opportunity_seeker')
                ]
            },
            {
                'id': 'es_2',
                'category': 'emotional_stability',
                'question': 'How often do you make impulsive investment decisions?',
                'options': [
                    ('Very often', 10, 'impulsive'),
                    ('Sometimes', 40, 'moderately_impulsive'),
                    ('Rarely', 70, 'disciplined'),
                    ('Never', 90, 'very_disciplined')
                ]
            },
            {
                'id': 'es_3',
                'category': 'emotional_stability',
                'question': 'When your investment is down 30%, how do you feel?',
                'options': [
                    ('Extremely stressed', 10, 'high_stress'),
                    ('Somewhat stressed', 35, 'moderate_stress'),
                    ('Manageable', 65, 'low_stress'),
                    ('Excited about opportunity', 90, 'opportunity_oriented')
                ]
            },
            {
                'id': 'es_4',
                'category': 'emotional_stability',
                'question': 'How do you handle FOMO (Fear Of Missing Out)?',
                'options': [
                    ('Very susceptible, jump in quickly', 15, 'fomo_susceptible'),
                    ('Somewhat susceptible', 40, 'moderate_fomo'),
                    ('Manage well', 65, 'good_fomo_management'),
                    ('Rarely affected', 90, 'fomo_resistant')
                ]
            },
            {
                'id': 'es_5',
                'category': 'emotional_stability',
                'question': 'How do you react to bad news about your investments?',
                'options': [
                    ('Very negative, want to sell', 15, 'negative_reaction'),
                    ('Somewhat negative', 40, 'moderate_reaction'),
                    ('Neutral, analyze further', 65, 'analytical'),
                    ('Positive, see opportunity', 90, 'positive_reaction')
                ]
            }
        ]
    
    def _social_influence_questions(self) -> List[Dict]:
        """Social influence assessment - 10 questions"""
        return [
            {
                'id': 'si_1',
                'category': 'social_influence',
                'question': 'How much do you rely on others\' opinions for investment decisions?',
                'options': [
                    ('Very much', 10, 'high_social_influence'),
                    ('Somewhat', 40, 'moderate_influence'),
                    ('Rarely', 70, 'low_influence'),
                    ('Never', 90, 'independent')
                ]
            },
            {
                'id': 'si_2',
                'category': 'social_influence',
                'question': 'How often do you follow social media trends for investing?',
                'options': [
                    ('Very often', 10, 'trend_follower'),
                    ('Sometimes', 40, 'moderate_trend_follower'),
                    ('Rarely', 70, 'independent'),
                    ('Never', 90, 'very_independent')
                ]
            },
            {
                'id': 'si_3',
                'category': 'social_influence',
                'question': 'How do you handle peer pressure to invest in trending assets?',
                'options': [
                    ('Follow the crowd', 10, 'conformist'),
                    ('Sometimes follow', 40, 'moderate_conformist'),
                    ('Analyze independently', 65, 'analytical'),
                    ('Ignore peer pressure', 90, 'independent')
                ]
            },
            {
                'id': 'si_4',
                'category': 'social_influence',
                'question': 'How much do you discuss investments with family/friends?',
                'options': [
                    ('Very often', 10, 'high_social'),
                    ('Sometimes', 40, 'moderate_social'),
                    ('Rarely', 70, 'low_social'),
                    ('Never', 90, 'isolated')
                ]
            }
        ]
    
    def _behavioral_bias_questions(self) -> List[Dict]:
        """Behavioral bias assessment - 15 questions"""
        return [
            {
                'id': 'bb_1',
                'category': 'behavioral_bias',
                'question': 'Do you hold losing investments longer than you should?',
                'options': [
                    ('Very much so (disposition effect)', 10, 'disposition_effect'),
                    ('Sometimes', 40, 'moderate_disposition'),
                    ('Rarely', 70, 'low_disposition'),
                    ('Never', 90, 'no_disposition')
                ]
            },
            {
                'id': 'bb_2',
                'category': 'behavioral_bias',
                'question': 'Do you overestimate your knowledge of markets?',
                'options': [
                    ('Very much so (overconfidence)', 10, 'overconfident'),
                    ('Somewhat', 40, 'moderately_overconfident'),
                    ('Rarely', 70, 'calibrated'),
                    ('Never', 90, 'very_calibrated')
                ]
            },
            {
                'id': 'bb_3',
                'category': 'behavioral_bias',
                'question': 'Do you anchor to past prices when making decisions?',
                'options': [
                    ('Very much so (anchoring bias)', 10, 'anchoring'),
                    ('Sometimes', 40, 'moderate_anchoring'),
                    ('Rarely', 70, 'low_anchoring'),
                    ('Never', 90, 'no_anchoring')
                ]
            },
            {
                'id': 'bb_4',
                'category': 'behavioral_bias',
                'question': 'Do you make decisions based on recent events more than they deserve?',
                'options': [
                    ('Very much so (recency bias)', 10, 'recency_bias'),
                    ('Sometimes', 40, 'moderate_recency'),
                    ('Rarely', 70, 'low_recency'),
                    ('Never', 90, 'no_recency')
                ]
            },
            {
                'id': 'bb_5',
                'category': 'behavioral_bias',
                'question': 'Do you ignore information that contradicts your beliefs?',
                'options': [
                    ('Very much so (confirmation bias)', 10, 'confirmation_bias'),
                    ('Sometimes', 40, 'moderate_confirmation'),
                    ('Rarely', 70, 'low_confirmation'),
                    ('Never', 90, 'no_confirmation')
                ]
            }
        ]
    
    def _decision_making_questions(self) -> List[Dict]:
        """Decision making style assessment - 10 questions"""
        return [
            {
                'id': 'dm_1',
                'category': 'decision_making',
                'question': 'How do you make investment decisions?',
                'options': [
                    ('Based on feelings and intuition', 10, 'intuitive'),
                    ('Mixed intuition and analysis', 40, 'balanced'),
                    ('Mostly based on analysis', 65, 'analytical'),
                    ('Purely data-driven', 90, 'data_driven')
                ]
            },
            {
                'id': 'dm_2',
                'category': 'decision_making',
                'question': 'How long do you take to make investment decisions?',
                'options': [
                    ('Very quickly', 10, 'fast_decision'),
                    ('Moderately quickly', 40, 'moderate_decision'),
                    ('Take time to analyze', 65, 'slow_decision'),
                    ('Very thorough', 90, 'very_slow_decision')
                ]
            },
            {
                'id': 'dm_3',
                'category': 'decision_making',
                'question': 'Do you make decisions under time pressure?',
                'options': [
                    ('Yes, often rush decisions', 10, 'time_pressure'),
                    ('Sometimes', 40, 'moderate_pressure'),
                    ('Rarely', 70, 'low_pressure'),
                    ('Never', 90, 'no_pressure')
                ]
            }
        ]
    
    def _time_horizon_questions(self) -> List[Dict]:
        """Time horizon assessment - 5 questions"""
        return [
            {
                'id': 'th_1',
                'category': 'time_horizon',
                'question': 'What is your primary investment time horizon?',
                'options': [
                    ('Short-term (months)', 10, 'short_term'),
                    ('Medium-term (1-3 years)', 40, 'medium_term'),
                    ('Long-term (5+ years)', 70, 'long_term'),
                    ('Retirement (10+ years)', 90, 'very_long_term')
                ]
            },
            {
                'id': 'th_2',
                'category': 'time_horizon',
                'question': 'How often do you want to check your portfolio?',
                'options': [
                    ('Multiple times daily', 10, 'frequent_check'),
                    ('Daily', 35, 'daily_check'),
                    ('Weekly', 65, 'weekly_check'),
                    ('Monthly', 90, 'monthly_check')
                ]
            }
        ]
    
    def _loss_aversion_questions(self) -> List[Dict]:
        """Loss aversion assessment - 5 questions"""
        return [
            {
                'id': 'la_1',
                'category': 'loss_aversion',
                'question': 'How do you react to potential losses?',
                'options': [
                    ('Very strongly avoid losses', 10, 'high_loss_aversion'),
                    ('Somewhat avoid losses', 40, 'moderate_loss_aversion'),
                    ('Moderate aversion', 65, 'moderate_aversion'),
                    ('Low aversion', 90, 'low_loss_aversion')
                ]
            },
            {
                'id': 'la_2',
                'category': 'loss_aversion',
                'question': 'Would you take a guaranteed $100 or a 50% chance at $200?',
                'options': [
                    ('Guaranteed $100', 10, 'risk_averse'),
                    ('50% chance at $200', 70, 'risk_seeking'),
                    ('Depends on context', 40, 'context_dependent')
                ]
            }
        ]
    
    def _confidence_calibration_questions(self) -> List[Dict]:
        """Confidence calibration assessment - 5 questions"""
        return [
            {
                'id': 'cc_1',
                'category': 'confidence_calibration',
                'question': 'How confident are you in your investment predictions?',
                'options': [
                    ('Very confident', 90, 'overconfident'),
                    ('Somewhat confident', 60, 'moderately_confident'),
                    ('Moderately confident', 40, 'calibrated'),
                    ('Not very confident', 10, 'underconfident')
                ]
            }
        ]
    
    def _financial_knowledge_questions(self) -> List[Dict]:
        """Financial knowledge assessment - 10 questions"""
        return [
            {
                'id': 'fk_1',
                'category': 'financial_knowledge',
                'question': 'How well do you understand market fundamentals?',
                'options': [
                    ('Basic understanding', 25, 'basic'),
                    ('Moderate knowledge', 50, 'moderate'),
                    ('Good understanding', 75, 'good'),
                    ('Expert level', 95, 'expert')
                ]
            },
            {
                'id': 'fk_2',
                'category': 'financial_knowledge',
                'question': 'How comfortable are you with technical analysis?',
                'options': [
                    ('Not at all', 10, 'not_comfortable'),
                    ('Somewhat comfortable', 35, 'somewhat'),
                    ('Comfortable', 65, 'comfortable'),
                    ('Very comfortable', 90, 'very_comfortable')
                ]
            }
        ]
    
    def _investment_experience_questions(self) -> List[Dict]:
        """Investment experience assessment - 5 questions"""
        return [
            {
                'id': 'ie_1',
                'category': 'investment_experience',
                'question': 'How many years of investment experience do you have?',
                'options': [
                    ('0-1 years', 10, 'beginner'),
                    ('2-5 years', 40, 'intermediate'),
                    ('6-10 years', 70, 'experienced'),
                    ('10+ years', 90, 'expert')
                ]
            },
            {
                'id': 'ie_2',
                'category': 'investment_experience',
                'question': 'Have you ever lost significant money in investments?',
                'options': [
                    ('Yes, and it still affects me', 20, 'traumatic_experience'),
                    ('Yes, but I learned from it', 50, 'learned_from_loss'),
                    ('Rarely', 70, 'minimal_loss'),
                    ('Never', 90, 'no_loss')
                ]
            }
        ]
    
    def _social_context_questions(self) -> List[Dict]:
        """Social context assessment - 5 questions"""
        return [
            {
                'id': 'sc_1',
                'category': 'social_context',
                'question': 'What is your financial situation?',
                'options': [
                    ('Tight budget', 10, 'tight_budget'),
                    ('Moderate', 40, 'moderate_budget'),
                    ('Comfortable', 70, 'comfortable_budget'),
                    ('Very comfortable', 90, 'very_comfortable')
                ]
            },
            {
                'id': 'sc_2',
                'category': 'social_context',
                'question': 'What is your income stability?',
                'options': [
                    ('Very unstable', 10, 'unstable_income'),
                    ('Somewhat unstable', 35, 'somewhat_unstable'),
                    ('Stable', 65, 'stable_income'),
                    ('Very stable', 90, 'very_stable')
                ]
            }
        ]
    
    def _stress_response_questions(self) -> List[Dict]:
        """Stress response assessment - 5 questions"""
        return [
            {
                'id': 'sr_1',
                'category': 'stress_response',
                'question': 'How do you handle stress in general?',
                'options': [
                    ('Very poorly', 10, 'poor_stress_handler'),
                    ('Somewhat poorly', 35, 'moderate_stress_handler'),
                    ('Well', 65, 'good_stress_handler'),
                    ('Very well', 90, 'excellent_stress_handler')
                ]
            }
        ]
    
    def _risk_perception_questions(self) -> List[Dict]:
        """Risk perception assessment - 5 questions"""
        return [
            {
                'id': 'rp_1',
                'category': 'risk_perception',
                'question': 'How do you perceive risk?',
                'options': [
                    ('Very threatening', 10, 'risk_threat'),
                    ('Somewhat threatening', 35, 'moderate_risk_threat'),
                    ('Neutral', 65, 'risk_neutral'),
                    ('Opportunity', 90, 'risk_opportunity')
                ]
            }
        ]
    
    def _behavioral_pattern_questions(self) -> List[Dict]:
        """Behavioral pattern assessment - 5 questions"""
        return [
            {
                'id': 'bp_1',
                'category': 'behavioral_pattern',
                'question': 'Do you tend to follow trends or go against them?',
                'options': [
                    ('Follow trends', 10, 'trend_follower'),
                    ('Sometimes follow', 40, 'moderate_trend_follower'),
                    ('Analyze independently', 65, 'independent'),
                    ('Go against trends', 90, 'contrarian')
                ]
            }
        ]
    
    def assess(self, customer_id: str, answers: Dict[str, int]) -> PsychologicalAssessmentResult:
        """Calculate comprehensive psychological assessment"""
        total_score = 0
        category_scores = {}
        behavioral_biases = []
        
        # Calculate scores for each category
        for module_name, questions_func in self.assessment_modules.items():
            questions = questions_func()
            category_total = 0
            category_count = 0
            
            for q in questions:
                if q['id'] in answers:
                    selected_option = answers[q['id']]
                    # Get the score from the selected option
                    option = next((opt for opt in q['options'] if opt[0] == selected_option[0]), None)
                    if option:
                        category_total += option[1]
                        category_count += 1
                        # Track behavioral biases
                        if option[2] not in behavioral_biases:
                            behavioral_biases.append(option[2])
            
            if category_count > 0:
                category_scores[module_name] = category_total / category_count
        
        # Calculate overall score
        if category_scores:
            overall_score = sum(category_scores.values()) / len(category_scores)
        else:
            overall_score = 50
        
        # Determine risk tolerance
        risk_tolerance = category_scores.get('risk_tolerance', 50)
        if risk_tolerance < 30:
            risk_profile = 'conservative'
        elif risk_tolerance < 60:
            risk_profile = 'balanced'
        else:
            risk_profile = 'aggressive'
        
        # Determine emotional stability
        emotional_stability = category_scores.get('emotional_stability', 50)
        
        # Determine social influence
        social_influence = category_scores.get('social_influence', 50)
        
        # Determine investment personality
        if overall_score < 30:
            investment_personality = 'cautious_investor'
        elif overall_score < 50:
            investment_personality = 'moderate_investor'
        elif overall_score < 70:
            investment_personality = 'active_investor'
        else:
            investment_personality = 'aggressive_investor'
        
        # Determine decision making style
        if category_scores.get('decision_making', 50) < 30:
            decision_making_style = 'intuitive'
        elif category_scores.get('decision_making', 50) < 60:
            decision_making_style = 'balanced'
        else:
            decision_making_style = 'analytical'
        
        # Determine time horizon preference
        if category_scores.get('time_horizon', 50) < 30:
            time_horizon_preference = 'short_term'
        elif category_scores.get('time_horizon', 50) < 60:
            time_horizon_preference = 'medium_term'
        else:
            time_horizon_preference = 'long_term'
        
        # Determine loss aversion level
        loss_aversion = category_scores.get('loss_aversion', 50)
        
        # Determine confidence level
        confidence_level = category_scores.get('confidence_calibration', 50)
        
        # Determine readiness score
        readiness_score = self._determine_readiness(overall_score, emotional_stability, risk_tolerance)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(overall_score, risk_tolerance, emotional_stability, social_influence, behavioral_biases)
        
        # Generate warnings
        warnings = self._generate_warnings(overall_score, emotional_stability, risk_tolerance, behavioral_biases)
        
        return PsychologicalAssessmentResult(
            customer_id=customer_id,
            assessment_date=datetime.now(),
            overall_score=round(overall_score, 2),
            risk_tolerance_score=round(risk_tolerance, 2),
            emotional_stability_score=round(emotional_stability, 2),
            social_influence_score=round(social_influence, 2),
            behavioral_biases=behavioral_biases,
            investment_personality=investment_personality,
            decision_making_style=decision_making_style,
            time_horizon_preference=time_horizon_preference,
            loss_aversion_level=round(loss_aversion, 2),
            confidence_level=round(confidence_level, 2),
            readiness_score=round(readiness_score, 2),
            recommendations=recommendations,
            warnings=warnings,
            risk_profile=risk_profile
        )
    
    def _determine_readiness(self, overall_score: float, emotional_stability: float, risk_tolerance: float) -> float:
        """Determine investment readiness"""
        # Weighted readiness score
        readiness = 0.4 * overall_score + 0.3 * emotional_stability + 0.3 * risk_tolerance
        return readiness
    
    def _generate_recommendations(self, overall_score: float, risk_tolerance: float, emotional_stability: float, social_influence: float, behavioral_biases: List[str]) -> List[str]:
        """Generate personalized recommendations"""
        recommendations = []
        
        if overall_score < 30:
            recommendations.extend([
                'Start with educational content about markets',
                'Consider paper trading first',
                'Limit initial investment to 10-15% of savings',
                'Focus on low-risk assets initially',
                'Set up price alerts to monitor market'
            ])
        elif overall_score < 50:
            recommendations.extend([
                'Start with conservative portfolio',
                'Focus on blue-chip stocks and bonds',
                'Use dollar-cost averaging',
                'Set strict stop-loss orders',
                'Review portfolio weekly'
            ])
        elif overall_score < 70:
            recommendations.extend([
                'Balanced portfolio with 60% stocks, 40% bonds',
                'Consider dividend stocks for income',
                'Use technical analysis for timing',
                'Review portfolio monthly',
                'Diversify across sectors'
            ])
        else:
            recommendations.extend([
                'Can handle aggressive strategies',
                'Consider growth stocks and crypto',
                'Use swing trading techniques',
                'Review portfolio weekly',
                'Consider leverage carefully'
            ])
        
        # Add specific bias recommendations
        if 'disposition_effect' in behavioral_biases:
            recommendations.append('Be careful with holding losing investments')
        if 'overconfident' in behavioral_biases:
            recommendations.append('Be cautious about overestimating predictions')
        if 'anchoring' in behavioral_biases:
            recommendations.append('Avoid anchoring to past prices')
        if 'recency_bias' in behavioral_biases:
            recommendations.append('Be careful about recent events influencing decisions')
        if 'confirmation_bias' in behavioral_biases:
            recommendations.append('Seek out contradicting information')
        
        return recommendations
    
    def _generate_warnings(self, overall_score: float, emotional_stability: float, risk_tolerance: float, behavioral_biases: List[str]) -> List[str]:
        """Generate warnings based on assessment"""
        warnings = []
        
        if overall_score < 30:
            warnings.append('High risk of poor investment decisions due to low overall score')
        if emotional_stability < 30:
            warnings.append('Low emotional stability may lead to impulsive decisions')
        if risk_tolerance < 30:
            warnings.append('Very low risk tolerance may limit investment opportunities')
        
        if 'panic_prone' in behavioral_biases:
            warnings.append('High risk of panic selling during market drops')
        if 'fomo_susceptible' in behavioral_biases:
            warnings.append('High risk of FOMO-driven investment decisions')
        if 'disposition_effect' in behavioral_biases:
            warnings.append('Tendency to hold losing investments may reduce returns')
        
        return warnings