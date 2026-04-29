from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.orm import relationship
from ..database import Base

class Document(Base):
    __tablename__ = 'documents'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    document_number = Column(String(100), unique=True, nullable=False)
    document_type = Column(String(50), nullable=False)
    owner_name = Column(String(100), nullable=False)
    owner_id_card = Column(String(50))
    issue_date = Column(DateTime)
    expiry_date = Column(DateTime)
    status = Column(String(20), default='available')  # available, borrowed, lost, damaged
    location = Column(String(100))
    deposit_amount = Column(Integer, default=0)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    borrow_records = relationship('BorrowRecord', back_populates='document')
    
    def __repr__(self):
        return f'<Document {self.document_number}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'document_number': self.document_number,
            'document_type': self.document_type,
            'owner_name': self.owner_name,
            'owner_id_card': self.owner_id_card,
            'issue_date': self.issue_date.strftime('%Y-%m-%d') if self.issue_date else None,
            'expiry_date': self.expiry_date.strftime('%Y-%m-%d') if self.expiry_date else None,
            'status': self.status,
            'location': self.location,
            'deposit_amount': self.deposit_amount,
            'description': self.description,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }
