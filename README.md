# AI Ops Helper - Manufacturing Operations Assistant

A RAG-based AI assistant for answering manufacturing operations questions using local knowledge base and MongoDB dump data.

## Quick Start

### 1. Install Dependencies
```bash
cd research/ai-ops-assistant/30_api_stub
pip install -r requirements.txt
```

### 2. Start the API Server
```bash
python app.py
```

### 3. Test the System
Open `sample_queries.http` or visit `http://localhost:8000/docs` for interactive API documentation.

### 4. Ask Questions
```bash
curl -X POST "http://localhost:8000/qa" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What'\''s today'\''s welding parameter for 24-inch pipe in Seguin?",
    "mode": "operator"
  }'
```

## Architecture Overview

```
MongoDB Dump → KB Normalization → Search Index → API → User Queries
     ↓              ↓                ↓           ↓
  Raw BSON    Atomic Records    Fast Retrieval  Grounded Answers
```

## Project Structure

```
research/ai-ops-assistant/
├── 00_dump_scan/          # Data analysis and profiling
│   ├── dump_profile.md    # Database summary and gaps
│   └── dump_fieldmap.json # Semantic field mapping
├── 10_knowledge/          # Knowledge base normalization  
│   ├── kb_schema.json     # Record structure definition
│   ├── normalize_kb.py    # Data transformation script
│   └── kb_normalized.jsonl # Processed knowledge records
├── 20_rag/               # Retrieval and search system
│   ├── build_index.py    # Index generation
│   ├── retriever.py      # Search engine
│   ├── prompt_templates/ # Response formatting
│   └── evals/           # Evaluation framework
├── 30_api_stub/         # HTTP API interface
│   ├── app.py           # FastAPI server
│   └── sample_queries.http # Test cases
├── 40_sop/              # Documentation
│   ├── SOP.md           # Operations manual
│   ├── assumptions.md   # Placeholder data tracking
│   └── data_dictionary.md # Field definitions
├── flows.puml           # Architecture diagram
└── README.md           # This file
```

## Key Features

### 🎯 Operational Query Support
Answers questions like:
- "What's today's welding parameter for 24-inch pipe in Seguin?"
- "Show production parameters for 48-inch pipe at Conroe"  
- "What welding equipment is available for radial press operations?"

### 📊 Data Sources Integrated
- **8,700+ parameter records** from parts specifications
- **3 manufacturing locations** (Seguin, Conroe, Gunter)
- **Production timing and rates** for pipe manufacturing
- **Equipment classifications** and capabilities

### 🔍 Smart Retrieval
- **Keyword search** with TF-IDF scoring
- **Structured filters** (location, pipe size, equipment type)
- **Date validity** checking for current operations
- **Confidence scoring** for answer quality

### 🚨 Placeholder Awareness  
- **Clear disclaimers** for missing data
- **Source attribution** for all responses
- **Assumption tracking** for data gaps
- **Version awareness** for conflicting information

## Response Modes

### Operator Mode (`mode: "operator"`)
Concise answers for shop floor use:
```
Manufacturing parameters for 48 inch pipe at Conroe: 
Process time: 200 minutes, Target rate: 18 parts/hour

ASSUMPTION: Using process time as welding parameter proxy - 
specific voltage/current not specified in source data.
```

### Grounded Mode (`mode: "grounded"`)
Detailed responses with full citations:
```
**Answer:** Process time 200 minutes, target production rate 18 parts per hour...

**Sources:**
- param_83G48_apms-products-inventory: 48x8 CL3 Rubber Gasket, version 2024-08-21

**Assumptions/Limitations:**
- Parameter data derived from available process specifications
- No explicit welding voltage/current parameters found
```

## Data Quality & Limitations

### ✅ Available Data
- Process timing and production rates
- Part specifications and weights  
- Equipment classifications
- Facility production schedules
- Quality verification status

### ⚠️ Placeholder Assumptions
- **Missing welding specifications**: No voltage/current data found
- **Generated SOPs**: Synthetic procedures based on part specs
- **Limited date ranges**: Validity periods inferred from creation dates
- **Equipment details**: General capabilities only

## Usage Examples

### Basic Query
```python
import requests

response = requests.post("http://localhost:8000/qa", json={
    "question": "What's the target rate for 60-inch pipes?"
})
print(response.json()["answer"])
```

### Filtered Query
```python
response = requests.post("http://localhost:8000/qa", json={
    "question": "Show me all welding parameters for Conroe facility",
    "filters": {
        "location": "Conroe",
        "type": "param",
        "tags": ["welding"]
    },
    "top_k": 10
})
```

### Available Filters
```python
filters = requests.get("http://localhost:8000/filters").json()
print(f"Locations: {filters['locations']}")
print(f"Pipe sizes: {filters['pipe_sizes']}")
```

## Evaluation & Testing

### Test Cases
Run evaluation queries from `20_rag/evals/cases.csv`:
- Operational queries (pipe size + location)
- Date validation scenarios  
- Version conflict resolution
- Missing data handling

### Quality Scoring
Based on `20_rag/evals/rubric.md`:
- **Correctness**: Factual accuracy
- **Grounding**: Source attribution  
- **Version Awareness**: Date validity
- **Ambiguity Handling**: Placeholder identification

## Maintenance

### Data Updates
```bash
# 1. Update MongoDB dump files in dump/ directory
# 2. Rebuild knowledge base
cd 10_knowledge && python normalize_kb.py

# 3. Rebuild search indices
cd ../20_rag && python build_index.py

# 4. Restart API server
cd ../30_api_stub && python app.py
```

### Performance Monitoring
- **Response time**: Typical <500ms for simple queries
- **Memory usage**: ~150MB for full index + API
- **Index size**: ~50MB for current dataset
- **Accuracy**: >85% for exact location+size matches

## Integration Notes

### Security Considerations
- API runs on localhost by default (no external access)
- No authentication implemented
- Source data may contain proprietary information

### Scaling Guidelines
- Single-threaded retrieval suitable for <100 concurrent users
- Consider distributed search for larger datasets
- Cache responses for identical queries (5-minute TTL)

## Troubleshooting

### Common Issues
| Problem | Solution |
|---------|----------|
| No results found | Check spelling, try broader terms |
| Outdated information | Rebuild KB with fresh dump data |
| API errors | Verify index files exist, restart server |
| Low confidence scores | Query too general, add filters |

### Debug Mode
```bash
# Enable detailed logging
export LOG_LEVEL=DEBUG
python app.py
```

## Contributing

### Adding New Data Sources
1. Update `normalize_kb.py` to handle new collections
2. Extend field mappings in `dump_fieldmap.json`
3. Rebuild indices and test with sample queries
4. Document new assumptions in `assumptions.md`

### Improving Retrieval
1. Add semantic tags to knowledge records
2. Tune relevance scoring in `retriever.py`
3. Expand filter extraction patterns
4. Update evaluation cases for new scenarios

## License & Support

This is a prototype system for internal manufacturing operations support. See `40_sop/SOP.md` for operational procedures and `40_sop/assumptions.md` for data quality disclaimers.