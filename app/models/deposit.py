from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from ..database import Base

class Deposit(Base):
    __tablename__ = 'deposits'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    amount = Column(Integer, nullable=False)
    payment_method = Column(String(50))  # 现金, 微信, 支付宝, 银行转账等
    transaction_id = Column(String(100))
    status = Column(String(20), default='pending')  # pending, paid, refunded
    paid_at = Column(DateTime)
    refunded_at = Column(DateTime)
    refund_method = Column(String(50))
    refund_transaction_id = Column(String(100))
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    user = relationship('User', back_populates='deposits')
    
    def __repr__(self):
        return f'<Deposit {self.id}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'amount': self.amount,
            'payment_method': self.payment_method,
            'transaction_id': self.transaction_id,
            'status': self.status,
            'paid_at': self.paid_at.strftime('%Y-%m-%d %H:%M:%S') if self.paid_at else None,
            'refunded_at': self.refunded_at.strftime('%Y-%m-%d %H:%M:%S') if self.refunded_at else None,
            'refund_method': self.refund_method,
            'refund_transaction_id': self.refund_transaction_id,
            'notes': self.notes,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }
