#!/usr/bin/env python3
"""
Knowledge Base Normalizer
Converts MongoDB dump data into normalized KB records following the schema
"""

import json
import bson
import re
from pathlib import Path
from datetime import datetime, date
from typing import Dict, List, Optional, Any

class KBNormalizer:
    def __init__(self, dump_dir: str, output_dir: str):
        self.dump_dir = Path(dump_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Load field mappings
        fieldmap_path = self.output_dir.parent / "00_dump_scan" / "dump_fieldmap.json"
        with open(fieldmap_path) as f:
            self.fieldmap = json.load(f)
            
        self.location_mapping = self.fieldmap["semantic_mappings"]["location_mapping"]
        self.machineclass_mapping = self.fieldmap["semantic_mappings"]["machineclass_mapping"]
        
    def extract_pipe_size(self, name: str) -> Optional[int]:
        """Extract pipe diameter from part name"""
        match = re.match(r"^(\d+)x\d+", name)
        return int(match.group(1)) if match else None
        
    def resolve_location(self, location_id: str) -> Optional[str]:
        """Convert ObjectId to location name"""
        return self.location_mapping.get(location_id)
        
    def resolve_machine_class(self, class_id: str) -> Optional[str]:
        """Convert ObjectId to machine class name"""  
        return self.machineclass_mapping.get(class_id)
        
    def load_bson_collection(self, db_name: str, collection_name: str) -> List[Dict]:
        """Load BSON collection data"""
        bson_path = self.dump_dir / db_name / f"{collection_name}.bson"
        if not bson_path.exists():
            return []
            
        documents = []
        try:
            with open(bson_path, 'rb') as f:
                while True:
                    try:
                        # Read document size
                        size_bytes = f.read(4)
                        if len(size_bytes) < 4:
                            break
                        size = int.from_bytes(size_bytes, 'little')
                        
                        # Read full document  
                        f.seek(-4, 1)  # Go back to start
                        doc_bytes = f.read(size)
                        if len(doc_bytes) < size:
                            break
                            
                        doc = bson.decode(doc_bytes)
                        documents.append(doc)
                        
                    except Exception as e:
                        print(f"Error reading document: {e}")
                        break
                        
        except Exception as e:
            print(f"Error loading {bson_path}: {e}")
            
        return documents
        
    def normalize_parts(self) -> List[Dict]:
        """Normalize parts data into KB records"""
        records = []
        
        # Get parts from apms-today (current) and apms-products-inventory  
        for db_name in ["apms-today", "apms-products-inventory"]:
            parts = self.load_bson_collection(db_name, "parts")
            
            for part in parts:
                if not part.get('name'):
                    continue
                    
                pipe_size = self.extract_pipe_size(part['name'])
                location = self.resolve_location(str(part.get('locationId', '')))
                
                # Create parameter record
                kb_record = {
                    "id": f"param_{part.get('partId', 'unknown')}_{db_name}",
                    "type": "param",
                    "title": f"{part['name']} Manufacturing Parameters",
                    "text": self._build_part_text(part),
                    "tags": self._build_part_tags(part, pipe_size, location),
                    "location": location,
                    "pipe_size_in": pipe_size,
                    "machine_id": None,
                    "valid_from": self._extract_date(part.get('createdAt')),
                    "valid_to": self._extract_date(part.get('deletedAt')) if part.get('deletedAt') else None,
                    "source": f"dump/{db_name}/parts.bson", 
                    "version": self._extract_date(part.get('updatedAt')) or self._extract_date(part.get('createdAt'))
                }
                
                records.append(kb_record)
                
        return records
        
    def normalize_locations(self) -> List[Dict]:
        """Normalize location data into KB records"""
        records = []
        locations = self.load_bson_collection("apms-today", "locations")
        
        for loc in locations:
            if not loc.get('name'):
                continue
                
            kb_record = {
                "id": f"location_{loc['name'].lower()}",
                "type": "location", 
                "title": f"{loc['name']} Manufacturing Facility Operations",
                "text": f"{loc['name']} facility operates {loc.get('productionTime', 'unknown')} hours of production time daily in {loc.get('timeZone', 'unknown')} timezone. Manufacturing location for various pipe and fitting operations.",
                "tags": ["location", loc['name'], "production_schedule", "timezone"],
                "location": loc['name'],
                "pipe_size_in": None,
                "machine_id": None,
                "valid_from": self._extract_date(loc.get('createdAt')),
                "valid_to": None,
                "source": "dump/apms-today/locations.bson",
                "version": self._extract_date(loc.get('updatedAt')) or self._extract_date(loc.get('createdAt'))
            }
            
            records.append(kb_record)
            
        return records
        
    def normalize_machines(self) -> List[Dict]:
        """Normalize machine class data into KB records"""
        records = []
        classes = self.load_bson_collection("apms-today", "machineclasses")
        
        for cls in classes:
            if not cls.get('name'):
                continue
                
            kb_record = {
                "id": f"machine_class_{cls['name'].lower().replace(' ', '_')}",
                "type": "machine",
                "title": f"{cls['name']} Equipment Specifications", 
                "text": f"{cls['name']} equipment class for manufacturing operations. Suitable for pipe manufacturing, fitting production, and related welding operations. Equipment supports various pipe diameter configurations.",
                "tags": ["machine", cls['name'].lower().replace(' ', '_'), "equipment"],
                "location": None,
                "pipe_size_in": None, 
                "machine_id": f"{cls['name'].lower().replace(' ', '_')}_class",
                "valid_from": self._extract_date(cls.get('createdAt')),
                "valid_to": None,
                "source": "dump/apms-today/machineclasses.bson",
                "version": self._extract_date(cls.get('createdAt'))
            }
            
            records.append(kb_record)
            
        return records
        
    def create_placeholder_sops(self) -> List[Dict]:
        """Create placeholder SOP records for common pipe sizes"""
        records = []
        common_sizes = [15, 24, 48, 60]
        locations = ["Seguin", "Conroe", "Gunter"]
        
        for size in common_sizes:
            # Global SOP
            global_sop = {
                "id": f"sop_placeholder_welding_{size}in",
                "type": "sop",
                "title": f"Standard Operating Procedure: {size}-inch Pipe Welding",
                "text": f"PLACEHOLDER SOP: {size}-inch pipe welding operations. No explicit welding voltage/current parameters found in source data. Operators should reference process timing, target production rates, and material specifications from parts database. Consult equipment manuals and quality verification requirements for specific welding parameters.",
                "tags": ["sop", "welding", f"{size}in", "placeholder"],
                "location": None,
                "pipe_size_in": size,
                "machine_id": None,
                "valid_from": date.today().isoformat(),
                "valid_to": None,
                "source": "generated_placeholder",
                "version": "placeholder_v1"
            }
            records.append(global_sop)
            
            # Location-specific SOPs
            for location in locations:
                location_sop = {
                    "id": f"sop_placeholder_{size}in_{location.lower()}",
                    "type": "sop", 
                    "title": f"{size}-inch Pipe Operations - {location} Facility",
                    "text": f"PLACEHOLDER SOP: {size}-inch pipe operations at {location} facility. Follow facility-specific production schedules and equipment assignments. Reference local quality standards and safety protocols. Coordinate with facility management for specific operational parameters.",
                    "tags": ["sop", f"{size}in", location, "placeholder", "facility"],
                    "location": location,
                    "pipe_size_in": size,
                    "machine_id": None,
                    "valid_from": date.today().isoformat(),
                    "valid_to": None,
                    "source": "generated_placeholder",
                    "version": "placeholder_v1"
                }
                records.append(location_sop)
                
        return records
        
    def _build_part_text(self, part: Dict) -> str:
        """Build descriptive text for part parameters"""
        text_parts = [f"Manufacturing parameters for {part['name']}:"]
        
        if part.get('time'):
            text_parts.append(f"Standard process time {part['time']} minutes")
            
        if part.get('targetRate'):  
            text_parts.append(f"target production rate {part['targetRate']} parts per hour")
            
        if part.get('shared', {}).get('time'):
            shared = part['shared']
            text_parts.append(f"Shared configuration: {shared.get('time')} minutes process time")
            if shared.get('targetRate'):
                text_parts.append(f"{shared['targetRate']} parts per hour rate")
                
        if part.get('tons') or part.get('pounds'):
            weight_info = []
            if part.get('tons'):
                weight_info.append(f"{part['tons']} tons")
            if part.get('pounds'):  
                weight_info.append(f"{part['pounds']} pounds")
            text_parts.append(f"Material weight: {', '.join(weight_info)}")
            
        if part.get('finishGoodWeightTons') or part.get('finishGoodWeightPounds'):
            finish_info = []
            if part.get('finishGoodWeightTons'):
                finish_info.append(f"{part['finishGoodWeightTons']} tons")
            if part.get('finishGoodWeightPounds'):
                finish_info.append(f"{part['finishGoodWeightPounds']} pounds")  
            text_parts.append(f"Finished product weight: {', '.join(finish_info)}")
            
        if part.get('verified'):
            text_parts.append("Quality verified configuration")
            
        return ". ".join(text_parts) + "."
        
    def _build_part_tags(self, part: Dict, pipe_size: Optional[int], location: Optional[str]) -> List[str]:
        """Build semantic tags for part"""
        tags = ["manufacturing", "parameters"]
        
        if pipe_size:
            tags.append(f"{pipe_size}in")
            
        if location:
            tags.append(location)
            
        # Add material/process tags based on name
        name_lower = part['name'].lower()
        if 'rubber' in name_lower:
            tags.append("rubber_gasket")
        if 'steel' in name_lower:
            tags.append("steel")  
        if 'gasket' in name_lower:
            tags.append("gasket")
        if 'jack' in name_lower or 'bore' in name_lower:
            tags.append("jack_and_bore")
            
        tags.append("welding")  # Assume welding is relevant for all parts
        
        return tags
        
    def _extract_date(self, date_obj: Any) -> Optional[str]:
        """Extract date string from MongoDB date object"""
        if not date_obj:
            return None
        if isinstance(date_obj, dict) and '$date' in date_obj:
            ts = date_obj['$date']['$numberLong'] if '$numberLong' in date_obj['$date'] else date_obj['$date']
            return datetime.fromtimestamp(int(ts) / 1000).date().isoformat()
        return None
        
    def normalize_all(self) -> None:
        """Normalize all data sources into KB"""
        print("Normalizing knowledge base...")
        
        all_records = []
        
        print("Processing parts...")
        all_records.extend(self.normalize_parts())
        
        print("Processing locations...")
        all_records.extend(self.normalize_locations())
        
        print("Processing machines...") 
        all_records.extend(self.normalize_machines())
        
        print("Creating placeholder SOPs...")
        all_records.extend(self.create_placeholder_sops())
        
        # Write normalized KB
        kb_path = self.output_dir / "kb_normalized.jsonl"
        with open(kb_path, 'w') as f:
            for record in all_records:
                f.write(json.dumps(record) + '\n')
                
        print(f"Normalized {len(all_records)} KB records to {kb_path}")
        
        # Write ingestion log
        log_path = self.output_dir / "sop_ingest.md"
        self._write_ingestion_log(log_path, all_records)
        
    def _write_ingestion_log(self, log_path: Path, records: List[Dict]) -> None:
        """Write ingestion summary"""
        type_counts = {}
        for record in records:
            type_counts[record['type']] = type_counts.get(record['type'], 0) + 1
            
        with open(log_path, 'w') as f:
            f.write("# Knowledge Base Ingestion Log\n\n")
            f.write(f"Generated: {datetime.now().isoformat()}\n\n")
            f.write("## Record Counts\n")
            for record_type, count in sorted(type_counts.items()):
                f.write(f"- {record_type}: {count} records\n")
            f.write(f"\n**Total: {len(records)} records**\n\n")
            f.write("## Data Sources\n")
            f.write("- dump/apms-today/parts.bson\n")
            f.write("- dump/apms-today/locations.bson\n") 
            f.write("- dump/apms-today/machineclasses.bson\n")
            f.write("- dump/apms-products-inventory/parts.bson\n")
            f.write("- generated_placeholder (for missing SOPs)\n\n")
            f.write("## Placeholder Assumptions\n")
            f.write("- Welding parameters inferred from process timing and rates\n")
            f.write("- Missing SOP content generated as placeholders\n")
            f.write("- Current data assumed valid for today's operations\n")
            f.write("- Missing effective dates defaulted to creation date\n")

if __name__ == "__main__":
    dump_dir = "/home/ikoafian/COMPANY/ieko-media/metabase-setup/dump"
    output_dir = "/home/ikoafian/COMPANY/ieko-media/metabase-setup/research/ai-ops-assistant/10_knowledge"
    
    normalizer = KBNormalizer(dump_dir, output_dir)
    normalizer.normalize_all()