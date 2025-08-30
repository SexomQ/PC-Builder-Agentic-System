from typing import List, Tuple
from models import PCBuild, Socket, RAMType, FormFactor, CompatibilityCheck

class CompatibilityRules:
    
    @staticmethod
    def check_cpu_motherboard_compatibility(build: PCBuild) -> List[str]:
        issues = []
        if build.cpu and build.motherboard:
            if build.cpu.socket != build.motherboard.socket:
                issues.append(f"CPU socket {build.cpu.socket} is not compatible with motherboard socket {build.motherboard.socket}")
        return issues
    
    @staticmethod
    def check_ram_motherboard_compatibility(build: PCBuild) -> List[str]:
        issues = []
        if build.ram and build.motherboard:
            if build.ram.memory_type != build.motherboard.ram_type:
                issues.append(f"RAM type {build.ram.memory_type} is not compatible with motherboard RAM type {build.motherboard.ram_type}")
            
            if build.ram.capacity > build.motherboard.max_ram:
                issues.append(f"RAM capacity {build.ram.capacity}GB exceeds motherboard maximum {build.motherboard.max_ram}GB")
            
            if build.ram.modules > build.motherboard.ram_slots:
                issues.append(f"RAM modules ({build.ram.modules}) exceed available motherboard slots ({build.motherboard.ram_slots})")
        
        return issues
    
    @staticmethod
    def check_gpu_case_clearance(build: PCBuild) -> List[str]:
        issues = []
        if build.gpu and build.case:
            if build.gpu.length > build.case.max_gpu_length:
                issues.append(f"GPU length ({build.gpu.length}mm) exceeds case clearance ({build.case.max_gpu_length}mm)")
        return issues
    
    @staticmethod
    def check_cooling_case_clearance(build: PCBuild) -> List[str]:
        issues = []
        if build.cooling and build.case and build.cooling.height:
            if build.cooling.height > build.case.max_cpu_cooler_height:
                issues.append(f"CPU cooler height ({build.cooling.height}mm) exceeds case clearance ({build.case.max_cpu_cooler_height}mm)")
        return issues
    
    @staticmethod
    def check_cooling_socket_compatibility(build: PCBuild) -> List[str]:
        issues = []
        if build.cpu and build.cooling:
            if build.cpu.socket not in build.cooling.compatible_sockets:
                issues.append(f"CPU cooler is not compatible with CPU socket {build.cpu.socket}")
        return issues
    
    @staticmethod
    def calculate_power_consumption(build: PCBuild) -> int:
        total_power = 0
        
        if build.cpu:
            total_power += build.cpu.tdp
        
        if build.gpu:
            total_power += build.gpu.power_consumption
        
        # Motherboard, RAM, storage estimated consumption
        if build.motherboard:
            total_power += 50  # Estimated motherboard consumption
        
        if build.ram:
            total_power += build.ram.modules * 5  # ~5W per module
        
        for storage in build.storage:
            if "SSD" in storage.storage_type or "NVMe" in storage.storage_type:
                total_power += 5
            else:  # HDD
                total_power += 10
        
        # Add 10% headroom for other components
        total_power = int(total_power * 1.1)
        
        return total_power
    
    @staticmethod
    def check_psu_capacity(build: PCBuild) -> List[str]:
        issues = []
        warnings = []
        
        if build.psu:
            estimated_consumption = CompatibilityRules.calculate_power_consumption(build)
            
            if build.psu.wattage < estimated_consumption:
                issues.append(f"PSU capacity ({build.psu.wattage}W) is insufficient for estimated consumption ({estimated_consumption}W)")
            elif build.psu.wattage < estimated_consumption * 1.2:
                warnings.append(f"PSU capacity ({build.psu.wattage}W) provides limited headroom for estimated consumption ({estimated_consumption}W). Consider higher wattage.")
        
        return issues
    
    @staticmethod
    def check_motherboard_form_factor_compatibility(build: PCBuild) -> List[str]:
        issues = []
        
        if build.motherboard and build.case:
            # Define form factor compatibility
            case_motherboard_compat = {
                FormFactor.E_ATX: [FormFactor.E_ATX],
                FormFactor.ATX: [FormFactor.ATX, FormFactor.MICRO_ATX, FormFactor.MINI_ITX],
                FormFactor.MICRO_ATX: [FormFactor.MICRO_ATX, FormFactor.MINI_ITX],
                FormFactor.MINI_ITX: [FormFactor.MINI_ITX]
            }
            
            compatible_motherboards = case_motherboard_compat.get(build.case.form_factor, [])
            if build.motherboard.form_factor not in compatible_motherboards:
                issues.append(f"Motherboard form factor {build.motherboard.form_factor} is not compatible with case form factor {build.case.form_factor}")
        
        return issues
    
    @staticmethod
    def check_gpu_motherboard_slots(build: PCBuild) -> List[str]:
        issues = []
        warnings = []
        
        if build.gpu and build.motherboard:
            if build.motherboard.pcie_x16_slots < 1:
                issues.append("Motherboard has no PCIe x16 slots for GPU")
            elif build.gpu.pcie_slots > 2 and build.motherboard.pcie_x16_slots < 2:
                warnings.append("High-end GPU may benefit from additional PCIe slots for optimal airflow")
        
        return issues
    
    @staticmethod
    def perform_full_compatibility_check(build: PCBuild) -> CompatibilityCheck:
        all_issues = []
        all_warnings = []
        suggestions = []
        
        # Run all compatibility checks
        all_issues.extend(CompatibilityRules.check_cpu_motherboard_compatibility(build))
        all_issues.extend(CompatibilityRules.check_ram_motherboard_compatibility(build))
        all_issues.extend(CompatibilityRules.check_gpu_case_clearance(build))
        all_issues.extend(CompatibilityRules.check_cooling_case_clearance(build))
        all_issues.extend(CompatibilityRules.check_cooling_socket_compatibility(build))
        all_issues.extend(CompatibilityRules.check_psu_capacity(build))
        all_issues.extend(CompatibilityRules.check_motherboard_form_factor_compatibility(build))
        all_issues.extend(CompatibilityRules.check_gpu_motherboard_slots(build))
        
        # Calculate power consumption and update build
        build.estimated_power_consumption = CompatibilityRules.calculate_power_consumption(build)
        
        # Add performance suggestions
        if build.gpu and build.cpu:
            suggestions.append("Consider checking CPU-GPU bottleneck compatibility for optimal performance")
        
        if build.ram and build.ram.capacity < 16:
            suggestions.append("Consider 16GB+ RAM for modern gaming and productivity applications")
        
        is_compatible = len(all_issues) == 0
        
        return CompatibilityCheck(
            is_compatible=is_compatible,
            issues=all_issues,
            warnings=all_warnings,
            suggestions=suggestions
        )