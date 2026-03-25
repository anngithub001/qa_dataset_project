"""
Coverage Evaluator - Evaluates coverage quality and provides recommendations.
Determines if coverage is good, fair, or poor based on thresholds.
"""

from typing import Dict, List, Optional


class CoverageEvaluator:
    """Evaluate coverage quality and provide recommendations."""
    
    def __init__(
        self,
        good_threshold: float = 80.0,
        fair_threshold: float = 60.0,
        min_questions_per_topic: float = 1.5
    ):
        """
        Initialize Coverage Evaluator.
        
        Args:
            good_threshold: Coverage percentage for "good" status (default: 80%)
            fair_threshold: Coverage percentage for "fair" status (default: 60%)
            min_questions_per_topic: Minimum questions per topic for good coverage (default: 1.5)
        """
        self.good_threshold = good_threshold
        self.fair_threshold = fair_threshold
        self.min_questions_per_topic = min_questions_per_topic
    
    def evaluate_coverage(
        self,
        coverage_result: Dict,
        target_total: Optional[int] = None
    ) -> Dict:
        """
        Evaluate coverage quality and provide recommendations.
        
        Args:
            coverage_result: Result from CoverageAnalyzer.analyze_coverage()
            target_total: Target total questions (if specified)
            
        Returns:
            Dictionary with evaluation:
            {
                "coverage_status": "good",  // good, fair, poor
                "coverage_percentage": 75.0,
                "meets_threshold": true,
                "threshold": 70.0,
                "warnings": [
                    "16 topics have no questions",
                    "Average questions per topic is 0.5 (recommended: 1.5+)"
                ],
                "recommendations": [
                    "Generate more questions to cover missing topics",
                    "Consider increasing target_total to 40-60 questions"
                ],
                "quality_score": 0.75  // 0.0-1.0
            }
        """
        coverage_percentage = coverage_result.get("coverage_percentage", 0.0)
        topics_identified = coverage_result.get("topics_identified", 0)
        topics_covered = coverage_result.get("topics_covered", 0)
        missing_topics = coverage_result.get("missing_topics", [])
        avg_questions_per_topic = coverage_result.get("avg_questions_per_topic", 0.0)
        total_questions = coverage_result.get("total_questions", 0)
        
        # Determine coverage status
        if coverage_percentage >= self.good_threshold:
            status = "good"
            threshold_met = True
            threshold = self.good_threshold
        elif coverage_percentage >= self.fair_threshold:
            status = "fair"
            threshold_met = False
            threshold = self.good_threshold
        else:
            status = "poor"
            threshold_met = False
            threshold = self.good_threshold
        
        # Generate warnings
        warnings = []
        
        # Warning 1: Low coverage percentage
        if coverage_percentage < self.good_threshold:
            warnings.append(
                f"Coverage is {coverage_percentage:.1f}% (below recommended {self.good_threshold}%)"
            )
        
        # Warning 2: Missing topics
        if missing_topics:
            warnings.append(
                f"{len(missing_topics)} topics have no questions ({len(missing_topics)}/{topics_identified} topics uncovered)"
            )
        
        # Warning 3: Low questions per topic
        if avg_questions_per_topic < self.min_questions_per_topic:
            warnings.append(
                f"Average questions per topic is {avg_questions_per_topic:.1f} (recommended: {self.min_questions_per_topic}+)"
            )
        
        # Warning 4: Too many topics for questions generated
        if topics_identified > 0 and total_questions > 0:
            questions_needed = topics_identified * self.min_questions_per_topic
            if total_questions < questions_needed:
                warnings.append(
                    f"Need at least {int(questions_needed)} questions for {topics_identified} topics, but only {total_questions} generated"
                )
        
        # Generate recommendations
        recommendations = []
        
        # Recommendation 1: Generate more questions
        if coverage_percentage < self.good_threshold or avg_questions_per_topic < self.min_questions_per_topic:
            if target_total:
                recommended_total = max(
                    target_total * 2,  # At least double current
                    int(topics_identified * self.min_questions_per_topic)  # Or based on topics
                )
                recommendations.append(
                    f"Increase target_total to {recommended_total} questions for better coverage"
                )
            else:
                recommended_total = int(topics_identified * self.min_questions_per_topic)
                recommendations.append(
                    f"Set target_total to {recommended_total} questions for better coverage"
                )
        
        # Recommendation 2: Focus on missing topics
        if missing_topics:
            if len(missing_topics) <= 5:
                recommendations.append(
                    f"Generate questions for missing topics: {', '.join(missing_topics[:5])}"
                )
            else:
                recommendations.append(
                    f"Generate questions for {len(missing_topics)} missing topics (e.g., {', '.join(missing_topics[:3])}...)"
                )
        
        # Recommendation 3: Coverage is good
        if status == "good" and avg_questions_per_topic >= self.min_questions_per_topic:
            recommendations.append("Coverage is good! All major topics are covered.")
        
        # Calculate quality score (0.0-1.0)
        quality_score = self._calculate_quality_score(
            coverage_percentage,
            avg_questions_per_topic,
            len(missing_topics),
            topics_identified
        )
        
        return {
            "coverage_status": status,
            "coverage_percentage": round(coverage_percentage, 2),
            "meets_threshold": threshold_met,
            "threshold": threshold,
            "warnings": warnings,
            "recommendations": recommendations,
            "quality_score": round(quality_score, 3)
        }
    
    def _calculate_quality_score(
        self,
        coverage_percentage: float,
        avg_questions_per_topic: float,
        missing_topics_count: int,
        total_topics: int
    ) -> float:
        """
        Calculate overall quality score (0.0-1.0).
        
        Args:
            coverage_percentage: Coverage percentage
            avg_questions_per_topic: Average questions per topic
            missing_topics_count: Number of missing topics
            total_topics: Total topics identified
            
        Returns:
            Quality score between 0.0 and 1.0
        """
        score = 0.0
        
        # Coverage percentage component (40%)
        if coverage_percentage >= self.good_threshold:
            score += 0.4
        elif coverage_percentage >= self.fair_threshold:
            score += 0.3
        elif coverage_percentage >= 40.0:
            score += 0.2
        else:
            score += 0.1
        
        # Questions per topic component (30%)
        if avg_questions_per_topic >= self.min_questions_per_topic:
            score += 0.3
        elif avg_questions_per_topic >= 1.0:
            score += 0.2
        elif avg_questions_per_topic >= 0.5:
            score += 0.1
        else:
            score += 0.0
        
        # Missing topics component (30%)
        if total_topics > 0:
            coverage_ratio = 1.0 - (missing_topics_count / total_topics)
            score += 0.3 * coverage_ratio
        else:
            score += 0.0
        
        return min(1.0, score)
