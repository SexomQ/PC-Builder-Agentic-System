#!/usr/bin/env python3
"""
Detailed search test to debug the component extraction pipeline
"""

import os
import sys
from dotenv import load_dotenv

load_dotenv()
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from models import UserRequirements, ComponentType
from search_agent import ComponentSearchAgent

def test_search_pipeline():
    """Test each step of the search pipeline"""
    print("🔍 Testing Search Pipeline Step by Step\n")
    
    # Create test requirements
    requirements = UserRequirements(
        budget=800.0,
        use_case="Gaming", 
        performance_target="1080p 60fps High"
    )
    
    agent = ComponentSearchAgent()
    
    # Step 1: Generate search query
    print("Step 1: Generate Search Query")
    search_query = agent._generate_search_query(ComponentType.CPU, requirements)
    print(f"   Query: {search_query}\n")
    
    # Step 2: Perform search
    print("Step 2: Perform Tavily Search")
    search_results = agent.search_tool.run(search_query)
    print(f"   Result type: {type(search_results)}")
    
    if isinstance(search_results, dict):
        results_array = search_results.get('results', [])
        print(f"   Found {len(results_array)} search results")
        
        # Show first result
        if results_array:
            first_result = results_array[0]
            print(f"   First result title: {first_result.get('title', 'No title')}")
            print(f"   First result content (first 200 chars): {first_result.get('content', 'No content')[:200]}...")
    
    print()
    
    # Step 3: Process results
    print("Step 3: Process Tavily Results")
    processed_results = agent._process_tavily_results(search_results)
    print(f"   Processed results length: {len(processed_results)} characters")
    print(f"   First 300 chars of processed results:\n   {processed_results[:300]}...\n")
    
    # Step 4: Extract components using LLM
    print("Step 4: Extract Components using LLM")
    try:
        components_data = agent._extract_components_from_search(
            ComponentType.CPU, processed_results, requirements
        )
        print(f"   LLM extracted {len(components_data)} components")
        
        # Show raw extracted data
        for i, comp_data in enumerate(components_data[:2]):
            print(f"   Component {i+1} raw data: {comp_data}")
        
    except Exception as e:
        print(f"   ❌ LLM extraction failed: {e}")
        return
    
    print()
    
    # Step 5: Convert to component objects
    print("Step 5: Convert to Component Objects")
    try:
        components = agent._convert_to_component_objects(ComponentType.CPU, components_data)
        print(f"   Successfully created {len(components)} CPU objects")
        
        # Show created components
        for i, cpu in enumerate(components):
            print(f"   CPU {i+1}: {cpu.name} - ${cpu.price} - {cpu.socket} - {cpu.cores}C/{cpu.threads}T")
    
    except Exception as e:
        print(f"   ❌ Component creation failed: {e}")

def main():
    print("🚀 Starting Detailed Search Pipeline Test\n")
    
    # Check API keys
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ OPENAI_API_KEY not found")
        return
    
    if not os.getenv("TAVILY_API_KEY"):
        print("❌ TAVILY_API_KEY not found")
        return
    
    test_search_pipeline()
    print("\n✅ Detailed test completed!")

if __name__ == "__main__":
    main()