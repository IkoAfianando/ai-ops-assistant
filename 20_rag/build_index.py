#!/usr/bin/env python3
"""
Simple Local Knowledge Base Index Builder
Creates keyword and semantic search indices for local retrieval
"""

import json
import pickle
from pathlib import Path
from typing import List, Dict, Set, Optional
from collections import defaultdict, Counter
import re

class LocalIndexBuilder:
    def __init__(self, kb_path: str, index_dir: str):
        self.kb_path = Path(kb_path)
        self.index_dir = Path(index_dir)
        self.index_dir.mkdir(exist_ok=True)
        
        # Load KB records
        self.records = self._load_kb()
        print(f"Loaded {len(self.records)} KB records")
        
    def _load_kb(self) -> List[Dict]:
        """Load KB records from JSONL"""
        records = []
        with open(self.kb_path) as f:
            for line in f:
                records.append(json.loads(line.strip()))
        return records
        
    def _tokenize(self, text: str) -> List[str]:
        """Simple tokenization for keyword search"""
        # Convert to lowercase, split on non-alphanumeric
        tokens = re.findall(r'\b\w+\b', text.lower())
        return [token for token in tokens if len(token) > 2]  # Filter short tokens
        
    def build_keyword_index(self) -> None:
        """Build inverted keyword index"""
        print("Building keyword index...")
        
        # Inverted index: term -> set of record IDs
        keyword_index = defaultdict(set)
        
        # Document frequencies for scoring
        doc_frequencies = Counter()
        
        for record in self.records:
            record_id = record['id']
            
            # Index title and text content
            content = f"{record['title']} {record['text']}"
            tokens = self._tokenize(content)
            
            # Add tokens to index
            unique_tokens = set(tokens)
            for token in unique_tokens:
                keyword_index[token].add(record_id)
                doc_frequencies[token] += 1
                
            # Index tags separately (exact matches)
            for tag in record['tags']:
                keyword_index[tag.lower()].add(record_id)
                doc_frequencies[tag.lower()] += 1
                
        # Convert sets to lists for serialization
        keyword_index = {term: list(docs) for term, docs in keyword_index.items()}
        
        # Save index
        index_path = self.index_dir / "keyword_index.pkl"
        with open(index_path, 'wb') as f:
            pickle.dump({
                'index': keyword_index,
                'doc_frequencies': dict(doc_frequencies),
                'total_docs': len(self.records)
            }, f)
            
        print(f"Keyword index saved: {len(keyword_index)} terms")
        
    def build_filter_indices(self) -> None:
        """Build indices for structured filters"""
        print("Building filter indices...")
        
        indices = {
            'by_type': defaultdict(list),
            'by_location': defaultdict(list), 
            'by_pipe_size': defaultdict(list),
            'by_tags': defaultdict(list),
            'by_valid_date': []
        }
        
        for record in self.records:
            record_id = record['id']
            
            # Type index
            indices['by_type'][record['type']].append(record_id)
            
            # Location index  
            if record.get('location'):
                indices['by_location'][record['location']].append(record_id)
                
            # Pipe size index
            if record.get('pipe_size_in'):
                indices['by_pipe_size'][record['pipe_size_in']].append(record_id)
                
            # Tag index
            for tag in record['tags']:
                indices['by_tags'][tag].append(record_id)
                
            # Valid date tracking
            indices['by_valid_date'].append({
                'id': record_id,
                'valid_from': record.get('valid_from'),
                'valid_to': record.get('valid_to')
            })
            
        # Convert defaultdicts to regular dicts
        indices = {k: dict(v) if isinstance(v, defaultdict) else v 
                  for k, v in indices.items()}
        
        # Save filter indices
        filter_path = self.index_dir / "filter_indices.pkl"
        with open(filter_path, 'wb') as f:
            pickle.dump(indices, f)
            
        print(f"Filter indices saved: {sum(len(idx) for idx in indices.values() if isinstance(idx, dict))} total entries")
        
    def build_record_lookup(self) -> None:
        """Build fast record lookup by ID"""
        print("Building record lookup...")
        
        lookup = {record['id']: record for record in self.records}
        
        lookup_path = self.index_dir / "record_lookup.pkl"
        with open(lookup_path, 'wb') as f:
            pickle.dump(lookup, f)
            
        print(f"Record lookup saved: {len(lookup)} records")
        
    def create_sample_queries(self) -> None:
        """Create sample query examples"""
        print("Creating sample queries...")
        
        # Extract some real examples from data
        samples = []
        
        # Find parts with pipe sizes
        pipe_parts = [r for r in self.records if r.get('pipe_size_in') and r['type'] == 'param']
        if pipe_parts:
            sample_part = pipe_parts[0]
            samples.append({
                'query': f"What's today's welding parameter for {sample_part['pipe_size_in']}-inch pipe in {sample_part.get('location', 'Seguin')}?",
                'expected_filters': {
                    'pipe_size_in': sample_part['pipe_size_in'],
                    'location': sample_part.get('location', 'Seguin'),
                    'type': 'param'
                }
            })
            
        # Location-specific queries
        locations = set(r['location'] for r in self.records if r.get('location'))
        for location in list(locations)[:2]:  # First 2 locations
            samples.append({
                'query': f"Show me production parameters for {location} facility",
                'expected_filters': {
                    'location': location,
                    'type': ['param', 'location']
                }
            })
            
        # Equipment queries  
        samples.append({
            'query': "What welding equipment is available for radial press operations?",
            'expected_filters': {
                'tags': ['radial_press', 'welding'],
                'type': ['machine', 'param']
            }
        })
        
        # Save sample queries
        samples_path = self.index_dir / "sample_queries.json"
        with open(samples_path, 'w') as f:
            json.dump(samples, f, indent=2)
            
        print(f"Sample queries saved: {len(samples)} examples")
        
    def build_all(self) -> None:
        """Build all indices"""
        self.build_keyword_index()
        self.build_filter_indices()
        self.build_record_lookup()
        self.create_sample_queries()
        
        # Create index metadata
        metadata = {
            'total_records': len(self.records),
            'record_types': list(set(r['type'] for r in self.records)),
            'locations': list(set(r['location'] for r in self.records if r.get('location'))),
            'pipe_sizes': list(set(r['pipe_size_in'] for r in self.records if r.get('pipe_size_in'))),
            'build_timestamp': json.dumps(None, default=str),  # Will be set by datetime
            'kb_source': str(self.kb_path)
        }
        
        # Save metadata
        meta_path = self.index_dir / "index_metadata.json"  
        with open(meta_path, 'w') as f:
            json.dump(metadata, f, indent=2)
            
        print("\n=== Index Build Complete ===")
        print(f"Total records indexed: {metadata['total_records']}")
        print(f"Record types: {', '.join(metadata['record_types'])}")
        print(f"Locations: {', '.join(metadata['locations'])}")
        print(f"Pipe sizes: {sorted(metadata['pipe_sizes'])}")
        
if __name__ == "__main__":
    kb_path = "/home/ikoafian/COMPANY/ieko-media/metabase-setup/research/ai-ops-assistant/10_knowledge/kb_normalized.jsonl"
    index_dir = "/home/ikoafian/COMPANY/ieko-media/metabase-setup/research/ai-ops-assistant/20_rag"
    
    builder = LocalIndexBuilder(kb_path, index_dir)
    builder.build_all()