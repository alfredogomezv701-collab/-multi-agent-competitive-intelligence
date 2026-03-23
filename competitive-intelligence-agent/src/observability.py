"""Observability and logging for the competitive intelligence system"""

import logging
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
from src.config import config


class StructuredLogger:
    """Structured logging for agent execution"""

    def __init__(self, log_dir: str = None):
        self.log_dir = Path(log_dir or config.LOGS_DIR)
        self.log_dir.mkdir(exist_ok=True)

        # Create log file with timestamp
        log_file = self.log_dir / f"workflow_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

        # Configure logging
        logging.basicConfig(
            level=getattr(logging, config.LOG_LEVEL),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )

        self.logger = logging.getLogger("CompetitiveIntelligence")
        self.logger.info(f"Logging initialized. Log file: {log_file}")

    def log_agent_start(self, agent_name: str, input_data: Dict[str, Any]):
        """Log agent execution start"""
        log_entry = {
            "event": "agent_start",
            "timestamp": datetime.now().isoformat(),
            "agent": agent_name,
            "input_keys": list(input_data.keys())
        }
        self.logger.info(json.dumps(log_entry))

    def log_agent_end(
        self,
        agent_name: str,
        status: str,
        output_data: Optional[Dict[str, Any]] = None,
        duration_ms: Optional[float] = None,
        tokens: int = 0,
        cost: float = 0.0,
        error: Optional[str] = None
    ):
        """Log agent execution completion"""
        log_entry = {
            "event": "agent_end",
            "timestamp": datetime.now().isoformat(),
            "agent": agent_name,
            "status": status,
            "duration_ms": duration_ms,
            "tokens": tokens,
            "cost_usd": cost
        }

        if output_data:
            log_entry["output_keys"] = list(output_data.keys())

        if error:
            log_entry["error"] = error

        self.logger.info(json.dumps(log_entry))
        return log_entry

    def log_workflow_start(self, company_name: str):
        """Log workflow start"""
        log_entry = {
            "event": "workflow_start",
            "timestamp": datetime.now().isoformat(),
            "company_name": company_name
        }
        self.logger.info(json.dumps(log_entry))

    def log_workflow_end(
        self,
        company_name: str,
        status: str,
        total_duration_ms: Optional[float] = None,
        total_tokens: int = 0,
        total_cost: float = 0.0
    ):
        """Log workflow completion"""
        log_entry = {
            "event": "workflow_end",
            "timestamp": datetime.now().isoformat(),
            "company_name": company_name,
            "status": status,
            "total_duration_ms": total_duration_ms,
            "total_tokens": total_tokens,
            "total_cost_usd": total_cost
        }
        self.logger.info(json.dumps(log_entry))

    def info(self, message: str):
        """Log info message"""
        self.logger.info(message)

    def warning(self, message: str):
        """Log warning message"""
        self.logger.warning(message)

    def error(self, message: str):
        """Log error message"""
        self.logger.error(message)


# Global logger instance
structured_logger = StructuredLogger()
logger = structured_logger.logger
