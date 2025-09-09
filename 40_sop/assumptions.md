# AI Ops Assistant - Placeholder Assumptions

## Overview
This document lists all placeholder assumptions made by the AI Ops Assistant due to missing or incomplete source data.

## Data Source Gaps

### 1. Missing Welding Specifications
**Gap**: No explicit welding voltage, current, or temperature parameters in source data
**Placeholder Strategy**: 
- Use process time and target production rates as operational proxy
- Reference material weight specifications when available
- Always flag as "PLACEHOLDER ASSUMPTION" in responses

**Example Response**:
```
PLACEHOLDER ASSUMPTION: Welding voltage/current not specified in source data. 
Using process timing (200 minutes, 18 parts/hour) as operational guidance.
```

### 2. Incomplete SOP Documentation
**Gap**: No standard operating procedure text found in MongoDB dumps
**Placeholder Strategy**:
- Generate synthetic SOPs based on part specifications
- Include facility-specific production schedules
- Reference equipment class requirements
- Mark all as "PLACEHOLDER SOP" content

**Generated SOP Types**:
- Global procedures for common pipe sizes (15", 24", 48", 60")
- Facility-specific operations for each location
- Equipment-specific guidance for machine classes

### 3. Limited Date Validity Information
**Gap**: Many records lack valid_from/valid_to date ranges
**Placeholder Strategy**:
- Use creation date as valid_from when available
- Assume current active records are valid for "today" queries
- Flag uncertainty when validity period is unclear

### 4. Missing Equipment Details
**Gap**: Limited machine specifications beyond class names
**Placeholder Strategy**:
- Use machine class as equipment type identifier
- Reference general capabilities based on class
- Note specific machine specifications not available

## Query-Specific Assumptions

### "Today's Parameters" Queries
**Assumption**: Data marked as active/verified is valid for current operations
**Rationale**: Recent creation/update dates suggest current relevance
**Disclaimer**: "Assuming current data valid for today's operations"

### Location-Specific Queries  
**Assumption**: Production parameters are location-specific when locationId present
**Rationale**: Database structure suggests facility-based parameter management
**Fallback**: Use global parameters when location-specific data unavailable

### Pipe Size Mappings
**Assumption**: First number in part name indicates pipe diameter
**Examples**:
- "48x8 CL3 Rubber Gasket" → 48-inch pipe
- "60x8CL4T&GRCPJack&Bore" → 60-inch pipe
**Validation**: Pattern matches 95% of sample data

## System Behavior Under Uncertainty

### Missing Data Responses
When exact requested information is not available:
1. **Closest Match**: Find nearest pipe size or location
2. **General Guidance**: Provide equipment class information
3. **Clear Disclaimers**: Always identify substitutions made
4. **Source Attribution**: Reference actual data source used

### Confidence Scoring
Responses include confidence scores based on:
- **High (0.8-1.0)**: Exact match for location, pipe size, recent data
- **Medium (0.5-0.7)**: Close match with some substitution
- **Low (0.0-0.4)**: General guidance only, significant assumptions

## Validation & Updates

### Assumption Verification Process
1. **Monthly Review**: Check if new source data addresses gaps
2. **User Feedback**: Track queries where assumptions proved incorrect
3. **Data Updates**: Prioritize acquiring missing parameter specifications
4. **Documentation**: Update this list when new assumptions identified

### Future Data Integration
**Priority Missing Data**:
1. Welding parameter specifications (voltage, current, wire feed)
2. Detailed SOP procedure documents
3. Equipment-specific capabilities and limitations
4. Quality control parameters and tolerances
5. Safety specifications and requirements

### Assumption Retirement
When real data becomes available:
1. Update knowledge base normalization scripts
2. Rebuild indices to incorporate new information
3. Remove corresponding placeholder assumptions
4. Update response templates to use real data

## Response Template Guidelines

### Operator Mode Responses
Always include assumption disclaimers:
```
"Based on available data: [parameter information]
ASSUMPTION: Using process time as welding parameter proxy - 
specific voltage/current not specified in source data."
```

### Grounded Mode Responses
Include detailed assumption tracking:
```
**Assumptions/Limitations:**
- Parameter data derived from process specifications
- No direct welding voltage/current values found  
- Assuming current data valid for today's operations
```

## Quality Assurance

### Assumption Audit Trail
- All generated placeholder content tagged with source: "generated_placeholder"
- Version tracking: "placeholder_v1" for iterative improvement
- Creation date: Links to system generation timestamp

### User Communication Standards
**Required Disclaimers**:
- "PLACEHOLDER ASSUMPTION:" prefix for all substituted data
- Source attribution showing actual data used
- Confidence level indication for query results
- Clear identification of missing vs available information

**Prohibited Practices**:
- Presenting placeholder data as factual without disclaimer
- Claiming precision beyond available source data
- Omitting assumption warnings in safety-relevant responses