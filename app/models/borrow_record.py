from datetime import datetime, timedelta
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from ..database import Base
from config.settings import BORROW_CONFIG

class BorrowRecord(Base):
    __tablename__ = 'borrow_records'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(Integer, ForeignKey('documents.id'), nullable=False)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    borrow_purpose = Column(Text)
    borrow_date = Column(DateTime, default=datetime.now)
    due_date = Column(DateTime)
    original_due_date = Column(DateTime)
    actual_return_date = Column(DateTime)
    status = Column(String(20), default='pending')  # pending, approved, rejected, borrowed, returned, overdue
    deposit_amount = Column(Integer, default=0)
    deposit_status = Column(String(20), default='pending')  # pending, paid, refunded
    deposit_id = Column(Integer, ForeignKey('deposits.id'))
    approved_by = Column(Integer, ForeignKey('users.id'))
    approved_at = Column(DateTime)
    borrowed_by = Column(Integer, ForeignKey('users.id'))
    borrowed_at = Column(DateTime)
    borrow_notes = Column(Text)
    returned_by = Column(Integer, ForeignKey('users.id'))
    extension_count = Column(Integer, default=0)
    last_reminder_at = Column(DateTime)
    rejection_reason = Column(Text)
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    document = relationship('Document', back_populates='borrow_records')
    user = relationship('User', back_populates='borrow_records', foreign_keys=[user_id])
    approver = relationship('User', back_populates='approved_records', foreign_keys=[approved_by])
    borrowed_by_user = relationship('User', foreign_keys=[borrowed_by])
    returned_by_user = relationship('User', foreign_keys=[returned_by])
    deposit = relationship('Deposit', foreign_keys=[deposit_id])
    
    def __repr__(self):
        return f'<BorrowRecord {self.id}>'
    
    def is_overdue(self):
        if self.status == 'borrowed' and self.due_date:
            return datetime.now() > self.due_date
        return False
    
    def get_remaining_days(self):
        if self.status == 'borrowed' and self.due_date:
            remaining = self.due_date - datetime.now()
            return max(0, remaining.days)
        return 0
    
    def to_dict(self):
        return {
            'id': self.id,
            'document_id': self.document_id,
            'user_id': self.user_id,
            'borrow_purpose': self.borrow_purpose,
            'borrow_date': self.borrow_date.strftime('%Y-%m-%d %H:%M:%S') if self.borrow_date else None,
            'due_date': self.due_date.strftime('%Y-%m-%d %H:%M:%S') if self.due_date else None,
            'original_due_date': self.original_due_date.strftime('%Y-%m-%d %H:%M:%S') if self.original_due_date else None,
            'actual_return_date': self.actual_return_date.strftime('%Y-%m-%d %H:%M:%S') if self.actual_return_date else None,
            'status': self.status,
            'deposit_amount': self.deposit_amount,
            'deposit_status': self.deposit_status,
            'deposit_id': self.deposit_id,
            'approved_by': self.approved_by,
            'approved_at': self.approved_at.strftime('%Y-%m-%d %H:%M:%S') if self.approved_at else None,
            'borrowed_by': self.borrowed_by,
            'borrowed_at': self.borrowed_at.strftime('%Y-%m-%d %H:%M:%S') if self.borrowed_at else None,
            'borrow_notes': self.borrow_notes,
            'returned_by': self.returned_by,
            'extension_count': self.extension_count,
            'last_reminder_at': self.last_reminder_at.strftime('%Y-%m-%d %H:%M:%S') if self.last_reminder_at else None,
            'rejection_reason': self.rejection_reason,
            'notes': self.notes,
            'is_overdue': self.is_overdue(),
            'remaining_days': self.get_remaining_days(),
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }
