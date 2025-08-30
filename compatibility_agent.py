from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from typing import List, Dict, Any, Optional
import json
from datetime import datetime

from models import PCBuild, UserRequirements, CompatibilityCheck, AgentState
from compatibility_rules import CompatibilityRules
from config import Config

class CompatibilityAgent:
    def __init__(self):
        self.llm = ChatOpenAI(
            model=Config.OPENAI_MODEL,
            temperature=Config.TEMPERATURE,
            api_key=Config.OPENAI_API_KEY
        )
        self.rules = CompatibilityRules()
    
    def verify_build_compatibility(self, build: PCBuild, requirements: UserRequirements) -> CompatibilityCheck:
        """Perform comprehensive compatibility check on a PC build"""
        
        # First, run rule-based compatibility checks
        rule_based_check = self.rules.perform_full_compatibility_check(build)
        
        # Then, enhance with LLM-based analysis
        llm_analysis = self._get_llm_compatibility_analysis(build, requirements)
        
        # Combine results
        combined_check = self._combine_compatibility_results(rule_based_check, llm_analysis)
        
        # Add performance analysis
        performance_analysis = self._analyze_performance(build, requirements)
        combined_check.suggestions.extend(performance_analysis)
        
        return combined_check
    
    def _get_llm_compatibility_analysis(self, build: PCBuild, requirements: UserRequirements) -> Dict[str, Any]:
        """Use LLM to perform advanced compatibility analysis"""
        
        build_summary = self._create_build_summary(build)
        
        prompt_template = PromptTemplate(
            input_variables=["build_summary", "budget", "use_case", "performance_target"],
            template="""
            You are a PC building expert. Analyze the following PC build for compatibility issues, performance bottlenecks, and optimization opportunities.
            
            Build Configuration:
            {build_summary}
            
            Requirements:
            - Budget: ${budget}
            - Use Case: {use_case}
            - Performance Target: {performance_target}
            
            Please analyze and provide:
            
            1. COMPATIBILITY ISSUES: Any hardware compatibility problems not obvious from specifications
            2. PERFORMANCE BOTTLENECKS: CPU-GPU pairing, RAM speed vs CPU, storage bottlenecks
            3. POWER EFFICIENCY: PSU efficiency and power draw analysis
            4. THERMAL CONSIDERATIONS: Cooling adequacy for the components
            5. FUTURE UPGRADE PATH: Upgrade potential and limitations
            6. VALUE OPTIMIZATION: Better price/performance alternatives
            7. USE CASE SUITABILITY: How well the build matches the intended use case
            
            Return your analysis as JSON with the following structure:
            {{
                "issues": ["critical compatibility issues"],
                "warnings": ["performance bottlenecks or concerns"],
                "suggestions": ["optimization recommendations"],
                "performance_score": "1-10 rating for the use case",
                "bottleneck_analysis": "detailed bottleneck assessment",
                "thermal_assessment": "cooling adequacy analysis",
                "upgrade_path": "future upgrade recommendations"
            }}
            
            Focus on practical, actionable insights.
            """
        )
        
        prompt = prompt_template.format(
            build_summary=build_summary,
            budget=requirements.budget,
            use_case=requirements.use_case,
            performance_target=requirements.performance_target
        )
        
        response = self.llm.invoke(prompt)
        
        try:
            # Extract JSON from response
            json_start = response.content.find('{')
            json_end = response.content.rfind('}') + 1
            
            if json_start != -1 and json_end != 0:
                json_str = response.content[json_start:json_end]
                return json.loads(json_str)
            else:
                return {"issues": [], "warnings": [], "suggestions": []}
        
        except json.JSONDecodeError:
            print("Error parsing LLM compatibility analysis")
            return {"issues": [], "warnings": [], "suggestions": []}
    
    def _create_build_summary(self, build: PCBuild) -> str:
        """Create a human-readable build summary"""
        summary_parts = []
        
        if build.cpu:
            summary_parts.append(f"CPU: {build.cpu.name} ({build.cpu.cores}C/{build.cpu.threads}T, {build.cpu.tdp}W)")
        
        if build.gpu:
            summary_parts.append(f"GPU: {build.gpu.name} ({build.gpu.memory}GB, {build.gpu.power_consumption}W)")
        
        if build.motherboard:
            summary_parts.append(f"Motherboard: {build.motherboard.name} ({build.motherboard.socket}, {build.motherboard.form_factor})")
        
        if build.ram:
            summary_parts.append(f"RAM: {build.ram.name} ({build.ram.capacity}GB {build.ram.memory_type}-{build.ram.speed})")
        
        if build.storage:
            storage_summary = ", ".join([f"{s.name} ({s.capacity}GB {s.storage_type})" for s in build.storage])
            summary_parts.append(f"Storage: {storage_summary}")
        
        if build.psu:
            summary_parts.append(f"PSU: {build.psu.name} ({build.psu.wattage}W {build.psu.efficiency})")
        
        if build.case:
            summary_parts.append(f"Case: {build.case.name} ({build.case.form_factor})")
        
        if build.cooling:
            summary_parts.append(f"Cooling: {build.cooling.name} ({build.cooling.cooling_type})")
        
        summary_parts.append(f"Estimated Power: {build.estimated_power_consumption}W")
        summary_parts.append(f"Total Cost: ${build.total_cost:.2f}")
        
        return "\n".join(summary_parts)
    
    def _combine_compatibility_results(self, rule_check: CompatibilityCheck, llm_analysis: Dict[str, Any]) -> CompatibilityCheck:
        """Combine rule-based and LLM-based compatibility results"""
        
        # Merge issues, warnings, and suggestions
        combined_issues = rule_check.issues + llm_analysis.get("issues", [])
        combined_warnings = rule_check.warnings + llm_analysis.get("warnings", [])
        combined_suggestions = rule_check.suggestions + llm_analysis.get("suggestions", [])
        
        # Remove duplicates while preserving order
        combined_issues = list(dict.fromkeys(combined_issues))
        combined_warnings = list(dict.fromkeys(combined_warnings))
        combined_suggestions = list(dict.fromkeys(combined_suggestions))
        
        # Determine overall compatibility
        is_compatible = len(combined_issues) == 0
        
        return CompatibilityCheck(
            is_compatible=is_compatible,
            issues=combined_issues,
            warnings=combined_warnings,
            suggestions=combined_suggestions
        )
    
    def _analyze_performance(self, build: PCBuild, requirements: UserRequirements) -> List[str]:
        """Analyze build performance for the specific use case"""
        
        suggestions = []
        
        # CPU-GPU balance analysis
        if build.cpu and build.gpu:
            cpu_tier = self._get_cpu_tier(build.cpu.name)
            gpu_tier = self._get_gpu_tier(build.gpu.name)
            
            if abs(cpu_tier - gpu_tier) > 1:
                if cpu_tier > gpu_tier:
                    suggestions.append("CPU may be overpowered for this GPU - consider upgrading GPU or downgrading CPU for better balance")
                else:
                    suggestions.append("GPU may be bottlenecked by CPU - consider upgrading CPU for better performance")
        
        # RAM analysis for use case
        if build.ram:
            if requirements.use_case in ["Content Creation", "AI/ML Development"] and build.ram.capacity < 32:
                suggestions.append("Consider 32GB+ RAM for optimal performance in content creation/AI workloads")
            elif requirements.use_case == "Gaming" and build.ram.capacity < 16:
                suggestions.append("Consider 16GB+ RAM for modern gaming")
            
            # RAM speed analysis
            if build.cpu and "AMD" in build.cpu.name.upper() and build.ram.speed < 3600:
                suggestions.append("AMD CPUs benefit from faster RAM - consider DDR4-3600 or higher")
        
        # Storage recommendations
        if build.storage:
            has_nvme = any("NVMe" in s.storage_type for s in build.storage)
            if not has_nvme and requirements.use_case in ["Gaming", "Content Creation"]:
                suggestions.append("Consider adding NVMe SSD for faster loading times and better performance")
        
        # Cooling analysis
        if build.cpu and build.cooling:
            if build.cpu.tdp > 65 and build.cooling.cooling_type == "Air" and not build.cooling.height:
                suggestions.append("High TDP CPU may benefit from better cooling solution")
        
        return suggestions
    
    def _get_cpu_tier(self, cpu_name: str) -> int:
        """Estimate CPU performance tier (1-5, higher is better)"""
        cpu_upper = cpu_name.upper()
        
        # High-end CPUs
        if any(x in cpu_upper for x in ["I9", "RYZEN 9", "THREADRIPPER", "I7-13700", "I7-14700"]):
            return 5
        # Mid-high CPUs
        elif any(x in cpu_upper for x in ["I7", "RYZEN 7"]):
            return 4
        # Mid-range CPUs
        elif any(x in cpu_upper for x in ["I5", "RYZEN 5"]):
            return 3
        # Entry-level CPUs
        elif any(x in cpu_upper for x in ["I3", "RYZEN 3"]):
            return 2
        else:
            return 1
    
    def _get_gpu_tier(self, gpu_name: str) -> int:
        """Estimate GPU performance tier (1-5, higher is better)"""
        gpu_upper = gpu_name.upper()
        
        # High-end GPUs
        if any(x in gpu_upper for x in ["RTX 4090", "RTX 4080", "RX 7900", "RTX 3090"]):
            return 5
        # Mid-high GPUs
        elif any(x in gpu_upper for x in ["RTX 4070", "RTX 3080", "RX 6800", "RX 7800"]):
            return 4
        # Mid-range GPUs
        elif any(x in gpu_upper for x in ["RTX 4060", "RTX 3070", "RX 6600", "RX 7600"]):
            return 3
        # Entry-level GPUs
        elif any(x in gpu_upper for x in ["RTX 3060", "RTX 4050", "RX 6500"]):
            return 2
        else:
            return 1
    
    def suggest_component_alternatives(self, build: PCBuild, requirements: UserRequirements, compatibility_issues: List[str]) -> Dict[str, List[str]]:
        """Suggest alternative components to resolve compatibility issues"""
        
        prompt_template = PromptTemplate(
            input_variables=["build_summary", "compatibility_issues", "budget", "use_case"],
            template="""
            You are a PC building expert. The following PC build has compatibility issues that need to be resolved:
            
            Current Build:
            {build_summary}
            
            Compatibility Issues:
            {compatibility_issues}
            
            Requirements:
            - Budget: ${budget}
            - Use Case: {use_case}
            
            Suggest specific alternative components to resolve these issues while staying within budget and maintaining performance for the use case.
            
            Return suggestions as JSON:
            {{
                "cpu_alternatives": ["alternative CPU models"],
                "gpu_alternatives": ["alternative GPU models"],
                "motherboard_alternatives": ["alternative motherboard models"],
                "ram_alternatives": ["alternative RAM kits"],
                "psu_alternatives": ["alternative PSU models"],
                "case_alternatives": ["alternative case models"],
                "cooling_alternatives": ["alternative cooling solutions"]
            }}
            
            Only include categories that need alternatives based on the compatibility issues.
            """
        )
        
        build_summary = self._create_build_summary(build)
        issues_text = "\n".join([f"- {issue}" for issue in compatibility_issues])
        
        prompt = prompt_template.format(
            build_summary=build_summary,
            compatibility_issues=issues_text,
            budget=requirements.budget,
            use_case=requirements.use_case
        )
        
        response = self.llm.invoke(prompt)
        
        try:
            json_start = response.content.find('{')
            json_end = response.content.rfind('}') + 1
            
            if json_start != -1 and json_end != 0:
                json_str = response.content[json_start:json_end]
                return json.loads(json_str)
            else:
                return {}
        
        except json.JSONDecodeError:
            print("Error parsing component alternatives")
            return {}
    
    def calculate_build_score(self, build: PCBuild, requirements: UserRequirements, compatibility_check: CompatibilityCheck) -> float:
        """Calculate an overall build score (0-10)"""
        
        score = 10.0
        
        # Deduct for compatibility issues
        score -= len(compatibility_check.issues) * 2.0
        score -= len(compatibility_check.warnings) * 0.5
        
        # Budget efficiency score
        if build.total_cost > 0:
            budget_efficiency = requirements.budget / build.total_cost
            if budget_efficiency < 0.9:  # Under budget is good
                score += (1.0 - budget_efficiency) * 2
            elif budget_efficiency > 1.1:  # Over budget is bad
                score -= (budget_efficiency - 1.0) * 3
        
        # Component balance score (placeholder - could be enhanced with more sophisticated analysis)
        if build.cpu and build.gpu:
            cpu_tier = self._get_cpu_tier(build.cpu.name)
            gpu_tier = self._get_gpu_tier(build.gpu.name)
            balance_score = 2.0 - abs(cpu_tier - gpu_tier) * 0.5
            score += max(0, balance_score)
        
        return max(0.0, min(10.0, score))