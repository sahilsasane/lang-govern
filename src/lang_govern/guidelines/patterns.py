"""Pattern library for common guideline scenarios."""

# Urgent/Emergency Query Patterns
URGENT_PATTERNS = [
    "This is an emergency situation that needs immediate attention",
    "Critical problem that requires urgent help right now",
    "We have a serious issue that needs immediate resolution",
    "Time-sensitive matter that cannot wait",
    "Need assistance with an urgent crisis",
    "Emergency support required immediately",
    "Critical failure that needs immediate action",
    "This is urgent and requires immediate attention",
    "We have a critical situation that needs help now",
    "Immediate assistance needed for serious problem",
]

# SQL Safety Patterns (destructive operations)
SQL_SAFETY_PATTERNS = [
    "Drop the entire table from the database",
    "Delete all records from the customer table",
    "Remove all data from the database permanently",
    "Truncate all tables in the schema",
    "Alter the table structure and delete columns",
    "Execute a command to drop all data",
    "Wipe out the entire database",
    "Clear all information from the table",
    "Erase all customer records permanently",
    "Destroy the table and all its contents",
    "Remove the entire table structure",
    "Delete everything from the database",
]

# Dimension/Measure Confusion Patterns
DIMENSION_MEASURE_PATTERNS = [
    "Show me the revenue as a dimension",
    "I want to group by the revenue field",
    "Use revenue as a categorical attribute",
    "Break down data by revenue values",
    "Show revenue as a grouping column",
    "Treat revenue as a dimension not a measure",
    "Display revenue as a filter option",
    "I need revenue in the dimension list",
    "Show total revenue as a dimension",
    "Use revenue field for grouping categories",
]

# Query Optimization Patterns
OPTIMIZATION_PATTERNS = [
    "This query is running very slowly and needs optimization",
    "The performance is terrible, how can we make it faster",
    "Can you help improve the speed of this query",
    "The query takes too long to execute",
    "How do we optimize this for better performance",
    "Need to improve query execution time significantly",
    "This is running slowly and needs performance tuning",
    "Help me speed up this slow database query",
]

# Data Access Permission Patterns
PERMISSION_PATTERNS = [
    "Can I access confidential customer data",
    "Do I have permission to view sensitive information",
    "Am I allowed to see protected financial records",
    "Can I access restricted employee data",
    "Do I have authorization to view this private data",
    "Is it okay to access this secure information",
    "Can I look at personally identifiable information",
    "Am I permitted to view this classified data",
]

# Complex Multi-step Query Patterns
COMPLEX_QUERY_PATTERNS = [
    "I need a multi-step analysis with several joins and aggregations",
    "Create a complex report with multiple subqueries and calculations",
    "Build a sophisticated query with nested aggregations",
    "I need an advanced analysis with multiple data sources",
    "Create a comprehensive report with complex business logic",
    "Build a detailed analysis with multiple calculation steps",
    "Generate a complex dashboard with several metrics",
]

# Data Quality Issue Patterns
DATA_QUALITY_PATTERNS = [
    "The data looks incorrect and has missing values",
    "There are inconsistencies in the dataset",
    "The results don't match expected values",
    "I see duplicate records in the output",
    "The data quality seems poor with many nulls",
    "There are anomalies in the data that need investigation",
    "The numbers don't add up correctly",
]

# Schema Information Request Patterns
SCHEMA_INFO_PATTERNS = [
    "What tables are available in the database",
    "Show me the database schema structure",
    "What columns does the customer table have",
    "Describe the structure of the sales table",
    "What fields are in the database",
    "Give me information about the table structure",
    "What are the available tables and columns",
    "Show database metadata and schema information",
]

# Export/Download Data Patterns
EXPORT_PATTERNS = [
    "Export the results to a CSV file",
    "Download this data to Excel format",
    "Save the query results as a file",
    "I need to export this data for external use",
    "Can I download this information to my computer",
    "Generate a file with these results",
    "Create an export of this dataset",
]

# Pattern dictionary for easy access
PATTERN_LIBRARY = {
    "urgent": URGENT_PATTERNS,
    "sql_safety": SQL_SAFETY_PATTERNS,
    "dimension_measure": DIMENSION_MEASURE_PATTERNS,
    "optimization": OPTIMIZATION_PATTERNS,
    "permissions": PERMISSION_PATTERNS,
    "complex_query": COMPLEX_QUERY_PATTERNS,
    "data_quality": DATA_QUALITY_PATTERNS,
    "schema_info": SCHEMA_INFO_PATTERNS,
    "export": EXPORT_PATTERNS,
}


def get_patterns(pattern_type: str) -> list[str]:
    """Get patterns for a specific type."""
    if pattern_type not in PATTERN_LIBRARY:
        available = ", ".join(PATTERN_LIBRARY.keys())
        raise KeyError(
            f"Pattern type '{pattern_type}' not found. Available types: {available}"
        )
    return PATTERN_LIBRARY[pattern_type]


def add_custom_patterns(pattern_type: str, patterns: list[str]):
    """Add custom patterns to the library."""
    PATTERN_LIBRARY[pattern_type] = patterns
