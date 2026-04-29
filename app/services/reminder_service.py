from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.models import Reminder, BorrowRecord, User, Document
from datetime import datetime, timedelta
from config.settings import BORROW_CONFIG

class ReminderService:
    @staticmethod
    def create_reminder(db: Session, borrow_record_id: int, reminder_type: str,
                        reminder_method: str = None, reminder_content: str = None) -> Optional[Reminder]:
        borrow_record = db.query(BorrowRecord).filter(
            BorrowRecord.id == borrow_record_id
        ).first()
        if not borrow_record:
            return None
        
        user = db.query(User).filter(User.id == borrow_record.user_id).first()
        if not user:
            return None
        
        if not reminder_content:
            document = db.query(Document).filter(
                Document.id == borrow_record.document_id
            ).first()
            
            if reminder_type == '即将到期':
                reminder_content = f"您借阅的证件【{document.document_number if document else '未知'}】即将到期，请及时归还。到期日期：{borrow_record.due_date.strftime('%Y-%m-%d') if borrow_record.due_date else '未知'}"
            elif reminder_type == '已逾期':
                overdue_days = (datetime.now() - borrow_record.due_date).days if borrow_record.due_date else 0
                reminder_content = f"您借阅的证件【{document.document_number if document else '未知'}】已逾期{overdue_days}天，请尽快归还。到期日期：{borrow_record.due_date.strftime('%Y-%m-%d') if borrow_record.due_date else '未知'}"
        
        reminder = Reminder(
            borrow_record_id=borrow_record_id,
            user_id=borrow_record.user_id,
            reminder_type=reminder_type,
            reminder_method=reminder_method,
            reminder_content=reminder_content,
            sent_at=datetime.now(),
            read_status='unread'
        )
        
        db.add(reminder)
        db.commit()
        db.refresh(reminder)
        
        return reminder
    
    @staticmethod
    def get_reminder_by_id(db: Session, reminder_id: int) -> Optional[Reminder]:
        return db.query(Reminder).filter(Reminder.id == reminder_id).first()
    
    @staticmethod
    def get_user_reminders(db: Session, user_id: int, read_status: str = None) -> List[Reminder]:
        query = db.query(Reminder).filter(Reminder.user_id == user_id)
        if read_status:
            query = query.filter(Reminder.read_status == read_status)
        return query.order_by(Reminder.created_at.desc()).all()
    
    @staticmethod
    def get_borrow_record_reminders(db: Session, borrow_record_id: int) -> List[Reminder]:
        return db.query(Reminder).filter(
            Reminder.borrow_record_id == borrow_record_id
        ).order_by(Reminder.created_at.desc()).all()
    
    @staticmethod
    def mark_as_read(db: Session, reminder_id: int) -> Optional[Reminder]:
        reminder = db.query(Reminder).filter(Reminder.id == reminder_id).first()
        if not reminder:
            return None
        
        reminder.read_status = 'read'
        reminder.read_at = datetime.now()
        
        db.commit()
        db.refresh(reminder)
        
        return reminder
    
    @staticmethod
    def mark_all_as_read(db: Session, user_id: int) -> int:
        count = db.query(Reminder).filter(
            and_(
                Reminder.user_id == user_id,
                Reminder.read_status == 'unread'
            )
        ).update({
            'read_status': 'read',
            'read_at': datetime.now()
        }, synchronize_session=False)
        db.commit()
        return count
    
    @staticmethod
    def add_response(db: Session, reminder_id: int, response_content: str) -> Optional[Reminder]:
        reminder = db.query(Reminder).filter(Reminder.id == reminder_id).first()
        if not reminder:
            return None
        
        reminder.response_status = '已回复'
        reminder.response_content = response_content
        reminder.response_at = datetime.now()
        
        db.commit()
        db.refresh(reminder)
        
        return reminder
    
    @staticmethod
    def check_and_send_due_reminders(db: Session) -> List[Reminder]:
        reminder_days = BORROW_CONFIG['reminder_days_before_due']
        due_date_threshold = datetime.now() + timedelta(days=reminder_days)
        
        records = db.query(BorrowRecord).filter(
            and_(
                BorrowRecord.status == 'borrowed',
                BorrowRecord.due_date <= due_date_threshold,
                BorrowRecord.due_date > datetime.now()
            )
        ).all()
        
        reminders = []
        for record in records:
            existing_reminder = db.query(Reminder).filter(
                and_(
                    Reminder.borrow_record_id == record.id,
                    Reminder.reminder_type == '即将到期',
                    Reminder.created_at >= datetime.now() - timedelta(days=1)
                )
            ).first()
            
            if not existing_reminder:
                reminder = ReminderService.create_reminder(
                    db, record.id, '即将到期', '系统通知'
                )
                if reminder:
                    reminders.append(reminder)
        
        return reminders
    
    @staticmethod
    def check_and_send_overdue_reminders(db: Session) -> List[Reminder]:
        records = db.query(BorrowRecord).filter(
            and_(
                BorrowRecord.status.in_(['borrowed', 'overdue']),
                BorrowRecord.due_date < datetime.now()
            )
        ).all()
        
        reminders = []
        for record in records:
            if record.status == 'borrowed':
                record.status = 'overdue'
            
            existing_reminder = db.query(Reminder).filter(
                and_(
                    Reminder.borrow_record_id == record.id,
                    Reminder.reminder_type == '已逾期',
                    Reminder.created_at >= datetime.now() - timedelta(days=1)
                )
            ).first()
            
            if not existing_reminder:
                reminder = ReminderService.create_reminder(
                    db, record.id, '已逾期', '系统通知'
                )
                if reminder:
                    reminders.append(reminder)
        
        db.commit()
        return reminders
    
    @staticmethod
    def run_reminder_check(db: Session) -> dict:
        due_reminders = ReminderService.check_and_send_due_reminders(db)
        overdue_reminders = ReminderService.check_and_send_overdue_reminders(db)
        
        return {
            'due_reminders_sent': len(due_reminders),
            'overdue_reminders_sent': len(overdue_reminders),
            'total_reminders_sent': len(due_reminders) + len(overdue_reminders)
        }
    
    @staticmethod
    def get_unread_count(db: Session, user_id: int) -> int:
        return db.query(Reminder).filter(
            and_(
                Reminder.user_id == user_id,
                Reminder.read_status == 'unread'
            )
        ).count()
