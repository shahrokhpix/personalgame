"""
موتور تحلیل هوشمند شخصیت‌شناسی
الگوریتم‌های پیشرفته برای تحلیل پاسخ‌ها و تعیین تیپ شخصیتی MBTI
"""

import math
from typing import Dict, List, Tuple
from .models import UserAnswer, PersonalityType, PersonalityResult, QuizSession
from django.db.models import Avg, Count

class MBTIAnalyzer:
    """کلاس اصلی تحلیل شخصیت MBTI"""
    
    # وزن‌های مختلف برای هر بعد شخصیتی
    DIMENSION_WEIGHTS = {
        'E': 1.0,  # Extraversion
        'I': 1.0,  # Introversion
        'S': 1.0,  # Sensing
        'N': 1.0,  # Intuition
        'T': 1.0,  # Thinking
        'F': 1.0,  # Feeling
        'J': 1.0,  # Judging
        'P': 1.0,  # Perceiving
    }
    
    # حد آستانه برای تعیین قطعیت
    CONFIDENCE_THRESHOLDS = {
        'very_high': 85,
        'high': 70,
        'medium': 55,
        'low': 40
    }
    
    def __init__(self, session: QuizSession):
        self.session = session
        self.user_answers = UserAnswer.objects.filter(session=session)
        self.trait_scores = self._initialize_scores()
    
    def _initialize_scores(self) -> Dict[str, float]:
        """مقداردهی اولیه امتیازات"""
        return {
            'E': 0.0, 'I': 0.0,
            'S': 0.0, 'N': 0.0,
            'T': 0.0, 'F': 0.0,
            'J': 0.0, 'P': 0.0
        }


# Standalone functions for backward compatibility
def calculate_personality_scores(session):
    """محاسبه امتیازات شخصیتی برای یک جلسه"""
    analyzer = MBTIAnalyzer(session)
    return analyzer.calculate_trait_scores()


