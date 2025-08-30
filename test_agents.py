#!/usr/bin/env python3
"""
Test script to verify the PC Builder agents are working correctly
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from models import UserRequirements, ComponentType, PCBuild, CPU, GPU, Motherboard, RAM, Socket, RAMType, FormFactor
from search_agent import ComponentSearchAgent
from compatibility_agent import CompatibilityAgent
from compatibility_rules import CompatibilityRules

def test_models():
    """Test that all models can be instantiated"""
    print("🧪 Testing Models...")
    
    # Test UserRequirements
    requirements = UserRequirements(
        budget=1500.0,
        use_case="Gaming",
        performance_target="1440p 60fps Ultra",
        preferences={"brand_preference": "AMD"}
    )
    print(f"✅ UserRequirements created: {requirements.use_case}, ${requirements.budget}")
    
    # Test CPU model
    cpu = CPU(
        name="AMD Ryzen 5 7600X",
        brand="AMD",
        price=299.99,
        component_type=ComponentType.CPU,
        socket=Socket.AM5,
        cores=6,
        threads=12,
        base_clock=4.7,
        boost_clock=5.3,
        tdp=105
    )
    print(f"✅ CPU created: {cpu.name}, {cpu.cores}C/{cpu.threads}T")
    
    # Test PCBuild
    build = PCBuild()
    build.cpu = cpu
    print(f"✅ PCBuild created with CPU: {build.cpu.name if build.cpu else 'None'}")
    
    return requirements

def test_compatibility_rules():
    """Test compatibility rules"""
    print("\n🔧 Testing Compatibility Rules...")
    
    # Create test components
    cpu = CPU(
        name="AMD Ryzen 5 7600X",
        brand="AMD",
        price=299.99,
        component_type=ComponentType.CPU,
        socket=Socket.AM5,
        cores=6,
        threads=12,
        base_clock=4.7,
        tdp=105
    )
    
    # Compatible motherboard
    motherboard = Motherboard(
        name="ASUS ROG STRIX B650-A",
        brand="ASUS",
        price=199.99,
        component_type=ComponentType.MOTHERBOARD,
        socket=Socket.AM5,  # Compatible socket
        chipset="B650",
        form_factor=FormFactor.ATX,
        ram_type=RAMType.DDR5,
        max_ram=128,
        ram_slots=4,
        pcie_x16_slots=2
    )
    
    # Compatible RAM
    ram = RAM(
        name="G.Skill Trident Z5 32GB",
        brand="G.Skill",
        price=159.99,
        component_type=ComponentType.RAM,
        memory_type=RAMType.DDR5,
        capacity=32,
        speed=5600,
        modules=2
    )
    
    build = PCBuild(cpu=cpu, motherboard=motherboard, ram=ram)
    
    # Test compatibility check
    compatibility = CompatibilityRules.perform_full_compatibility_check(build)
    
    print(f"✅ Compatibility check completed")
    print(f"   - Is compatible: {compatibility.is_compatible}")
    print(f"   - Issues: {len(compatibility.issues)}")
    print(f"   - Warnings: {len(compatibility.warnings)}")
    print(f"   - Estimated power: {build.estimated_power_consumption}W")
    
    if compatibility.issues:
        print("   Issues found:")
        for issue in compatibility.issues:
            print(f"     - {issue}")
    
    return build

def test_search_agent():
    """Test the component search agent"""
    print("\n🔍 Testing Search Agent...")
    
    try:
        # Check if OpenAI API key is set
        if not os.getenv("OPENAI_API_KEY"):
            print("❌ OPENAI_API_KEY not found in environment variables")
            return None
        
        search_agent = ComponentSearchAgent()
        print("✅ Search agent initialized")
        
        # Create test requirements
        requirements = UserRequirements(
            budget=800.0,
            use_case="Gaming",
            performance_target="1080p 60fps High"
        )
        
        # Test searching for CPU (limit search to avoid quota issues)
        print("🔍 Searching for CPUs...")
        cpus = search_agent.search_components(ComponentType.CPU, requirements)
        
        print(f"✅ Found {len(cpus)} CPUs")
        for i, cpu in enumerate(cpus[:3]):  # Show first 3
            print(f"   {i+1}. {cpu.name} - ${cpu.price}")
        
        return cpus[:1] if cpus else None  # Return first CPU for further testing
        
    except Exception as e:
        print(f"❌ Search agent test failed: {str(e)}")
        return None

def test_compatibility_agent():
    """Test the compatibility verification agent"""
    print("\n🛡️ Testing Compatibility Agent...")
    
    try:
        # Check if OpenAI API key is set
        if not os.getenv("OPENAI_API_KEY"):
            print("❌ OPENAI_API_KEY not found in environment variables")
            return
        
        compatibility_agent = CompatibilityAgent()
        print("✅ Compatibility agent initialized")
        
        # Create a test build
        build = test_compatibility_rules()
        requirements = UserRequirements(
            budget=1500.0,
            use_case="Gaming",
            performance_target="1440p 60fps Ultra"
        )
        
        # Test compatibility verification
        print("🛡️ Verifying build compatibility...")
        compatibility_check = compatibility_agent.verify_build_compatibility(build, requirements)
        
        print(f"✅ Compatibility verification completed")
        print(f"   - Is compatible: {compatibility_check.is_compatible}")
        print(f"   - Issues: {len(compatibility_check.issues)}")
        print(f"   - Warnings: {len(compatibility_check.warnings)}")
        print(f"   - Suggestions: {len(compatibility_check.suggestions)}")
        
        if compatibility_check.suggestions:
            print("   Top suggestions:")
            for suggestion in compatibility_check.suggestions[:3]:
                print(f"     - {suggestion}")
        
        # Test build scoring
        score = compatibility_agent.calculate_build_score(build, requirements, compatibility_check)
        print(f"   - Build score: {score:.1f}/10")
        
    except Exception as e:
        print(f"❌ Compatibility agent test failed: {str(e)}")

def main():
    """Run all tests"""
    print("🚀 Starting PC Builder Agent Tests\n")
    
    # Test 1: Models
    requirements = test_models()
    
    # Test 2: Compatibility Rules
    build = test_compatibility_rules()
    
    # Test 3: Search Agent (requires API key)
    search_results = test_search_agent()
    
    # Test 4: Compatibility Agent (requires API key)
    test_compatibility_agent()
    
    print("\n✅ All tests completed!")
    print("\nNext steps:")
    print("1. Check that your .env file contains OPENAI_API_KEY")
    print("2. If tests passed, you can proceed to implement LangGraph workflow")
    print("3. If any tests failed, check the error messages above")

if __name__ == "__main__":
    main()