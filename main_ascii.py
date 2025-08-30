#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Main CLI interface for the PC Builder multi-agent system
"""

import os
import sys
from dotenv import load_dotenv

load_dotenv()
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from models import UserRequirements
from pc_builder_workflow import PCBuilderWorkflow
from config import Config

def get_user_requirements() -> UserRequirements:
    """Get user requirements through CLI"""
    
    print("PC Builder - Multi-Agent System")
    print("=" * 50)
    
    # Get budget
    while True:
        try:
            budget = float(input("Enter your budget ($): "))
            if Config.MIN_BUDGET <= budget <= Config.MAX_BUDGET:
                break
            else:
                print(f"Budget must be between ${Config.MIN_BUDGET} and ${Config.MAX_BUDGET}")
        except ValueError:
            print("Please enter a valid number")
    
    # Get use case
    print("\nUse Cases:")
    for i, use_case in enumerate(Config.USE_CASES, 1):
        print(f"  {i}. {use_case}")
    
    while True:
        try:
            choice = int(input("Select use case (number): ")) - 1
            if 0 <= choice < len(Config.USE_CASES):
                use_case = Config.USE_CASES[choice]
                break
            else:
                print("Invalid choice")
        except ValueError:
            print("Please enter a valid number")
    
    # Get performance target
    performance_targets = Config.PERFORMANCE_TARGETS.get(use_case, ["Standard Performance"])
    
    print(f"\nPerformance Targets for {use_case}:")
    for i, target in enumerate(performance_targets, 1):
        print(f"  {i}. {target}")
    
    while True:
        try:
            choice = int(input("Select performance target (number): ")) - 1
            if 0 <= choice < len(performance_targets):
                performance_target = performance_targets[choice]
                break
            else:
                print("Invalid choice")
        except ValueError:
            print("Please enter a valid number")
    
    return UserRequirements(
        budget=budget,
        use_case=use_case,
        performance_target=performance_target,
        preferences={}
    )

def display_build_result(result: dict):
    """Display the final build result"""
    
    print("\n" + "=" * 60)
    print("PC BUILD COMPLETE!")
    print("=" * 60)
    
    current_build = result.get("current_build")
    if not current_build:
        print("No build was created.")
        return
    
    # Display components
    print("\nSELECTED COMPONENTS:")
    print("-" * 30)
    
    if current_build.cpu:
        print(f"CPU: {current_build.cpu.name} - ${current_build.cpu.price}")
    
    if current_build.gpu:
        print(f"GPU: {current_build.gpu.name} - ${current_build.gpu.price}")
    
    if current_build.motherboard:
        print(f"Motherboard: {current_build.motherboard.name} - ${current_build.motherboard.price}")
    
    if current_build.ram:
        print(f"RAM: {current_build.ram.name} - ${current_build.ram.price}")
    
    if current_build.storage:
        for i, storage in enumerate(current_build.storage):
            print(f"Storage {i+1}: {storage.name} - ${storage.price}")
    
    if current_build.psu:
        print(f"PSU: {current_build.psu.name} - ${current_build.psu.price}")
    
    if current_build.case:
        print(f"Case: {current_build.case.name} - ${current_build.case.price}")
    
    if current_build.cooling:
        print(f"Cooling: {current_build.cooling.name} - ${current_build.cooling.price}")
    
    # Display summary
    print(f"\nTOTAL COST: ${current_build.total_cost:.2f}")
    print(f"ESTIMATED POWER: {current_build.estimated_power_consumption}W")
    
    # Display messages
    messages = result.get("messages", [])
    if messages:
        print(f"\nBUILD NOTES:")
        print("-" * 20)
        for message in messages[-5:]:
            print(f"  - {message}")

def main():
    """Main application entry point"""
    
    # Check API keys
    if not os.getenv("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY not found in environment variables.")
        print("Please add your OpenAI API key to the .env file.")
        return
    
    if not os.getenv("TAVILY_API_KEY"):
        print("Error: TAVILY_API_KEY not found in environment variables.")
        print("Please add your Tavily API key to the .env file.")
        return
    
    try:
        # Get user requirements
        requirements = get_user_requirements()
        
        # Initialize workflow
        print(f"\nStarting PC build process...")
        print("This may take a few minutes as we search for components...\n")
        
        workflow = PCBuilderWorkflow()
        
        # Build PC
        result = workflow.build_pc(requirements)
        
        # Display result
        display_build_result(result)
        
    except KeyboardInterrupt:
        print(f"\n\nBuild process cancelled by user.")
    except Exception as e:
        print(f"\nError: {str(e)}")

if __name__ == "__main__":
    main()