"""Database models for Bill Reminder system."""
from datetime import datetime
from typing import Optional
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import enum

Base = declarative_base()

class BillStatus(enum.Enum):
    """Bill payment status."""
    PENDING = "pending"
    PAID = "paid"
    CANCELLED = "cancelled"

class Bill(Base):
    """Bill information extracted from emails."""
    __tablename__ = "bills"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    email_id = Column(String, unique=True, nullable=False, index=True)
    vendor_name = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    due_date = Column(DateTime, nullable=False)
    description = Column(String, nullable=True)
    account_number = Column(String, nullable=True)
    status = Column(Enum(BillStatus), default=BillStatus.PENDING, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<Bill(vendor='{self.vendor_name}', amount={self.amount}, due_date={self.due_date}, status={self.status.value})>"

class CalendarEvent(Base):
    """Calendar events created for bill reminders."""
    __tablename__ = "calendar_events"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    bill_id = Column(Integer, nullable=False, index=True)
    event_id = Column(String, unique=True, nullable=False)
    event_type = Column(String, nullable=False)  # 'due_date' (with 7-day notification)
    event_date = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    deleted_at = Column(DateTime, nullable=True)
    
    def __repr__(self):
        return f"<CalendarEvent(bill_id={self.bill_id}, type='{self.event_type}', date={self.event_date})>"

class QuickBooksEntry(Base):
    """QuickBooks check entries matched to bills."""
    __tablename__ = "quickbooks_entries"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    bill_id = Column(Integer, nullable=False, index=True)
    check_number = Column(String, nullable=True)
    transaction_id = Column(String, nullable=True)
    payee_name = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    check_date = Column(DateTime, nullable=False)
    matched_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<QuickBooksEntry(bill_id={self.bill_id}, check_number='{self.check_number}', amount={self.amount})>"
