# AI Ops Assistant - Standard Operating Procedure

## Overview
This document describes how to operate, maintain, and update the AI Ops Assistant for manufacturing operations Q&A.

## System Components

### 1. Knowledge Base (`10_knowledge/`)
- **Purpose**: Normalized manufacturing data and procedures
- **Key Files**:
  - `kb_normalized.jsonl`: Main knowledge records
  - `kb_schema.json`: Data structure specification
  - `sop_ingest.md`: Processing log

### 2. RAG System (`20_rag/`)
- **Purpose**: Retrieval and search functionality
- **Key Files**:
  - `build_index.py`: Index generation
  - `retriever.py`: Search engine
  - `*.pkl`: Prebuilt search indices

### 3. API Service (`30_api_stub/`)
- **Purpose**: HTTP interface for queries
- **Key Files**:
  - `app.py`: FastAPI server
  - `sample_queries.http`: Test cases

## Daily Operations

### Starting the System
```bash
# 1. Navigate to project directory
cd /path/to/research/ai-ops-assistant

# 2. Install dependencies (first time only)
cd 30_api_stub
pip install -r requirements.txt

# 3. Start the API server
python app.py
```

### Querying the System
The API runs on `http://localhost:8000` with these endpoints:

- `GET /health` - System status
- `GET /filters` - Available filter options
- `POST /qa` - Main Q&A interface

### Query Examples
```json
// Basic operator query
{
  "question": "What's today's welding parameter for 24-inch pipe in Seguin?",
  "mode": "operator"
}

// Detailed grounded query
{
  "question": "Show production parameters for 48-inch pipe at Conroe",
  "mode": "grounded",
  "top_k": 3
}
```

## Data Update Procedures

### When to Update Knowledge Base
- New parts added to production
- SOP changes or revisions
- Equipment modifications
- Location/facility changes
- Monthly refresh recommended

### Update Process
```bash
# 1. Update source dump data in dump/ directory
# 2. Rebuild knowledge base
cd 10_knowledge
python normalize_kb.py

# 3. Rebuild search indices  
cd ../20_rag
python build_index.py

# 4. Restart API server
cd ../30_api_stub
python app.py
```

## Troubleshooting

### No Results Found
**Symptoms**: Query returns empty results
**Solutions**:
1. Check spelling of location/part names
2. Try broader query terms
3. Verify data exists: `GET /filters`
4. Check index integrity: rebuild indices

### Outdated Information
**Symptoms**: Results show old/deleted parts
**Solutions**:
1. Verify source data is current
2. Rebuild knowledge base (captures deletedAt fields)
3. Check valid_from/valid_to dates in results

### API Errors
**Symptoms**: 500 errors, server crashes
**Solutions**:
1. Check server logs for Python errors
2. Verify all index files exist (.pkl files)
3. Restart server
4. Rebuild indices if corrupted

## Quality Assurance

### Regular Checks
- Weekly: Verify recent parts appear in results
- Monthly: Spot check production parameter accuracy
- Quarterly: Full evaluation using `20_rag/evals/cases.csv`

### Evaluation Process
```bash
# Run standard evaluation cases
cd 20_rag/evals
# Use sample_queries.http to test each case
# Score using rubric.md criteria
```

## Safety Considerations

### Critical Reminders
⚠️ **ALWAYS** identify placeholder assumptions in responses
⚠️ **NEVER** present placeholder data without clear disclaimers
⚠️ **VERIFY** safety-critical parameters independently
⚠️ **UPDATE** knowledge base when process parameters change

### Placeholder Data Handling
The system contains placeholder content where source data is incomplete:
- Welding voltage/current specifications
- Detailed SOP procedures
- Some equipment specifications

**Always include in responses**: "PLACEHOLDER ASSUMPTION:" disclaimers

## Performance Optimization

### Index Optimization
- Rebuild indices weekly for fresh data
- Monitor query response times
- Consider additional semantic tags for frequent queries

### Memory Management  
- API server uses ~100MB RAM baseline
- Index files consume ~50MB disk space
- Scale server resources if handling >100 concurrent queries

## Integration Guidelines

### External System Integration
For connecting to ERP, MES, or other manufacturing systems:
1. Use `/qa` endpoint for operational queries
2. Implement proper error handling for empty results
3. Cache responses for identical queries (5-minute TTL recommended)
4. Always show source attribution to users

### Security Considerations
- API runs on localhost by default (no external access)
- No authentication implemented (add if needed for production)
- Source data may contain proprietary manufacturing information

## Contact & Support

For technical issues:
1. Check server logs in console output
2. Verify system requirements are met
3. Review this SOP for common solutions
4. Document new issues for system improvement