def generate_recommendations(personality_type):
    """تولید پیشنهادات برای یک تیپ شخصیتی"""
    analyzer = MBTIAnalyzer(None)  # We don't need session for this
    return analyzer._generate_recommendations(personality_type)
    
    def calculate_trait_scores(self) -> Dict[str, float]:
        """محاسبه امتیازات ویژگی‌های شخصیتی"""
        total_weight = 0
        
        for user_answer in self.user_answers:
            answer = user_answer.answer
            response_time = user_answer.response_time
            
            # وزن‌دهی بر اساس زمان پاسخ
            time_weight = self._calculate_time_weight(response_time, answer.question.time_limit)
            
            # اعمال امتیازات پاسخ
            for trait, score in answer.trait_scores.items():
                if trait in self.trait_scores:
                    weighted_score = score * time_weight * self.DIMENSION_WEIGHTS.get(trait, 1.0)
                    self.trait_scores[trait] += weighted_score
                    total_weight += abs(weighted_score)
        
        # نرمال‌سازی امتیازات
        if total_weight > 0:
            for trait in self.trait_scores:
                self.trait_scores[trait] = max(0, min(100, 
                    (self.trait_scores[trait] / total_weight) * 100))
        
        return self.trait_scores
    
    def _calculate_time_weight(self, response_time: int, time_limit: int) -> float:
        """محاسبه وزن بر اساس زمان پاسخ"""
        if response_time <= 0:
            return 0.5
        
        # پاسخ‌های سریع‌تر وزن بیشتری دارند (تصمیم‌گیری غریزی)
        ratio = response_time / time_limit
        
        if ratio <= 0.3:  # پاسخ خیلی سریع
            return 1.2
        elif ratio <= 0.6:  # پاسخ متوسط
            return 1.0
        elif ratio <= 0.9:  # پاسخ کند
            return 0.8
        else:  # پاسخ خیلی کند
            return 0.6
    
    def determine_personality_type(self) -> Tuple[str, float]:
        """تعیین تیپ شخصیتی و درصد اطمینان"""
        scores = self.calculate_trait_scores()
        
        # تعیین هر بعد شخصیتی
        dimensions = []
        confidence_scores = []
        
        # E vs I
        e_score = scores['E']
        i_score = scores['I']
        if e_score > i_score:
            dimensions.append('E')
            confidence_scores.append(e_score / (e_score + i_score) * 100 if (e_score + i_score) > 0 else 50)
        else:
            dimensions.append('I')
            confidence_scores.append(i_score / (e_score + i_score) * 100 if (e_score + i_score) > 0 else 50)
        
        # S vs N
        s_score = scores['S']
        n_score = scores['N']
        if s_score > n_score:
            dimensions.append('S')
            confidence_scores.append(s_score / (s_score + n_score) * 100 if (s_score + n_score) > 0 else 50)
        else:
            dimensions.append('N')
            confidence_scores.append(n_score / (s_score + n_score) * 100 if (s_score + n_score) > 0 else 50)
        
        # T vs F
        t_score = scores['T']
        f_score = scores['F']
        if t_score > f_score:
            dimensions.append('T')
            confidence_scores.append(t_score / (t_score + f_score) * 100 if (t_score + f_score) > 0 else 50)
        else:
            dimensions.append('F')
            confidence_scores.append(f_score / (t_score + f_score) * 100 if (t_score + f_score) > 0 else 50)
        
        # J vs P
        j_score = scores['J']
        p_score = scores['P']
        if j_score > p_score:
            dimensions.append('J')
            confidence_scores.append(j_score / (j_score + p_score) * 100 if (j_score + p_score) > 0 else 50)
        else:
            dimensions.append('P')
            confidence_scores.append(p_score / (j_score + p_score) * 100 if (j_score + p_score) > 0 else 50)
        
        personality_type = ''.join(dimensions)
        overall_confidence = sum(confidence_scores) / len(confidence_scores)
        
        return personality_type, overall_confidence
    
    def generate_detailed_analysis(self) -> Dict:
        """تولید تحلیل تفصیلی شخصیت"""
        scores = self.calculate_trait_scores()
        personality_type, confidence = self.determine_personality_type()
        
        analysis = {
            'personality_type': personality_type,
            'confidence_level': self._get_confidence_level(confidence),
            'trait_breakdown': {
                'extraversion_vs_introversion': {
                    'extraversion': scores['E'],
                    'introversion': scores['I'],
                    'dominant': 'E' if scores['E'] > scores['I'] else 'I',
                    'strength': abs(scores['E'] - scores['I'])
                },
                'sensing_vs_intuition': {
                    'sensing': scores['S'],
                    'intuition': scores['N'],
                    'dominant': 'S' if scores['S'] > scores['N'] else 'N',
                    'strength': abs(scores['S'] - scores['N'])
                },
                'thinking_vs_feeling': {
                    'thinking': scores['T'],
                    'feeling': scores['F'],
                    'dominant': 'T' if scores['T'] > scores['F'] else 'F',
                    'strength': abs(scores['T'] - scores['F'])
                },
                'judging_vs_perceiving': {
                    'judging': scores['J'],
                    'perceiving': scores['P'],
                    'dominant': 'J' if scores['J'] > scores['P'] else 'P',
                    'strength': abs(scores['J'] - scores['P'])
                }
            },
            'response_patterns': self._analyze_response_patterns(),
            'recommendations': self._generate_recommendations(personality_type),
            'compatibility': self._calculate_compatibility(personality_type)
        }
        
        return analysis
    
    def _get_confidence_level(self, confidence: float) -> str:
        """تعیین سطح اطمینان"""
        if confidence >= self.CONFIDENCE_THRESHOLDS['very_high']:
            return 'خیلی بالا'
        elif confidence >= self.CONFIDENCE_THRESHOLDS['high']:
            return 'بالا'
        elif confidence >= self.CONFIDENCE_THRESHOLDS['medium']:
            return 'متوسط'
        else:
            return 'پایین'
    
    def _analyze_response_patterns(self) -> Dict:
        """تحلیل الگوهای پاسخ‌دهی"""
        response_times = [ua.response_time for ua in self.user_answers]
        
        return {
            'average_response_time': sum(response_times) / len(response_times) if response_times else 0,
            'fastest_response': min(response_times) if response_times else 0,
            'slowest_response': max(response_times) if response_times else 0,
            'consistency_score': self._calculate_consistency(),
            'decision_speed': 'سریع' if sum(response_times) / len(response_times) < 15 else 'متوسط' if sum(response_times) / len(response_times) < 25 else 'کند'
        }
    
    def _calculate_consistency(self) -> float:
        """محاسبه میزان ثبات در پاسخ‌ها"""
        if len(self.user_answers) < 2:
            return 100.0
        
        response_times = [ua.response_time for ua in self.user_answers]
        mean_time = sum(response_times) / len(response_times)
        variance = sum((t - mean_time) ** 2 for t in response_times) / len(response_times)
        std_dev = math.sqrt(variance)
        
        # محاسبه ضریب تغییرات
        cv = (std_dev / mean_time) * 100 if mean_time > 0 else 0
        
        # تبدیل به امتیاز ثبات (کمتر بودن CV نشان‌دهنده ثبات بیشتر است)
        consistency = max(0, 100 - cv)
        return min(100, consistency)
    
    def _generate_recommendations(self, personality_type: str) -> Dict:
        """تولید توصیه‌های شخصی‌سازی شده"""
        recommendations = {
            'career_paths': [],
            'learning_style': '',
            'communication_tips': [],
            'stress_management': [],
            'growth_areas': []
        }
        
        # توصیه‌های بر اساس تیپ شخصیتی
        type_recommendations = {
            'INTJ': {
                'career_paths': ['مهندسی', 'تحقیق و توسعه', 'مدیریت استراتژیک', 'معماری'],
                'learning_style': 'یادگیری مستقل و تحلیلی',
                'communication_tips': ['ارائه اطلاعات منطقی', 'احترام به زمان', 'ارتباط مستقیم'],
                'stress_management': ['برنامه‌ریزی دقیق', 'زمان شخصی', 'تمرکز بر اهداف بلندمدت'],
                'growth_areas': ['مهارت‌های اجتماعی', 'انعطاف‌پذیری', 'ابراز احساسات']
            },
            'ENFP': {
                'career_paths': ['روانشناسی', 'بازاریابی خلاق', 'آموزش', 'مشاوره'],
                'learning_style': 'یادگیری تعاملی و خلاق',
                'communication_tips': ['گفتگوی باز', 'حمایت از ایده‌ها', 'فضای دوستانه'],
                'stress_management': ['تنوع در فعالیت‌ها', 'حمایت اجتماعی', 'بیان خلاقیت'],
                'growth_areas': ['تمرکز و پیگیری', 'مدیریت زمان', 'تصمیم‌گیری منطقی']
            }
            # سایر تیپ‌ها...
        }
        
        if personality_type in type_recommendations:
            recommendations = type_recommendations[personality_type]
        
        return recommendations
    
    def _calculate_compatibility(self, personality_type: str) -> Dict:
        """محاسبه سازگاری با سایر تیپ‌های شخصیتی"""
        # ماتریس سازگاری MBTI
        compatibility_matrix = {
            'INTJ': {'ENFP': 95, 'ENTP': 90, 'INFJ': 85, 'INTJ': 80},
            'ENFP': {'INTJ': 95, 'INFJ': 90, 'ENFP': 85, 'ENTP': 80},
            # سایر تیپ‌ها...
        }
        
        return compatibility_matrix.get(personality_type, {})

