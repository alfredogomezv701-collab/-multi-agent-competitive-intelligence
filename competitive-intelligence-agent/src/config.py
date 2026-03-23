"""Configuration management for Competitive Intelligence Analyzer"""

import os
from typing import Optional
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
load_dotenv()

class Config:
    """Application configuration"""

    # OpenAI settings
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-4o-mini")
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.0"))
    MAX_TOKENS: int = int(os.getenv("MAX_TOKENS", "2000"))

    # Search settings
    TAVILY_API_KEY: Optional[str] = os.getenv("TAVILY_API_KEY")

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Directories
    OUTPUT_DIR: str = os.getenv("OUTPUT_DIR", "outputs")
    LOGS_DIR: str = "logs"

    @classmethod
    def validate(cls):
        """Validate required configuration"""
        errors = []

        if not cls.OPENAI_API_KEY:
            errors.append("OPENAI_API_KEY is required")

        if not cls.TAVILY_API_KEY:
            errors.append("TAVILY_API_KEY is required")

        if errors:
            raise ValueError(f"Configuration errors: {', '.join(errors)}")

        # Create directories if they don't exist
        Path(cls.OUTPUT_DIR).mkdir(exist_ok=True)
        Path(cls.LOGS_DIR).mkdir(exist_ok=True)

    @classmethod
    def get_model_config(cls) -> dict:
        """Get LLM model configuration"""
        return {
            "model": cls.LLM_MODEL,
            "temperature": cls.LLM_TEMPERATURE,
            "max_output_tokens": cls.MAX_TOKENS
        }

# Global config instance
config = Config()

if __name__ == "__main__":
    # Test configuration
    try:
        config.validate()
        print("[OK] Configuration valid")
        print(f"  Model: {config.LLM_MODEL}")
        print(f"  Output dir: {config.OUTPUT_DIR}")
    except ValueError as e:
        print(f"[ERROR] Configuration error: {e}")
