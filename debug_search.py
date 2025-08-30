#!/usr/bin/env python3
"""
Debug script to test search functionality step by step
"""

import os
from dotenv import load_dotenv
from config import Config

load_dotenv()

def test_basic_search():
    """Test basic search functionality"""
    print("🔍 Testing basic search...")
    
    try:
        from langchain_tavily import TavilySearch
        search_tool = TavilySearch(
            max_results=10,
            api_key=Config.TAVILY_API_KEY
        )
        
        # Simple test search
        query = "best CPU processor for a $900 Gaming PC price specs"
        print(f"🔍 Searching for: {query}")
        
        results = search_tool.run(query)
        print(f"✅ Search completed")
        print(f"📄 Results type: {type(results)}")
        print(f"📄 Results content: {repr(results)[:500]}...")
        
        # Handle different result types
        if isinstance(results, str):
            print(f"📄 String results (first 500 chars): {results[:500]}")
        elif isinstance(results, list):
            print(f"📄 List results with {len(results)} items")
            for i, item in enumerate(results[:3]):
                print(f"   Item {i}: {repr(item)[:100]}...")
        else:
            print(f"📄 Unexpected results type: {type(results)}")
        
        return results
        
    except Exception as e:
        print(f"❌ Search test failed: {str(e)}")
        return None

def test_llm_connection():
    """Test OpenAI LLM connection"""
    print("\n🤖 Testing LLM connection...")
    
    try:
        from langchain_openai import ChatOpenAI
        
        if not os.getenv("OPENAI_API_KEY"):
            print("❌ OPENAI_API_KEY not found in environment variables")
            return False
        
        llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0.7)
        
        # Simple test prompt
        response = llm.invoke("Say 'Hello, PC Builder!' if you can read this.")
        print(f"✅ LLM response: {response.content}")
        
        return True
        
    except Exception as e:
        print(f"❌ LLM test failed: {str(e)}")
        return False

def test_component_parsing():
    """Test component parsing with mock data"""
    print("\n🔧 Testing component parsing...")
    
    try:
        from search_agent import ComponentOutputParser
        
        parser = ComponentOutputParser()
        
        # Mock LLM response for CPU search
        mock_response = '''
        [
            {
                "name": "AMD Ryzen 5 7600X",
                "brand": "AMD", 
                "price": 299.99,
                "socket": "AM5",
                "cores": 6,
                "threads": 12,
                "base_clock": 4.7,
                "boost_clock": 5.3,
                "tdp": 105,
                "integrated_graphics": false
            },
            {
                "name": "Intel Core i5-13600K",
                "brand": "Intel",
                "price": 319.99,
                "socket": "LGA1700", 
                "cores": 14,
                "threads": 20,
                "base_clock": 3.5,
                "boost_clock": 5.1,
                "tdp": 125,
                "integrated_graphics": true
            }
        ]
        '''
        
        parsed = parser.parse(mock_response)
        print(f"✅ Parsed {len(parsed)} components from mock data")
        
        for i, comp in enumerate(parsed):
            print(f"   {i+1}. {comp.get('name', 'Unknown')} - ${comp.get('price', 'N/A')}")
        
        return len(parsed) > 0
    except Exception as e:
        print(f"❌ Parsing test failed: {str(e)}")
        return False

def test_component_creation():
    """Test creating actual component objects"""
    print("\n🏗️ Testing component creation...")
    
    try:
        from search_agent import ComponentSearchAgent
        from models import ComponentType
        
        agent = ComponentSearchAgent()
        
        # Mock component data
        mock_data = [{
            "name": "AMD Ryzen 5 7600X",
            "brand": "AMD",
            "price": 299.99,
            "socket": "AM5",
            "cores": 6,
            "threads": 12,
            "base_clock": 4.7,
            "boost_clock": 5.3,
            "tdp": 105,
            "integrated_graphics": False
        }]
        
        components = agent._convert_to_component_objects(ComponentType.CPU, mock_data)
        
        print(f"✅ Created {len(components)} CPU objects")
        
        if components:
            cpu = components[0]
            print(f"   CPU: {cpu.name}, {cpu.cores}C/{cpu.threads}T, ${cpu.price}")
        
        return len(components) > 0
        
    except Exception as e:
        print(f"❌ Component creation test failed: {str(e)}")
        return False

def main():
    """Run debugging tests"""
    print("🐛 Starting Search Agent Debug Tests\n")
    
    # Test 1: Basic search
    search_results = test_basic_search()
    
    # Test 2: LLM connection
    llm_works = test_llm_connection()
    
    # Test 3: Component parsing
    parsing_works = test_component_parsing()
    
    # Test 4: Component creation
    creation_works = test_component_creation()
    
    print(f"\n📊 Debug Results:")
    print(f"   🔍 Search: {'✅' if search_results else '❌'}")
    print(f"   🤖 LLM: {'✅' if llm_works else '❌'}")
    print(f"   🔧 Parsing: {'✅' if parsing_works else '❌'}")
    print(f"   🏗️ Creation: {'✅' if creation_works else '❌'}")
    
    if search_results and llm_works and parsing_works and creation_works:
        print("\n✅ All components working! The issue might be with the search query or LLM prompt.")
    else:
        print("\n❌ Some components failed. Check the error messages above.")

if __name__ == "__main__":
    main()