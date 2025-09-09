# AI Ops Assistant - Data Dictionary

## Knowledge Base Schema

### Core Fields (All Records)
| Field | Type | Description | Example |
|-------|------|-------------|---------|
| `id` | string | Unique record identifier | `param_83G48_apms-today` |
| `type` | enum | Record category | `param`, `sop`, `location`, `machine` |
| `title` | string | Human-readable record title | `48x8 CL3 Rubber Gasket Manufacturing Parameters` |
| `text` | string | Main searchable content | Manufacturing parameters description |
| `tags` | array[string] | Semantic classification tags | `["welding", "48in", "Conroe"]` |
| `source` | string | Original data source path | `dump/apms-today/parts.bson` |

### Optional Fields
| Field | Type | Description | Values |
|-------|------|-------------|--------|
| `location` | string\|null | Facility location | `Seguin`, `Conroe`, `Gunter`, null |
| `pipe_size_in` | number\|null | Pipe diameter in inches | 15, 24, 48, 60, etc. |
| `machine_id` | string\|null | Equipment identifier | `radial_press_class` |
| `valid_from` | date\|null | Validity start date | `2024-08-01` |
| `valid_to` | date\|null | Validity end date | `2024-12-31` or null |
| `version` | string\|null | Source data version | `2024-08-21` |

## Record Types

### `param` - Manufacturing Parameters
**Purpose**: Process specifications and production settings
**Source**: MongoDB parts collections
**Key Fields**: `location`, `pipe_size_in`, manufacturing timing, rates

**Example**:
```json
{
  "type": "param",
  "title": "48x8 CL3 Rubber Gasket Manufacturing Parameters", 
  "text": "Process time 200 minutes, target rate 18 parts per hour...",
  "location": "Conroe",
  "pipe_size_in": 48,
  "tags": ["welding", "48in", "Conroe", "rubber_gasket"]
}
```

### `sop` - Standard Operating Procedures  
**Purpose**: Work instructions and procedures
**Source**: Generated placeholders (no original SOPs found)
**Key Fields**: `pipe_size_in`, `location` for facility-specific procedures

**Example**:
```json
{
  "type": "sop",
  "title": "24-inch Pipe Operations - Seguin Facility",
  "text": "PLACEHOLDER SOP: 24-inch pipe operations at Seguin facility...",
  "location": "Seguin", 
  "pipe_size_in": 24,
  "source": "generated_placeholder"
}
```

### `location` - Facility Information
**Purpose**: Manufacturing facility details and schedules
**Source**: MongoDB locations collection
**Key Fields**: `location`, production schedules, timezone

### `machine` - Equipment Specifications
**Purpose**: Manufacturing equipment capabilities
**Source**: MongoDB machineclasses collection
**Key Fields**: `machine_id`, equipment types

## Source Data Mapping

### MongoDB Collections → KB Records
| Collection | Purpose | KB Type | Count |
|------------|---------|---------|-------|
| `parts` | Product specifications | `param` | ~8,700 |
| `locations` | Facility information | `location` | 3 |
| `machineclasses` | Equipment types | `machine` | 11 |
| `(generated)` | Missing SOPs | `sop` | 120 |

### Field Transformations
| Source Field | KB Field | Transformation |
|--------------|----------|----------------|
| `parts.name` | `pipe_size_in` | Extract first number (regex: `^(\d+)x`) |
| `parts.locationId` | `location` | ObjectId → location name lookup |
| `parts.time` | `text` | Include as "process time X minutes" |
| `parts.targetRate` | `text` | Include as "target rate X parts/hour" |

## Search Index Structure

### Keyword Index
- **Terms**: 3,484 unique terms from titles, text, and tags
- **Tokenization**: Alphanumeric words, length > 2 characters
- **Scoring**: Inverse document frequency weighting

### Filter Indices
| Index | Purpose | Values |
|-------|---------|--------|
| `by_type` | Record type filtering | `param`, `sop`, `location`, `machine` |
| `by_location` | Facility filtering | `Seguin`, `Conroe`, `Gunter` |
| `by_pipe_size` | Diameter filtering | 3, 4, 5...96 inches |
| `by_tags` | Semantic filtering | 95 unique tags |

## Data Quality Indicators

### Confidence Factors
| Factor | Impact | Description |
|--------|--------|-------------|
| Exact matches | +High | Location, pipe size, type match query |
| Recent data | +Medium | Updated within 6 months |
| Verified status | +Medium | `verified: true` in source |
| Placeholder content | -High | Generated vs original data |

### Data Completeness
| Field Category | Coverage | Notes |
|----------------|----------|-------|
| Basic info (name, type) | 100% | All records complete |
| Location data | 85% | Some global/general records |
| Pipe sizes | 70% | Extracted from part names |
| Date ranges | 60% | Many records lack validity periods |
| Process parameters | 90% | Time/rate data available |
| Welding specifications | 0% | No voltage/current data found |

## Query Processing

### Filter Extraction Patterns
| Query Pattern | Extracted Filter | Regex |
|---------------|------------------|-------|
| "24-inch pipe" | `pipe_size_in: 24` | `(\d+)[\s-]*inch` |
| "at Seguin" | `location: "Seguin"` | Location name matching |
| "welding parameter" | `tags: ["welding"]` | Keyword matching |
| "today's" | `valid_today: true` | Date validation |

### Response Modes
| Mode | Purpose | Content |
|------|---------|---------|
| `operator` | Shop floor use | Concise, actionable guidance |
| `grounded` | Documentation | Full citations, assumptions, validation |

## System Limitations

### Missing Data Types
- Detailed welding specifications (voltage, current)  
- Original SOP documentation
- Quality control parameters
- Safety specifications
- Equipment maintenance schedules

### Placeholder Data Sources
- **Type**: `generated_placeholder`
- **Version**: `placeholder_v1`  
- **Content**: Synthetic SOPs based on part specifications
- **Warning**: Always flagged in responses

## Integration Guidelines

### API Response Structure
```json
{
  "answer": "Processed response text",
  "sources": [{"id": "...", "title": "...", "relevance_score": 0.85}],
  "assumptions": ["List of placeholder assumptions made"],
  "confidence": 0.75
}
```

### Error Handling
- Empty results → Check spelling, broaden query
- Low confidence → Multiple assumptions made
- Outdated data → Check valid_to dates