class ResultGenerator:
    """کلاس تولید و ذخیره نتایج"""
    
    def __init__(self, session: QuizSession):
        self.session = session
        self.analyzer = MBTIAnalyzer(session)
    
    def generate_result(self) -> PersonalityResult:
        """تولید و ذخیره نتیجه نهایی"""
        # تحلیل شخصیت
        personality_type_code, confidence = self.analyzer.determine_personality_type()
        detailed_analysis = self.analyzer.generate_detailed_analysis()
        scores = self.analyzer.calculate_trait_scores()
        
        # یافتن تیپ شخصیتی
        try:
            personality_type = PersonalityType.objects.get(type_code=personality_type_code)
        except PersonalityType.DoesNotExist:
            # اگر تیپ وجود نداشت، تیپ پیش‌فرض ایجاد کن
            personality_type = PersonalityType.objects.create(
                type_code=personality_type_code,
                type_name=f'تیپ {personality_type_code}',
                description='توضیحات در حال تکمیل...',
                strengths='در حال تکمیل...',
                weaknesses='در حال تکمیل...',
                career_suggestions='در حال تکمیل...'
            )
        
        # ایجاد نتیجه
        result = PersonalityResult.objects.create(
            user=self.session.user,
            session=self.session,
            personality_type=personality_type,
            extraversion_score=scores['E'],
            introversion_score=scores['I'],
            sensing_score=scores['S'],
            intuition_score=scores['N'],
            thinking_score=scores['T'],
            feeling_score=scores['F'],
            judging_score=scores['J'],
            perceiving_score=scores['P'],
            confidence_percentage=confidence,
            detailed_analysis=detailed_analysis
        )
        
        # به‌روزرسانی وضعیت جلسه
        self.session.status = 'completed'
        self.session.save()
        
        return result

class QuizAnalytics:
    """کلاس تحلیل آماری آزمون‌ها"""
    
    @staticmethod
    def get_overall_statistics() -> Dict:
        """آمار کلی آزمون‌ها"""
        total_sessions = QuizSession.objects.count()
        completed_sessions = QuizSession.objects.filter(status='completed').count()
        
        completion_rate = (completed_sessions / total_sessions * 100) if total_sessions > 0 else 0
        
        # محاسبه میانگین زمان
        avg_time = QuizSession.objects.filter(
            status='completed'
        ).aggregate(Avg('total_time_spent'))['total_time_spent__avg'] or 0
        
        # محاسبه توزیع تیپ‌های شخصیتی
        personality_distribution = PersonalityResult.objects.values(
            'personality_type__type_code'
        ).annotate(count=Count('id')).order_by('-count')
        
        most_common_type = personality_distribution[0]['personality_type__type_code'] if personality_distribution else 'نامشخص'
        
        return {
            'total_sessions': total_sessions,
            'completed_sessions': completed_sessions,
            'completion_rate': completion_rate,
            'average_time': avg_time,
            'most_common_type': most_common_type,
            'personality_distribution': {item['personality_type__type_code']: item['count'] for item in personality_distribution}
        }
    
    @staticmethod
    def get_question_analytics(question_id: str) -> Dict:
        """آمار مربوط به یک سوال خاص"""
        user_answers = UserAnswer.objects.filter(question_id=question_id)
        
        total_answers = user_answers.count()
        avg_response_time = user_answers.aggregate(
            Avg('response_time')
        )['response_time__avg'] or 0
        
        # توزیع پاسخ‌ها
        answer_distribution = user_answers.values(
            'answer__answer_text'
        ).annotate(count=Count('id')).order_by('-count')
        
        return {
            'total_answers': total_answers,
            'average_response_time': avg_response_time,
            'answer_distribution': {item['answer__answer_text']: item['count'] for item in answer_distribution}
        }