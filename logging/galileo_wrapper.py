import os
from galileo import log, GalileoLogger

# Initialize Galileo logger for the project
def get_project_logger():
    """Get a configured Galileo logger for this project"""
    return GalileoLogger(
        project=os.getenv("GALILEO_PROJECT", "stock-trading-assistant"),
        log_stream=os.getenv("GALILEO_LOG_STREAM", "main")
    )

# Export the log decorator for easy use
trace_function = log