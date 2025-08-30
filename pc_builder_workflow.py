from typing import Dict, List, TypedDict, Annotated
import operator
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode
from langchain_core.messages import BaseMessage

from models import (
    UserRequirements, PCBuild, ComponentType, AgentState, 
    PCComponent, CompatibilityCheck
)
from search_agent import ComponentSearchAgent
from compatibility_agent import CompatibilityAgent
from config import Config

class PCBuilderState(TypedDict):
    """State for the PC Builder workflow"""
    user_requirements: UserRequirements
    current_build: PCBuild
    search_results: Dict[str, List[PCComponent]]
    compatibility_check: CompatibilityCheck
    iteration_count: int
    max_iterations: int
    status: str
    messages: Annotated[List[str], operator.add]
    current_component_type: str
    component_search_order: List[ComponentType]
    needs_alternative: bool

class PCBuilderWorkflow:
    def __init__(self):
        self.search_agent = ComponentSearchAgent()
        self.compatibility_agent = CompatibilityAgent()
        
        # Define component search order (most critical first)
        self.default_search_order = [
            ComponentType.CPU,
            ComponentType.MOTHERBOARD,
            ComponentType.RAM,
            ComponentType.GPU,
            ComponentType.STORAGE,
            ComponentType.PSU,
            ComponentType.CASE,
            ComponentType.COOLING
        ]
        
        # Build the workflow graph
        self.workflow = self._build_workflow()
    
    def _build_workflow(self) -> StateGraph:
        """Build the LangGraph workflow"""
        
        workflow = StateGraph(PCBuilderState)
        
        # Add nodes
        workflow.add_node("initialize_build", self._initialize_build)
        workflow.add_node("search_component", self._search_component)
        workflow.add_node("add_component_to_build", self._add_component_to_build)
        workflow.add_node("check_compatibility", self._check_compatibility)
        workflow.add_node("handle_incompatibility", self._handle_incompatibility)
        workflow.add_node("finalize_build", self._finalize_build)
        
        # Add edges
        workflow.add_edge(START, "initialize_build")
        workflow.add_edge("initialize_build", "search_component")
        workflow.add_edge("search_component", "add_component_to_build")
        workflow.add_edge("add_component_to_build", "check_compatibility")
        
        # Conditional edges
        workflow.add_conditional_edges(
            "check_compatibility",
            self._should_handle_incompatibility,
            {
                "incompatible": "handle_incompatibility",
                "compatible": "search_component",
                "complete": "finalize_build"
            }
        )
        
        workflow.add_conditional_edges(
            "handle_incompatibility",
            self._after_incompatibility_handling,
            {
                "retry": "search_component",
                "complete": "finalize_build"
            }
        )
        
        workflow.add_edge("finalize_build", END)
        
        return workflow.compile()
    
    def _initialize_build(self, state: PCBuilderState) -> Dict:
        """Initialize the PC build process"""
        
        # Filter component search order based on user requirements
        search_order = self.default_search_order.copy()
        
        # Adjust order based on use case
        if state["user_requirements"].use_case == "Gaming":
            # Prioritize GPU for gaming
            search_order.remove(ComponentType.GPU)
            search_order.insert(1, ComponentType.GPU)
        elif state["user_requirements"].use_case == "Content Creation":
            # Prioritize CPU and RAM for content creation
            search_order.remove(ComponentType.RAM)
            search_order.insert(1, ComponentType.RAM)
        
        return {
            "current_build": PCBuild(),
            "search_results": {},
            "iteration_count": 0,
            "max_iterations": Config.MAX_ITERATIONS,
            "status": "searching",
            "messages": ["Initializing PC build process..."],
            "component_search_order": search_order,
            "current_component_type": search_order[0].value,
            "needs_alternative": False
        }
    
    def _search_component(self, state: PCBuilderState) -> Dict:
        """Search for the current component type"""
        
        # Get current component type
        component_search_order = state["component_search_order"]
        iteration = state["iteration_count"]
        
        # Check if we've searched all components
        if iteration >= len(component_search_order):
            return {
                "status": "search_complete",
                "messages": ["All components searched."],
                "iteration_count": iteration
            }
        
        current_component_type = component_search_order[iteration]
        
        # Search for components
        try:
            components = self.search_agent.search_components(
                current_component_type, 
                state["user_requirements"]
            )
            
            # Store search results
            search_results = state["search_results"].copy()
            search_results[current_component_type.value] = components
            
            message = f"Found {len(components)} {current_component_type.value} options."
            
            return {
                "search_results": search_results,
                "current_component_type": current_component_type.value,
                "messages": [message],
                "iteration_count": iteration + 1  # Increment iteration count
            }
            
        except Exception as e:
            return {
                "messages": [f"Error searching for {current_component_type.value}: {str(e)}"],
                "iteration_count": iteration + 1  # Still increment on error
            }
    
    def _add_component_to_build(self, state: PCBuilderState) -> Dict:
        """Add the best component to the current build"""
        
        current_type = state["current_component_type"]
        search_results = state["search_results"]
        current_build = state["current_build"]
        
        if current_type not in search_results or not search_results[current_type]:
            return {
                "messages": [f"No {current_type} components found to add."]
            }
        
        # Select best component (first in list, already sorted by search agent)
        best_component = search_results[current_type][0]
        
        # Add component to build
        updated_build = PCBuild(**current_build.dict())
        
        if current_type == ComponentType.CPU.value:
            updated_build.cpu = best_component
        elif current_type == ComponentType.GPU.value:
            updated_build.gpu = best_component
        elif current_type == ComponentType.MOTHERBOARD.value:
            updated_build.motherboard = best_component
        elif current_type == ComponentType.RAM.value:
            updated_build.ram = best_component
        elif current_type == ComponentType.STORAGE.value:
            updated_build.storage.append(best_component)
        elif current_type == ComponentType.PSU.value:
            updated_build.psu = best_component
        elif current_type == ComponentType.CASE.value:
            updated_build.case = best_component
        elif current_type == ComponentType.COOLING.value:
            updated_build.cooling = best_component
        
        # Update total cost
        updated_build.total_cost = self._calculate_total_cost(updated_build)
        
        return {
            "current_build": updated_build,
            "messages": [f"Added {best_component.name} to build."]
        }
    
    def _check_compatibility(self, state: PCBuilderState) -> Dict:
        """Check build compatibility"""
        
        try:
            compatibility_check = self.compatibility_agent.verify_build_compatibility(
                state["current_build"], 
                state["user_requirements"]
            )
            
            return {
                "compatibility_check": compatibility_check,
                "messages": [f"Compatibility check: {'✅ Compatible' if compatibility_check.is_compatible else '❌ Issues found'}"]
            }
            
        except Exception as e:
            return {
                "messages": [f"Error checking compatibility: {str(e)}"],
                "compatibility_check": CompatibilityCheck(is_compatible=True, issues=[], warnings=[], suggestions=[])
            }
    
    def _handle_incompatibility(self, state: PCBuilderState) -> Dict:
        """Handle compatibility issues"""
        
        compatibility_check = state["compatibility_check"]
        current_build = state["current_build"]
        
        # Log issues
        messages = []
        for issue in compatibility_check.issues:
            messages.append(f"❌ Issue: {issue}")
        
        # Try to find alternative components
        alternatives = self.compatibility_agent.suggest_component_alternatives(
            current_build, 
            state["user_requirements"], 
            compatibility_check.issues
        )
        
        if alternatives:
            messages.append("🔍 Searching for alternative components...")
            return {
                "needs_alternative": True,
                "messages": messages
            }
        else:
            messages.append("⚠️ No alternatives found, proceeding with current build.")
            return {
                "needs_alternative": False,
                "messages": messages
            }
    
    def _finalize_build(self, state: PCBuilderState) -> Dict:
        """Finalize the PC build"""
        
        current_build = state["current_build"]
        compatibility_check = state["compatibility_check"]
        
        # Calculate final build score
        build_score = self.compatibility_agent.calculate_build_score(
            current_build, 
            state["user_requirements"], 
            compatibility_check
        )
        
        messages = [
            "🎉 PC build completed!",
            f"💰 Total cost: ${current_build.total_cost:.2f}",
            f"⚡ Estimated power: {current_build.estimated_power_consumption}W",
            f"⭐ Build score: {build_score:.1f}/10"
        ]
        
        # Add warnings and suggestions
        if compatibility_check.warnings:
            messages.append("⚠️ Warnings:")
            messages.extend([f"  - {warning}" for warning in compatibility_check.warnings])
        
        if compatibility_check.suggestions:
            messages.append("💡 Suggestions:")
            messages.extend([f"  - {suggestion}" for suggestion in compatibility_check.suggestions[:3]])
        
        return {
            "status": "completed",
            "messages": messages
        }
    
    def _should_handle_incompatibility(self, state: PCBuilderState) -> str:
        """Determine next step based on compatibility check"""
        
        compatibility_check = state.get("compatibility_check")
        if not compatibility_check:
            return "compatible"
        
        # Check iteration limits first
        iteration = state["iteration_count"]
        component_order = state["component_search_order"]
        
        # If we've processed all components, complete the build
        if iteration >= len(component_order):
            return "complete"
        
        # If there are critical issues, handle them
        if compatibility_check.issues and iteration < state["max_iterations"]:
            return "incompatible"
        
        # Continue to next component unless we've reached max iterations
        if iteration >= state["max_iterations"]:
            return "complete"
        
        return "compatible"
    
    def _after_incompatibility_handling(self, state: PCBuilderState) -> str:
        """Determine next step after handling incompatibility"""
        
        iteration = state["iteration_count"]
        component_order = state["component_search_order"]
        
        # Check if we've processed all components
        if iteration >= len(component_order):
            return "complete"
        
        # Check iteration limit
        if iteration >= state["max_iterations"]:
            return "complete"
        
        # Continue with next component
        return "retry"
    
    def _calculate_total_cost(self, build: PCBuild) -> float:
        """Calculate total build cost"""
        total = 0.0
        
        if build.cpu:
            total += build.cpu.price
        if build.gpu:
            total += build.gpu.price
        if build.motherboard:
            total += build.motherboard.price
        if build.ram:
            total += build.ram.price
        if build.storage:
            total += sum(s.price for s in build.storage)
        if build.psu:
            total += build.psu.price
        if build.case:
            total += build.case.price
        if build.cooling:
            total += build.cooling.price
        
        return total
    
    def build_pc(self, user_requirements: UserRequirements) -> Dict:
        """Main method to build a PC"""
        
        # Initialize state
        initial_state = PCBuilderState(
            user_requirements=user_requirements,
            current_build=PCBuild(),
            search_results={},
            compatibility_check=CompatibilityCheck(is_compatible=True, issues=[], warnings=[], suggestions=[]),
            iteration_count=0,
            max_iterations=Config.MAX_ITERATIONS,
            status="initialized",
            messages=[],
            current_component_type="",
            component_search_order=[],
            needs_alternative=False
        )
        
        # Run workflow with recursion limit
        try:
            result = self.workflow.invoke(
                initial_state,
                config={"recursion_limit": 50}
            )
            return result
        except Exception as e:
            return {
                "status": "error",
                "messages": [f"Workflow error: {str(e)}"],
                "current_build": PCBuild()
            }