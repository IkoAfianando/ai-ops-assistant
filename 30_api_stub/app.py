#!/usr/bin/env python3
"""
AI Ops Assistant - Local API Stub
FastAPI server for manufacturing operations Q&A
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import sys
from pathlib import Path

# Add parent directories to path for imports
sys.path.append(str(Path(__file__).parent.parent / "20_rag"))
from retriever import LocalRetriever

app = FastAPI(
    title="AI Ops Assistant API", 
    description="Manufacturing Operations Q&A Assistant",
    version="1.0.0"
)

# Initialize retriever
INDEX_DIR = Path(__file__).parent.parent / "20_rag"
retriever = LocalRetriever(str(INDEX_DIR))

class QueryRequest(BaseModel):
    question: str
    filters: Optional[Dict[str, Any]] = None
    mode: Optional[str] = "operator"  # "operator" or "grounded"
    top_k: Optional[int] = 5

class Source(BaseModel):
    id: str
    title: str
    type: str
    location: Optional[str] = None
    pipe_size_in: Optional[int] = None
    valid_from: Optional[str] = None
    valid_to: Optional[str] = None
    version: Optional[str] = None
    relevance_score: float

class QueryResponse(BaseModel):
    answer: str
    sources: List[Source]
    assumptions: List[str]
    query_interpretation: Dict[str, Any]
    confidence: float

@app.get("/")
async def root():
    return {"message": "AI Ops Assistant API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "records_available": len(retriever.record_lookup)}

@app.get("/filters")
async def get_available_filters():
    """Get available filter values for queries"""
    return retriever.list_available_filters()

@app.post("/qa", response_model=QueryResponse)
async def ask_question(request: QueryRequest):
    """Main Q&A endpoint"""
    try:
        # Retrieve relevant knowledge
        results = retriever.retrieve(
            request.question, 
            top_k=request.top_k,
            filters=request.filters
        )
        
        if not results:
            return QueryResponse(
                answer="No relevant information found in the knowledge base.",
                sources=[],
                assumptions=["No matching records found for the query"],
                query_interpretation=retriever._extract_filters_from_query(request.question),
                confidence=0.0
            )
        
        # Generate answer based on mode
        if request.mode == "grounded":
            answer, assumptions = _generate_grounded_answer(results, request.question)
        else:
            answer, assumptions = _generate_operator_answer(results, request.question)
            
        # Convert results to sources
        sources = []
        for result in results:
            sources.append(Source(
                id=result['id'],
                title=result['title'],
                type=result['type'],
                location=result.get('location'),
                pipe_size_in=result.get('pipe_size_in'),
                valid_from=result.get('valid_from'),
                valid_to=result.get('valid_to'), 
                version=result.get('version'),
                relevance_score=result.get('relevance_score', 0.0)
            ))
            
        # Calculate confidence based on result quality
        confidence = _calculate_confidence(results, request.question)
        
        return QueryResponse(
            answer=answer,
            sources=sources,
            assumptions=assumptions,
            query_interpretation=retriever._extract_filters_from_query(request.question),
            confidence=confidence
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")

def _generate_operator_answer(results: List[Dict], question: str) -> tuple[str, List[str]]:
    """Generate concise operator-focused answer"""
    assumptions = []
    
    if not results:
        return "No relevant information found.", ["No matching records in knowledge base"]
        
    # Find best matching result
    best_result = results[0]
    
    # Build answer based on type
    if best_result['type'] == 'param':
        answer = _format_parameter_answer(best_result, assumptions)
    elif best_result['type'] == 'sop':
        answer = _format_sop_answer(best_result, assumptions)
    elif best_result['type'] == 'location':
        answer = _format_location_answer(best_result, assumptions)
    elif best_result['type'] == 'machine':
        answer = _format_machine_answer(best_result, assumptions)
    else:
        answer = f"Found information: {best_result['text'][:200]}..."
        
    # Add placeholder warnings
    if 'placeholder' in best_result.get('source', '').lower():
        assumptions.append("This information contains placeholder assumptions due to missing source data")
        
    return answer, assumptions

def _generate_grounded_answer(results: List[Dict], question: str) -> tuple[str, List[str]]:
    """Generate detailed grounded answer with full citations"""
    assumptions = []
    
    if not results:
        return "No relevant information found in knowledge base.", ["No matching records"]
        
    # Build comprehensive answer
    answer_parts = []
    
    # Main answer from top result
    best_result = results[0]
    if best_result['type'] == 'param':
        main_answer = _format_parameter_answer(best_result, assumptions)
    else:
        main_answer = best_result['text'][:300] + "..."
        
    answer_parts.append(f"**Answer:** {main_answer}")
    
    # Sources section
    sources_section = ["**Sources:**"]
    for i, result in enumerate(results[:3], 1):
        validity = ""
        if result.get('valid_from') or result.get('valid_to'):
            validity = f" (valid: {result.get('valid_from', 'always')} to {result.get('valid_to', 'ongoing')})"
        sources_section.append(f"- {result['id']}: {result['title']}, version {result.get('version', 'unknown')}{validity}")
        
    answer_parts.append("\n".join(sources_section))
    
    # Assumptions section
    if 'placeholder' in str(results).lower():
        assumptions.append("Some information contains placeholder data generated due to missing source content")
    if any('generated_placeholder' in r.get('source', '') for r in results):
        assumptions.append("Synthetic SOP content generated where original documentation not available")
        
    if assumptions:
        answer_parts.append("**Assumptions/Limitations:**\n- " + "\n- ".join(assumptions))
        
    return "\n\n".join(answer_parts), assumptions

def _format_parameter_answer(result: Dict, assumptions: List[str]) -> str:
    """Format manufacturing parameter information"""
    text = result['text']
    
    # Extract key parameters
    param_info = []
    if 'process time' in text:
        import re
        time_match = re.search(r'(\d+)\s*minutes?', text)
        if time_match:
            param_info.append(f"Process time: {time_match.group(1)} minutes")
            
    if 'target.*rate' in text.lower():
        rate_match = re.search(r'(\d+)\s*parts per hour', text)
        if rate_match:
            param_info.append(f"Target rate: {rate_match.group(1)} parts/hour")
            
    if param_info:
        answer = f"Manufacturing parameters for {result.get('pipe_size_in', 'specified')} inch pipe"
        if result.get('location'):
            answer += f" at {result['location']}"
        answer += f": {', '.join(param_info)}"
    else:
        answer = result['text'][:150] + "..."
        
    # Check for placeholder content
    if 'placeholder' in result.get('source', '').lower():
        assumptions.append("Parameter data derived from available process specifications - no direct welding voltage/current values found")
        
    return answer

def _format_sop_answer(result: Dict, assumptions: List[str]) -> str:
    """Format SOP information"""
    if 'PLACEHOLDER SOP' in result['text']:
        assumptions.append("This is placeholder SOP content - original procedure documentation not available")
        return result['text'].replace('PLACEHOLDER SOP: ', '')
    return result['text']

def _format_location_answer(result: Dict, assumptions: List[str]) -> str:
    """Format location/facility information"""
    return result['text']

def _format_machine_answer(result: Dict, assumptions: List[str]) -> str:
    """Format machine/equipment information"""
    return result['text']

def _calculate_confidence(results: List[Dict], question: str) -> float:
    """Calculate confidence score for the answer"""
    if not results:
        return 0.0
        
    # Base confidence from top result relevance
    confidence = min(results[0].get('relevance_score', 0.0) / 10.0, 1.0)
    
    # Boost confidence for exact matches
    best_result = results[0]
    if best_result.get('pipe_size_in') and str(best_result['pipe_size_in']) in question:
        confidence += 0.2
    if best_result.get('location') and best_result['location'].lower() in question.lower():
        confidence += 0.2
        
    # Reduce confidence for placeholder content
    if 'placeholder' in best_result.get('source', '').lower():
        confidence *= 0.7
        
    # Multiple good results boost confidence
    if len(results) > 1 and results[1].get('relevance_score', 0) > 3.0:
        confidence += 0.1
        
    return min(confidence, 1.0)

if __name__ == "__main__":
    import uvicorn
    print("Starting AI Ops Assistant API...")
    print(f"Knowledge base loaded: {len(retriever.record_lookup)} records")
    print("Available at: http://localhost:8000")
    print("API docs at: http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000)