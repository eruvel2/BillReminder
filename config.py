"""Configuration management for Bill Reminder system."""
import os
from pathlib import Path
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from datetime import datetime

# Load environment variables
load_dotenv()

class GoogleConfig(BaseModel):
    """Google API configuration."""
    client_id: str = Field(default_factory=lambda: os.getenv("GOOGLE_CLIENT_ID", ""))
    client_secret: str = Field(default_factory=lambda: os.getenv("GOOGLE_CLIENT_SECRET", ""))
    refresh_token: str = Field(default_factory=lambda: os.getenv("GOOGLE_REFRESH_TOKEN", ""))
    ai_api_key: str = Field(default_factory=lambda: os.getenv("GOOGLE_AI_API_KEY", ""))

class DatabaseConfig(BaseModel):
    """PostgreSQL database configuration."""
    host: str = Field(default_factory=lambda: os.getenv("DB_HOST", "localhost"))
    port: int = Field(default_factory=lambda: int(os.getenv("DB_PORT", "5432")))
    name: str = Field(default_factory=lambda: os.getenv("DB_NAME", "bill_reminder"))
    user: str = Field(default_factory=lambda: os.getenv("DB_USER", "postgres"))
    password: str = Field(default_factory=lambda: os.getenv("DB_PASSWORD", ""))
    
    @property
    def connection_string(self) -> str:
        """Generate PostgreSQL connection string."""
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.name}"

class QuickBooksConfig(BaseModel):
    """QuickBooks configuration."""
    company_files: list[str] = Field(
        default_factory=lambda: [
            f.strip() for f in os.getenv("QUICKBOOKS_COMPANY_FILES", "").split(",") if f.strip()
        ]
    )
    
    @property
    def has_multiple_files(self) -> bool:
        """Check if multiple company files are configured."""
        return len(self.company_files) > 1

class NotificationConfig(BaseModel):
    """Notification configuration."""
    email: str = Field(default_factory=lambda: os.getenv("NOTIFICATION_EMAIL", ""))

class AppConfig(BaseModel):
    """Application configuration."""
    email_check_from_date: datetime = Field(
        default_factory=lambda: datetime.fromisoformat(
            os.getenv("EMAIL_CHECK_FROM_DATE", "2026-01-01T00:00:00")
        )
    )  # Supports ISO format with time: YYYY-MM-DDTHH:MM:SS
    scheduler_email_check_hours: int = Field(
        default_factory=lambda: int(os.getenv("SCHEDULER_EMAIL_CHECK_HOURS", "24"))
    )
    scheduler_qb_check_hours: int = Field(
        default_factory=lambda: int(os.getenv("SCHEDULER_QB_CHECK_HOURS", "24"))
    )

class Config(BaseModel):
    """Main configuration container."""
    google: GoogleConfig = Field(default_factory=GoogleConfig)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    quickbooks: QuickBooksConfig = Field(default_factory=QuickBooksConfig)
    notification: NotificationConfig = Field(default_factory=NotificationConfig)
    app: AppConfig = Field(default_factory=AppConfig)
    
    def validate(self) -> list[str]:
        """Validate configuration and return list of missing/invalid settings."""
        errors = []
        
        if not self.google.client_id:
            errors.append("GOOGLE_CLIENT_ID is not set")
        if not self.google.client_secret:
            errors.append("GOOGLE_CLIENT_SECRET is not set")
        if not self.google.ai_api_key:
            errors.append("GOOGLE_AI_API_KEY is not set")
        if not self.database.password:
            errors.append("DB_PASSWORD is not set")
        if not self.quickbooks.company_files:
            errors.append("QUICKBOOKS_COMPANY_FILES is not set")
        if not self.notification.email:
            errors.append("NOTIFICATION_EMAIL is not set (optional, but recommended)")
        
        return errors

# Global config instance
config = Config()
