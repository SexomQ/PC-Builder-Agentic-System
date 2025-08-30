from langchain_openai import ChatOpenAI
from langchain_tavily import TavilySearch
from langchain.prompts import PromptTemplate
from langchain.schema import BaseOutputParser
from typing import List, Dict, Any, Optional
import json
import re
from datetime import datetime

from models import (
    PCComponent, CPU, GPU, Motherboard, RAM, Storage, PSU, Case, Cooling,
    ComponentType, UserRequirements, SearchResult, AgentState
)
from config import Config

class ComponentOutputParser(BaseOutputParser):
    """Parse LLM output into structured PC component data"""
    
    def parse(self, text: str) -> List[Dict[str, Any]]:
        try:
            # Try to extract JSON from the response
            json_match = re.search(r'\[.*\]', text, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                return json.loads(json_str)
            else:
                # Fallback: parse structured text
                return self._parse_structured_text(text)
        except Exception as e:
            print(f"Error parsing component data: {e}")
            return []
    
    def _parse_structured_text(self, text: str) -> List[Dict[str, Any]]:
        """Fallback parser for structured text format"""
        components = []
        lines = text.strip().split('\n')
        current_component = {}
        
        for line in lines:
            line = line.strip()
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip().lower().replace(' ', '_')
                value = value.strip()
                
                # Try to convert numeric values
                if value.replace('.', '').replace('$', '').isdigit():
                    if '$' in value:
                        current_component['price'] = float(value.replace('$', ''))
                    elif key in ['cores', 'threads', 'memory', 'wattage']:
                        current_component[key] = int(float(value))
                    else:
                        current_component[key] = float(value)
                else:
                    current_component[key] = value
            
            elif line == '---' or (len(current_component) > 3 and line == ''):
                if current_component:
                    components.append(current_component)
                    current_component = {}
        
        if current_component:
            components.append(current_component)
        
        return components

class ComponentSearchAgent:
    def __init__(self):
        self.llm = ChatOpenAI(
            model=Config.OPENAI_MODEL,
            temperature=Config.TEMPERATURE,
            api_key=Config.OPENAI_API_KEY
        )
        self.search_tool = TavilySearch(
            max_results=10,
            api_key=Config.TAVILY_API_KEY
        )
        self.parser = ComponentOutputParser()
        
    def search_components(self, component_type: ComponentType, requirements: UserRequirements, current_build=None) -> List[PCComponent]:
        """Search for PC components based on type, requirements, and compatibility with current build"""
        
        # Generate search query with compatibility context
        search_query = self._generate_search_query(component_type, requirements, current_build)
        
        # Perform web search
        search_results = self.search_tool.run(search_query)
        
        # Process Tavily results (returns dict with 'results' key)
        processed_results = self._process_tavily_results(search_results)
        components_data = self._extract_components_from_search(
            component_type, processed_results, requirements, current_build
        )
        
        # Convert to proper component objects
        components = self._convert_to_component_objects(component_type, components_data)
        
        return components[:Config.MAX_SEARCH_RESULTS]
    
    def _process_tavily_results(self, tavily_response) -> str:
        """Process Tavily search response into a formatted string for LLM"""
        if not tavily_response:
            return "No search results found."
        
        # Handle both string and dict responses
        if isinstance(tavily_response, str):
            # If it's already a string, return it directly
            return tavily_response
        elif isinstance(tavily_response, dict):
            # Extract results array from dict response
            results = tavily_response.get('results', [])
            if not results:
                return "No search results found."
            
            formatted_results = []
            
            for result in results:
                title = result.get('title', 'No title')
                content = result.get('content', 'No content')
                url = result.get('url', 'No URL')
                
                formatted_result = f"Title: {title}\nURL: {url}\nContent: {content}\n"
                formatted_results.append(formatted_result)
            
            return "\n---\n".join(formatted_results)
        else:
            return "No search results found."
    
    def _generate_search_query(self, component_type: ComponentType, requirements: UserRequirements, current_build=None) -> str:
        """Generate optimized search query for the component type with compatibility context"""
        
        # Base queries
        base_queries = {
            ComponentType.CPU: f"AMD Ryzen Intel CPU processor gaming ${requirements.budget}",
            ComponentType.GPU: f"RTX RTX graphics card GPU gaming ${requirements.budget}",
            ComponentType.MOTHERBOARD: f"motherboard gaming ${requirements.budget}",
            ComponentType.RAM: f"DDR4 DDR5 RAM memory gaming ${requirements.budget}",
            ComponentType.STORAGE: f"SSD NVMe storage gaming ${requirements.budget}",
            ComponentType.PSU: f"power supply PSU gaming ${requirements.budget}",
            ComponentType.CASE: f"PC case gaming ${requirements.budget}",
            ComponentType.COOLING: f"CPU cooler gaming ${requirements.budget}"
        }
        
        query = base_queries.get(component_type, f"{component_type.value} gaming")
        
        # Add compatibility context if current build exists
        if current_build:
            if component_type == ComponentType.MOTHERBOARD and current_build.cpu:
                cpu_socket = getattr(current_build.cpu, 'socket', '')
                if cpu_socket:
                    query = f"{cpu_socket} motherboard compatible {current_build.cpu.name} gaming ${requirements.budget}"
            
            elif component_type == ComponentType.RAM and current_build.motherboard:
                mb_name = getattr(current_build.motherboard, 'name', '')
                if mb_name:
                    query = f"DDR4 DDR5 RAM memory compatible {mb_name} gaming ${requirements.budget}"
            
            elif component_type == ComponentType.GPU and current_build.cpu and current_build.motherboard:
                query = f"RTX RTX graphics card compatible {current_build.cpu.name} {current_build.motherboard.name} gaming ${requirements.budget}"
            
            elif component_type == ComponentType.PSU and current_build.cpu and current_build.gpu:
                query = f"power supply PSU {current_build.cpu.name} {current_build.gpu.name if current_build.gpu else ''} gaming ${requirements.budget}"
            
            elif component_type == ComponentType.COOLING and current_build.cpu:
                cpu_socket = getattr(current_build.cpu, 'socket', '')
                query = f"CPU cooler {cpu_socket} compatible {current_build.cpu.name} gaming ${requirements.budget}"
        
        return query
    
    def _extract_components_from_search(
        self, 
        component_type: ComponentType, 
        search_results: str, 
        requirements: UserRequirements
    ) -> List[Dict[str, Any]]:
        """Use LLM to extract structured component data from search results"""
        
        prompt_template = PromptTemplate(
            input_variables=["component_type", "search_results", "budget", "use_case", "performance_target"],
            template="""
            You are a PC building expert. Extract information about {component_type} components from the following search results.
            
            Budget: ${budget}
            Use Case: {use_case}
            Performance Target: {performance_target}
            
            Search Results:
            {search_results}
            
            Extract and return information for the top 3-5 {component_type} components found, prioritizing:
            1. Components within the budget range
            2. High-rated/popular options
            3. Good price-to-performance ratio
            4. Availability from reputable retailers
            
            IMPORTANT: Only include components with valid pricing information. Skip any components without clear prices.
            
            Return the data as a JSON array with objects containing these fields:
            
            For CPU:
            - name (string): Full CPU model name
            - brand (string): AMD or Intel
            - price (number): Price in dollars without $ symbol
            - socket (string): AM4, AM5, LGA1700, LGA1200, TR4, or sTRX4
            - cores (number): Number of CPU cores
            - threads (number): Number of threads
            - base_clock (number): Base clock in GHz (numeric only, no "GHz")
            - boost_clock (number): Boost clock in GHz (numeric only, no "GHz") 
            - tdp (number): TDP in watts (numeric only)
            - integrated_graphics (boolean): true/false
            
            For GPU:
            - name, brand, price, memory, memory_type, power_consumption, length, height
            
            For Motherboard:
            - name, brand, price, socket, chipset, form_factor, ram_type, max_ram, ram_slots, pcie_x16_slots
            
            For RAM:
            - name, brand, price, memory_type, capacity, speed, modules, cas_latency
            
            For Storage:
            - name, brand, price, capacity, storage_type, interface, read_speed, write_speed
            
            For PSU:
            - name, brand, price, wattage, efficiency, modular
            
            For Case:
            - name, brand, price, form_factor, max_gpu_length, max_cpu_cooler_height, drive_bays_25, drive_bays_35
            
            For Cooling:
            - name, brand, price, cooling_type, height, radiator_size, compatible_sockets
            
            Only include components with complete pricing information. Estimate missing technical specs if reasonable.
            
            JSON Array:
            """
        )
        
        prompt = prompt_template.format(
            component_type=component_type.value,
            search_results=search_results,
            budget=requirements.budget,
            use_case=requirements.use_case,
            performance_target=requirements.performance_target
        )
        
        response = self.llm.invoke(prompt)
        return self.parser.parse(response.content)
    
    def _get_cleaning_functions(self):
        """Get reusable data cleaning functions"""
        
        def clean_int(value, default=0):
            if not value or value in [None, '', 'N/A', 'na', 'unknown', 'not specified', 'Not specified']:
                return default
            try:
                if isinstance(value, str):
                    value_lower = value.lower().strip()
                    if any(phrase in value_lower for phrase in ['not specified', 'not available', 'unknown', 'n/a']):
                        return default
                    numbers = re.findall(r'\d+', value_lower)
                    if numbers:
                        return int(numbers[0])
                    return default
                return int(float(value))
            except (ValueError, TypeError):
                return default
        
        def clean_float(value, default=0.0):
            if not value or value in [None, '', 'N/A', 'na', 'unknown', 'not specified', 'Not specified']:
                return default
            try:
                if isinstance(value, str):
                    value_lower = value.lower().strip()
                    if any(phrase in value_lower for phrase in ['not specified', 'not available', 'unknown', 'n/a']):
                        return default
                    numbers = re.findall(r'\d+\.?\d*', value_lower)
                    if numbers:
                        return float(numbers[0])
                    return default
                return float(value)
            except (ValueError, TypeError):
                return default
        
        def clean_price(price_data):
            price = price_data
            if isinstance(price, str):
                price_lower = price.lower().strip()
                if any(phrase in price_lower for phrase in ['n/a', 'na', 'unknown', 'not specified', 'not available', '']):
                    return 0
                else:
                    price_numbers = re.findall(r'\d+\.?\d*', price)
                    if price_numbers:
                        return float(price_numbers[0])
                    else:
                        return 0
            try:
                return float(price) if price else 0
            except (ValueError, TypeError):
                return 0
        
        return clean_int, clean_float, clean_price
    
    def _convert_to_component_objects(self, component_type: ComponentType, components_data: List[Dict[str, Any]]) -> List[PCComponent]:
        """Convert parsed data to proper component objects"""
        
        components = []
        
        for data in components_data:
            try:
                # Ensure required fields
                if not all(key in data for key in ['name', 'brand']):
                    continue
                
                # Skip if price is missing or invalid
                if not data.get('price') or str(data.get('price', '')).lower() in ['n/a', 'na', 'unknown', '']:
                    continue
                
                # Add component type
                data['component_type'] = component_type
                
                # Create appropriate component object
                if component_type == ComponentType.CPU:
                    component = CPU(**self._clean_cpu_data(data))
                elif component_type == ComponentType.GPU:
                    component = GPU(**self._clean_gpu_data(data))
                elif component_type == ComponentType.MOTHERBOARD:
                    component = Motherboard(**self._clean_motherboard_data(data))
                elif component_type == ComponentType.RAM:
                    component = RAM(**self._clean_ram_data(data))
                elif component_type == ComponentType.STORAGE:
                    component = Storage(**self._clean_storage_data(data))
                elif component_type == ComponentType.PSU:
                    component = PSU(**self._clean_psu_data(data))
                elif component_type == ComponentType.CASE:
                    component = Case(**self._clean_case_data(data))
                elif component_type == ComponentType.COOLING:
                    component = Cooling(**self._clean_cooling_data(data))
                else:
                    continue
                
                components.append(component)
                
            except Exception as e:
                print(f"Error creating component object: {e}")
                continue
        
        return components
    
    def _clean_cpu_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Clean and validate CPU data"""
        clean_int, clean_float, clean_price = self._get_cleaning_functions()
        
        # Clean socket - map common variations to enum values
        socket = data.get('socket', 'AM4')
        socket_mapping = {
            'unknown': 'AM4',
            'not listed': 'AM4',
            'not specified': 'AM4',
            'am4': 'AM4',
            'am5': 'AM5', 
            'lga1700': 'LGA1700',
            'lga1200': 'LGA1200',
            'tr4': 'TR4',
            'strx4': 'sTRX4',
            '': 'AM4'
        }
        if isinstance(socket, str):
            socket = socket_mapping.get(socket.lower().strip(), 'AM4')
        
        # Use shared cleaning functions
        base_clock = clean_float(data.get('base_clock'), 3.0)
        boost_clock = clean_float(data.get('boost_clock'), None) if data.get('boost_clock') else None
        
        cores = clean_int(data.get('cores'), 4)
        threads = clean_int(data.get('threads'), cores if cores > 0 else 4)
        tdp = clean_int(data.get('tdp'), 65)
        
        cleaned = {
            'name': data['name'],
            'brand': data['brand'],
            'price': clean_price(data.get('price', 0)),
            'component_type': data['component_type'],
            'socket': socket,
            'cores': cores,
            'threads': threads,
            'base_clock': base_clock,
            'boost_clock': boost_clock,
            'tdp': tdp,
            'integrated_graphics': bool(data.get('integrated_graphics', False))
        }
        return cleaned
    
    def _clean_gpu_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Clean and validate GPU data"""
        clean_int, clean_float, clean_price = self._get_cleaning_functions()
        
        cleaned = {
            'name': data['name'],
            'brand': data['brand'],
            'price': clean_price(data.get('price', 0)),
            'component_type': data['component_type'],
            'memory': clean_int(data.get('memory'), 8),
            'memory_type': data.get('memory_type', 'GDDR6'),
            'power_consumption': clean_int(data.get('power_consumption'), 200),
            'length': clean_float(data.get('length'), 280.0),
            'height': clean_float(data.get('height'), 140.0),
            'pcie_slots': clean_int(data.get('pcie_slots'), 2)
        }
        return cleaned
    
    def _clean_motherboard_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Clean and validate motherboard data"""
        clean_int, clean_float, clean_price = self._get_cleaning_functions()
        
        # Clean socket - map variations to valid enum values
        socket = data.get('socket', 'AM4')
        socket_mapping = {
            'unknown': 'AM4',
            'not listed': 'AM4',
            'not specified': 'AM4',
            'am4': 'AM4',
            'am5': 'AM5', 
            'lga1700': 'LGA1700',
            'lga1200': 'LGA1200',
            'tr4': 'TR4',
            'strx4': 'sTRX4',
            '': 'AM4'
        }
        if isinstance(socket, str):
            socket = socket_mapping.get(socket.lower().strip(), 'AM4')
        
        # Clean form factor - map variations to valid enum values
        form_factor = data.get('form_factor', 'ATX')
        form_factor_mapping = {
            'unknown': 'ATX',
            'not listed': 'ATX',
            'not specified': 'ATX',
            'atx': 'ATX',
            'micro atx': 'Micro-ATX',
            'micro-atx': 'Micro-ATX',
            'matx': 'Micro-ATX',
            'mini itx': 'Mini-ITX',
            'mini-itx': 'Mini-ITX',
            'mitx': 'Mini-ITX',
            'e-atx': 'E-ATX',
            'eatx': 'E-ATX',
            '': 'ATX'
        }
        if isinstance(form_factor, str):
            form_factor = form_factor_mapping.get(form_factor.lower().strip(), 'ATX')
        
        # Clean RAM type - map variations to valid enum values
        ram_type = data.get('ram_type', 'DDR4')
        ram_type_mapping = {
            'unknown': 'DDR4',
            'not listed': 'DDR4',
            'not specified': 'DDR4',
            'ddr4': 'DDR4',
            'ddr5': 'DDR5',
            '': 'DDR4'
        }
        if isinstance(ram_type, str):
            ram_type = ram_type_mapping.get(ram_type.lower().strip(), 'DDR4')
        
        cleaned = {
            'name': data['name'],
            'brand': data['brand'],
            'price': clean_price(data.get('price', 0)),
            'component_type': data['component_type'],
            'socket': socket,
            'chipset': data.get('chipset', 'Unknown'),
            'form_factor': form_factor,
            'ram_type': ram_type,
            'max_ram': clean_int(data.get('max_ram'), 64),
            'ram_slots': clean_int(data.get('ram_slots'), 4),
            'pcie_x16_slots': clean_int(data.get('pcie_x16_slots'), 1)
        }
        return cleaned
    
    def _clean_ram_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Clean and validate RAM data"""
        clean_int, clean_float, clean_price = self._get_cleaning_functions()
        
        cleaned = {
            'name': data['name'],
            'brand': data['brand'],
            'price': clean_price(data.get('price', 0)),
            'component_type': data['component_type'],
            'memory_type': data.get('memory_type', 'DDR4'),
            'capacity': clean_int(data.get('capacity'), 16),
            'speed': clean_int(data.get('speed'), 3200),
            'modules': clean_int(data.get('modules'), 2),
            'cas_latency': data.get('cas_latency')
        }
        return cleaned
    
    def _clean_storage_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Clean and validate storage data"""
        clean_int, clean_float, clean_price = self._get_cleaning_functions()
        
        # Special handling for storage capacity (convert TB to GB)
        def clean_storage_capacity(capacity_data, default=1000):
            if not capacity_data:
                return default
            if isinstance(capacity_data, str):
                capacity_lower = capacity_data.lower().strip()
                # Handle TB values - convert to GB
                if 'tb' in capacity_lower:
                    numbers = re.findall(r'\d+\.?\d*', capacity_lower)
                    if numbers:
                        return int(float(numbers[0]) * 1000)  # Convert TB to GB
                # Handle GB values
                elif 'gb' in capacity_lower:
                    numbers = re.findall(r'\d+', capacity_lower)
                    if numbers:
                        return int(numbers[0])
                # Handle plain numbers
                else:
                    numbers = re.findall(r'\d+', capacity_lower)
                    if numbers:
                        return int(numbers[0])
                return default
            try:
                return int(float(capacity_data))
            except (ValueError, TypeError):
                return default
        
        cleaned = {
            'name': data['name'],
            'brand': data['brand'],
            'price': clean_price(data.get('price', 0)),
            'component_type': data['component_type'],
            'capacity': clean_storage_capacity(data.get('capacity'), 1000),
            'storage_type': data.get('storage_type', 'SSD'),
            'interface': data.get('interface', 'SATA'),
            'read_speed': clean_int(data.get('read_speed'), None) if data.get('read_speed') else None,
            'write_speed': clean_int(data.get('write_speed'), None) if data.get('write_speed') else None
        }
        return cleaned
    
    def _clean_psu_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Clean and validate PSU data"""
        clean_int, clean_float, clean_price = self._get_cleaning_functions()
        
        cleaned = {
            'name': data['name'],
            'brand': data['brand'],
            'price': clean_price(data.get('price', 0)),
            'component_type': data['component_type'],
            'wattage': clean_int(data.get('wattage'), 650),
            'efficiency': data.get('efficiency', '80+ Bronze'),
            'modular': bool(data.get('modular', False))
        }
        return cleaned
    
    def _clean_case_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Clean and validate case data"""
        clean_int, clean_float, clean_price = self._get_cleaning_functions()
        
        # Clean form factor - map variations to valid enum values
        form_factor = data.get('form_factor', 'ATX')
        form_factor_mapping = {
            'unknown': 'ATX',
            'not listed': 'ATX',
            'not specified': 'ATX',
            'atx': 'ATX',
            'micro atx': 'Micro-ATX',
            'micro-atx': 'Micro-ATX',
            'matx': 'Micro-ATX',
            'mini itx': 'Mini-ITX',
            'mini-itx': 'Mini-ITX',
            'mitx': 'Mini-ITX',
            'e-atx': 'E-ATX',
            'eatx': 'E-ATX',
            '': 'ATX'
        }
        if isinstance(form_factor, str):
            form_factor = form_factor_mapping.get(form_factor.lower().strip(), 'ATX')
        
        cleaned = {
            'name': data['name'],
            'brand': data['brand'],
            'price': clean_price(data.get('price', 0)),
            'component_type': data['component_type'],
            'form_factor': form_factor,
            'max_gpu_length': clean_float(data.get('max_gpu_length'), 320.0),
            'max_cpu_cooler_height': clean_float(data.get('max_cpu_cooler_height'), 160.0),
            'drive_bays_25': clean_int(data.get('drive_bays_25'), 2),
            'drive_bays_35': clean_int(data.get('drive_bays_35'), 2)
        }
        return cleaned
    
    def _clean_cooling_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Clean and validate cooling data"""
        clean_int, clean_float, clean_price = self._get_cleaning_functions()
        
        # Clean compatible sockets - map variations to valid enum values
        compatible_sockets = data.get('compatible_sockets', ['AM4', 'LGA1700'])
        if isinstance(compatible_sockets, str):
            compatible_sockets = [compatible_sockets]
        
        socket_mapping = {
            'unknown': 'AM4',
            'not listed': 'AM4',
            'not specified': 'AM4',
            'am4': 'AM4',
            'am5': 'AM5', 
            'lga1700': 'LGA1700',
            'lga1200': 'LGA1200',
            'tr4': 'TR4',
            'strx4': 'sTRX4',
            '': 'AM4'
        }
        
        cleaned_sockets = []
        for socket in compatible_sockets:
            if isinstance(socket, str):
                mapped_socket = socket_mapping.get(socket.lower().strip(), 'AM4')
                if mapped_socket not in cleaned_sockets:
                    cleaned_sockets.append(mapped_socket)
            else:
                cleaned_sockets.append('AM4')
        
        # Ensure we have at least one socket
        if not cleaned_sockets:
            cleaned_sockets = ['AM4', 'LGA1700']
        
        cleaned = {
            'name': data['name'],
            'brand': data['brand'],
            'price': clean_price(data.get('price', 0)),
            'component_type': data['component_type'],
            'cooling_type': data.get('cooling_type', 'Air'),
            'height': clean_float(data.get('height'), None) if data.get('height') else None,
            'radiator_size': clean_int(data.get('radiator_size'), None) if data.get('radiator_size') else None,
            'compatible_sockets': cleaned_sockets
        }
        return cleaned
    
    def create_search_result(self, components: List[PCComponent], query: str) -> SearchResult:
        """Create a SearchResult object"""
        return SearchResult(
            components=components,
            search_query=query,
            timestamp=datetime.now().isoformat(),
            source="web_search"
        )