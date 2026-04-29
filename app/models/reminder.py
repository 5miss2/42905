from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from ..database import Base

class Reminder(Base):
    __tablename__ = 'reminders'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    borrow_record_id = Column(Integer, ForeignKey('borrow_records.id'), nullable=False)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    reminder_type = Column(String(50), nullable=False)  # 即将到期, 已逾期
    reminder_method = Column(String(50))  # 短信, 邮件, 系统通知
    reminder_content = Column(Text)
    sent_at = Column(DateTime, default=datetime.now)
    read_status = Column(String(20), default='unread')  # unread, read
    read_at = Column(DateTime)
    response_status = Column(String(20))  # 已回复, 待回复
    response_content = Column(Text)
    response_at = Column(DateTime)
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    def __repr__(self):
        return f'<Reminder {self.id}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'borrow_record_id': self.borrow_record_id,
            'user_id': self.user_id,
            'reminder_type': self.reminder_type,
            'reminder_method': self.reminder_method,
            'reminder_content': self.reminder_content,
            'sent_at': self.sent_at.strftime('%Y-%m-%d %H:%M:%S') if self.sent_at else None,
            'read_status': self.read_status,
            'read_at': self.read_at.strftime('%Y-%m-%d %H:%M:%S') if self.read_at else None,
            'response_status': self.response_status,
            'response_content': self.response_content,
            'response_at': self.response_at.strftime('%Y-%m-%d %H:%M:%S') if self.response_at else None,
            'notes': self.notes,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }
