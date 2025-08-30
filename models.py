from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum

class ComponentType(str, Enum):
    CPU = "cpu"
    GPU = "gpu"
    MOTHERBOARD = "motherboard"
    RAM = "ram"
    STORAGE = "storage"
    PSU = "psu"
    CASE = "case"
    COOLING = "cooling"

class Socket(str, Enum):
    AM4 = "AM4"
    AM5 = "AM5"
    LGA1700 = "LGA1700"
    LGA1200 = "LGA1200"
    TR4 = "TR4"
    sTRX4 = "sTRX4"

class RAMType(str, Enum):
    DDR4 = "DDR4"
    DDR5 = "DDR5"

class FormFactor(str, Enum):
    ATX = "ATX"
    MICRO_ATX = "Micro-ATX"
    MINI_ITX = "Mini-ITX"
    E_ATX = "E-ATX"

class PCComponent(BaseModel):
    name: str
    brand: str
    price: float
    url: Optional[str] = None
    component_type: ComponentType
    specifications: Dict[str, Any] = Field(default_factory=dict)

class CPU(PCComponent):
    socket: Socket
    cores: int
    threads: int
    base_clock: float  # GHz
    boost_clock: Optional[float] = None
    tdp: int  # Watts
    integrated_graphics: bool = False

class GPU(PCComponent):
    memory: int  # GB
    memory_type: str
    power_consumption: int  # Watts
    length: float  # mm
    height: float  # mm
    pcie_slots: int = 2

class Motherboard(PCComponent):
    socket: Socket
    chipset: str
    form_factor: FormFactor
    ram_type: RAMType
    max_ram: int  # GB
    ram_slots: int
    pcie_x16_slots: int
    pcie_x8_slots: int = 0
    pcie_x4_slots: int = 0
    pcie_x1_slots: int = 0

class RAM(PCComponent):
    memory_type: RAMType
    capacity: int  # GB
    speed: int  # MHz
    modules: int  # number of sticks
    cas_latency: Optional[str] = None

class Storage(PCComponent):
    capacity: int  # GB
    storage_type: str  # SSD, HDD, NVMe
    interface: str  # SATA, NVMe, etc.
    read_speed: Optional[int] = None  # MB/s
    write_speed: Optional[int] = None  # MB/s

class PSU(PCComponent):
    wattage: int
    efficiency: str  # 80+ Bronze, Gold, etc.
    modular: bool = False
    form_factor: str = "ATX"

class Case(PCComponent):
    form_factor: FormFactor
    max_gpu_length: float  # mm
    max_cpu_cooler_height: float  # mm
    drive_bays_25: int = 0  # 2.5" bays
    drive_bays_35: int = 0  # 3.5" bays

class Cooling(PCComponent):
    cooling_type: str  # Air, AIO, Custom Loop
    height: Optional[float] = None  # mm for air coolers
    radiator_size: Optional[int] = None  # mm for AIO
    compatible_sockets: List[Socket]

class UserRequirements(BaseModel):
    budget: float
    use_case: str  # Gaming, Productivity, Content Creation, etc.
    performance_target: str  # 1080p High, 1440p Ultra, 4K, etc.
    preferences: Dict[str, Any] = Field(default_factory=dict)
    required_components: List[ComponentType] = Field(default_factory=list)
    excluded_brands: List[str] = Field(default_factory=list)

class PCBuild(BaseModel):
    cpu: Optional[CPU] = None
    gpu: Optional[GPU] = None
    motherboard: Optional[Motherboard] = None
    ram: Optional[RAM] = None
    storage: List[Storage] = Field(default_factory=list)
    psu: Optional[PSU] = None
    case: Optional[Case] = None
    cooling: Optional[Cooling] = None
    total_cost: float = 0.0
    estimated_power_consumption: int = 0
    compatibility_issues: List[str] = Field(default_factory=list)
    performance_notes: List[str] = Field(default_factory=list)

class SearchResult(BaseModel):
    components: List[PCComponent]
    search_query: str
    timestamp: str
    source: str

class CompatibilityCheck(BaseModel):
    is_compatible: bool
    issues: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)

class AgentState(BaseModel):
    user_requirements: Optional[UserRequirements] = None
    current_build: PCBuild = Field(default_factory=PCBuild)
    search_results: List[SearchResult] = Field(default_factory=list)
    compatibility_check: Optional[CompatibilityCheck] = None
    iteration_count: int = 0
    max_iterations: int = 5
    status: str = "initialized"
    messages: List[str] = Field(default_factory=list)