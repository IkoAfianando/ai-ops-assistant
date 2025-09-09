#!/usr/bin/env python3
"""
Local Knowledge Base Retriever
Implements top-k retrieval with filters for manufacturing operations queries
"""

import json
import pickle
import re
from pathlib import Path
from typing import List, Dict, Optional, Set, Union
from datetime import datetime, date
from collections import Counter

class LocalRetriever:
    def __init__(self, index_dir: str):
        self.index_dir = Path(index_dir)
        self._load_indices()
        
    def _load_indices(self) -> None:
        """Load all prebuilt indices"""
        # Keyword index
        with open(self.index_dir / "keyword_index.pkl", 'rb') as f:
            keyword_data = pickle.load(f)
            self.keyword_index = keyword_data['index']
            self.doc_frequencies = keyword_data['doc_frequencies']
            self.total_docs = keyword_data['total_docs']
            
        # Filter indices
        with open(self.index_dir / "filter_indices.pkl", 'rb') as f:
            self.filter_indices = pickle.load(f)
            
        # Record lookup
        with open(self.index_dir / "record_lookup.pkl", 'rb') as f:
            self.record_lookup = pickle.load(f)
            
        print(f"Loaded indices: {len(self.record_lookup)} records, {len(self.keyword_index)} terms")
        
    def _tokenize(self, text: str) -> List[str]:
        """Tokenize query text"""
        tokens = re.findall(r'\b\w+\b', text.lower())
        return [token for token in tokens if len(token) > 2]
        
    def _extract_filters_from_query(self, query: str) -> Dict:
        """Extract structured filters from natural language query"""
        filters = {}
        
        # Extract pipe size
        pipe_match = re.search(r'(\d+)[\s-]*inch', query.lower())
        if pipe_match:
            filters['pipe_size_in'] = int(pipe_match.group(1))
            
        # Extract location
        locations = ['seguin', 'conroe', 'gunter']
        for location in locations:
            if location in query.lower():
                filters['location'] = location.capitalize()
                break
                
        # Extract operation type
        if 'welding' in query.lower() or 'weld' in query.lower():
            filters['tags'] = filters.get('tags', []) + ['welding']
            
        if 'parameter' in query.lower() or 'param' in query.lower():
            filters['type'] = ['param']
            
        if 'machine' in query.lower() or 'equipment' in query.lower():
            filters['type'] = filters.get('type', []) + ['machine']
            
        if 'sop' in query.lower() or 'procedure' in query.lower():
            filters['type'] = filters.get('type', []) + ['sop']
            
        # Handle "today" references
        if 'today' in query.lower():
            filters['valid_today'] = True
            
        return filters
        
    def _apply_filters(self, candidate_ids: Set[str], filters: Dict) -> Set[str]:
        """Apply structured filters to candidate set"""
        if not filters:
            return candidate_ids
            
        filtered_ids = candidate_ids.copy()
        
        # Type filter
        if 'type' in filters:
            type_filter = filters['type'] if isinstance(filters['type'], list) else [filters['type']]
            type_matches = set()
            for record_type in type_filter:
                type_matches.update(self.filter_indices['by_type'].get(record_type, []))
            filtered_ids &= type_matches
            
        # Location filter
        if 'location' in filters:
            location_matches = set(self.filter_indices['by_location'].get(filters['location'], []))
            # Also include location-agnostic records (None location)
            global_records = {rid for rid, record in self.record_lookup.items() 
                            if record.get('location') is None}
            location_matches.update(global_records)
            filtered_ids &= location_matches
            
        # Pipe size filter  
        if 'pipe_size_in' in filters:
            pipe_matches = set(self.filter_indices['by_pipe_size'].get(filters['pipe_size_in'], []))
            # Also include size-agnostic records
            general_records = {rid for rid, record in self.record_lookup.items()
                             if record.get('pipe_size_in') is None}
            pipe_matches.update(general_records)
            filtered_ids &= pipe_matches
            
        # Tag filter
        if 'tags' in filters:
            tag_filter = filters['tags'] if isinstance(filters['tags'], list) else [filters['tags']]
            tag_matches = set()
            for tag in tag_filter:
                tag_matches.update(self.filter_indices['by_tags'].get(tag, []))
            filtered_ids &= tag_matches
            
        # Date validity filter
        if filters.get('valid_today'):
            today = date.today().isoformat()
            valid_ids = set()
            for record_info in self.filter_indices['by_valid_date']:
                rid = record_info['id']
                if rid not in filtered_ids:
                    continue
                    
                valid_from = record_info.get('valid_from')
                valid_to = record_info.get('valid_to')
                
                # Check if valid today
                is_valid = True
                if valid_from and valid_from > today:
                    is_valid = False
                if valid_to and valid_to < today:
                    is_valid = False
                    
                if is_valid:
                    valid_ids.add(rid)
                    
            filtered_ids &= valid_ids
            
        return filtered_ids
        
    def _keyword_search(self, query: str, max_results: int = 100) -> List[str]:
        """Perform keyword search with TF-IDF-like scoring"""
        tokens = self._tokenize(query)
        if not tokens:
            return []
            
        # Get candidate documents
        candidate_scores = Counter()
        
        for token in tokens:
            if token in self.keyword_index:
                docs = self.keyword_index[token]
                # Simple scoring: inverse document frequency
                idf = len(self.record_lookup) / max(1, self.doc_frequencies.get(token, 1))
                for doc_id in docs:
                    candidate_scores[doc_id] += idf
                    
        # Sort by score and return top results
        top_candidates = [doc_id for doc_id, _ in candidate_scores.most_common(max_results)]
        return top_candidates
        
    def retrieve(self, query: str, top_k: int = 5, filters: Optional[Dict] = None) -> List[Dict]:
        """Main retrieval method"""
        # Extract filters from query if not provided
        if filters is None:
            filters = self._extract_filters_from_query(query)
            
        # Keyword search for candidates
        candidate_ids = set(self._keyword_search(query, max_results=200))
        
        # If no keyword matches, fall back to filter-only search
        if not candidate_ids:
            if filters:
                # Start with all records and apply filters
                candidate_ids = set(self.record_lookup.keys())
            else:
                return []
                
        # Apply filters
        filtered_ids = self._apply_filters(candidate_ids, filters)
        
        # If still no results, relax some filters
        if not filtered_ids and filters:
            # Try without location filter first
            relaxed_filters = filters.copy()
            if 'location' in relaxed_filters:
                del relaxed_filters['location']
                filtered_ids = self._apply_filters(candidate_ids, relaxed_filters)
                
        # Convert to records and sort by relevance
        results = []
        for record_id in filtered_ids:
            if record_id in self.record_lookup:
                record = self.record_lookup[record_id].copy()
                record['relevance_score'] = self._calculate_relevance(record, query, filters)
                results.append(record)
                
        # Sort by relevance and return top-k
        results.sort(key=lambda x: x['relevance_score'], reverse=True)
        return results[:top_k]
        
    def _calculate_relevance(self, record: Dict, query: str, filters: Dict) -> float:
        """Calculate relevance score for ranking"""
        score = 0.0
        query_lower = query.lower()
        
        # Text matching
        title_matches = len(re.findall(r'\b' + re.escape(query_lower) + r'\b', record['title'].lower()))
        text_matches = len(re.findall(r'\b' + re.escape(query_lower) + r'\b', record['text'].lower()))
        score += title_matches * 2.0 + text_matches * 1.0
        
        # Filter matching bonuses
        if filters.get('pipe_size_in') == record.get('pipe_size_in'):
            score += 3.0
        if filters.get('location') == record.get('location'):
            score += 2.0
        if filters.get('type') and record['type'] in (filters['type'] if isinstance(filters['type'], list) else [filters['type']]):
            score += 1.5
            
        # Tag matching
        if 'tags' in filters:
            filter_tags = filters['tags'] if isinstance(filters['tags'], list) else [filters['tags']]
            tag_matches = len(set(filter_tags) & set(record['tags']))
            score += tag_matches * 1.0
            
        # Prefer verified/recent records
        if record.get('verified'):
            score += 0.5
        if record.get('valid_to') is None:  # Still valid
            score += 0.3
            
        # Type preferences for operational queries
        if 'welding' in query_lower or 'parameter' in query_lower:
            if record['type'] == 'param':
                score += 2.0
            elif record['type'] == 'sop':
                score += 1.0
                
        return score
        
    def get_record_by_id(self, record_id: str) -> Optional[Dict]:
        """Get specific record by ID"""
        return self.record_lookup.get(record_id)
        
    def list_available_filters(self) -> Dict:
        """Get available filter values"""
        return {
            'types': list(self.filter_indices['by_type'].keys()),
            'locations': list(self.filter_indices['by_location'].keys()),
            'pipe_sizes': sorted(self.filter_indices['by_pipe_size'].keys()),
            'tags': list(self.filter_indices['by_tags'].keys())
        }

def test_retriever():
    """Test the retriever with sample queries"""
    retriever = LocalRetriever("/home/ikoafian/COMPANY/ieko-media/metabase-setup/research/ai-ops-assistant/20_rag")
    
    test_queries = [
        "What's today's welding parameter for 24-inch pipe in Seguin?",
        "Show production parameters for 48-inch pipe at Conroe",
        "What welding equipment is available for radial press operations?",
        "Standard operating procedure for Gunter facility"
    ]
    
    print("=== Testing Retriever ===\n")
    
    for query in test_queries:
        print(f"Query: {query}")
        results = retriever.retrieve(query, top_k=3)
        
        if results:
            print(f"Found {len(results)} results:")
            for i, result in enumerate(results, 1):
                print(f"  {i}. {result['title']} (score: {result.get('relevance_score', 0):.2f})")
                print(f"     Type: {result['type']}, Location: {result.get('location', 'Any')}")
                print(f"     Pipe size: {result.get('pipe_size_in', 'Any')} inches")
        else:
            print("No results found")
            
        print()

if __name__ == "__main__":
    test_retriever()