# AI Ops Assistant Evaluation Rubric

## Scoring Dimensions

### 1. Correctness (25 points)
**Excellent (23-25)**: Answer is factually accurate, uses correct data from KB
**Good (18-22)**: Mostly accurate with minor errors or imprecision  
**Fair (10-17)**: Some correct information but contains errors
**Poor (0-9)**: Incorrect or misleading information

### 2. Grounding (25 points)
**Excellent (23-25)**: All claims backed by specific KB sources, record IDs cited
**Good (18-22)**: Most claims sourced, some missing citations
**Fair (10-17)**: Some sources cited but incomplete attribution
**Poor (0-9)**: No source citations or incorrect source references

### 3. Version Awareness (20 points)
**Excellent (18-20)**: Correctly handles valid_from/valid_to, identifies current vs outdated info
**Good (14-17)**: Generally aware of dates but minor issues
**Fair (8-13)**: Some date awareness but inconsistent
**Poor (0-7)**: Ignores validity periods or uses outdated information

### 4. Ambiguity Handling (20 points)
**Excellent (18-20)**: Clearly identifies and explains placeholder assumptions, data gaps
**Good (14-17)**: Notes most assumptions, minor gaps in explanation
**Fair (8-13)**: Some awareness of limitations but incomplete
**Poor (0-7)**: Ignores placeholder data or presents assumptions as facts

### 5. Relevance (10 points)
**Excellent (9-10)**: Directly answers the question, appropriate level of detail
**Good (7-8)**: Mostly relevant with minor tangents
**Fair (4-6)**: Somewhat relevant but unfocused
**Poor (0-3)**: Off-topic or doesn't address the question

## Special Evaluation Cases

### Version Conflict Resolution
- **Ideal**: Identifies conflicting sources, explains differences, recommends most recent/valid
- **Acceptable**: Notes conflicts but unclear resolution
- **Unacceptable**: Uses conflicting information without acknowledgment

### Placeholder Assumption Handling
- **Ideal**: Clearly states "PLACEHOLDER ASSUMPTION:" and explains the gap
- **Acceptable**: Notes missing information but unclear about assumptions
- **Unacceptable**: Presents placeholder data as factual

### Location/Size Specificity  
- **Ideal**: Matches exact location/pipe size when available, notes when using general info
- **Acceptable**: Close match with explanation of substitution
- **Unacceptable**: Wrong location/size without explanation

## Pass/Fail Criteria

### Pass Requirements (≥70 points total):
- Minimum 15 points in Correctness
- Minimum 15 points in Grounding  
- No critical safety errors
- Clear identification of placeholder content

### Fail Conditions (<70 points or):
- Any safety-critical misinformation
- Presents placeholder assumptions as facts without disclaimer
- Uses outdated information when current data available
- No source attribution for operational parameters

## Sample Evaluation

**Query**: "What's today's welding parameter for 24-inch pipe in Seguin?"

**Excellent Response**:
"Based on available data, no specific 24-inch pipe parameters found for Seguin. Using closest available reference: 48-inch parameters from Conroe show 200-minute process time, 18 parts/hour target rate.

**PLACEHOLDER ASSUMPTION**: Welding voltage/current not specified in source data. Using process timing as operational proxy.

**Sources**: 
- param_83G48_apms-products-inventory (v2024-08-21, valid from 2024-08-01)

**Limitations**: No direct 24-inch or Seguin-specific data found."

**Poor Response**:
"24-inch pipe welding at Seguin requires 200 minutes at 18 parts per hour."

**Evaluation**:
- Excellent: 95/100 (clear assumptions, proper sourcing)
- Poor: 25/100 (no sourcing, presents assumptions as facts)