from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.models import BorrowRecord, Document, User, Deposit
from datetime import datetime, timedelta
from config.settings import BORROW_CONFIG

class BorrowService:
    @staticmethod
    def create_borrow_request(db: Session, user_id: int, document_id: int, 
                               borrow_purpose: str, borrow_days: int = None) -> Optional[BorrowRecord]:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return None
        
        document = db.query(Document).filter(Document.id == document_id).first()
        if not document or document.status != 'available':
            return None
        
        active_borrows = db.query(BorrowRecord).filter(
            and_(
                BorrowRecord.user_id == user_id,
                BorrowRecord.status.in_(['pending', 'approved', 'borrowed'])
            )
        ).count()
        
        if active_borrows >= BORROW_CONFIG['max_borrow_per_user']:
            return None
        
        if borrow_days is None:
            borrow_days = BORROW_CONFIG['default_borrow_days']
        else:
            borrow_days = min(borrow_days, BORROW_CONFIG['max_borrow_days'])
        
        deposit_id = None
        if document.deposit_amount > 0:
            deposit = Deposit(
                user_id=user_id,
                amount=document.deposit_amount,
                status='pending'
            )
            db.add(deposit)
            db.flush()
            deposit_id = deposit.id
        
        borrow_record = BorrowRecord(
            document_id=document_id,
            user_id=user_id,
            borrow_purpose=borrow_purpose,
            borrow_date=datetime.now(),
            due_date=datetime.now() + timedelta(days=borrow_days),
            status='pending',
            deposit_amount=document.deposit_amount,
            deposit_status='pending' if document.deposit_amount > 0 else 'none',
            deposit_id=deposit_id
        )
        
        db.add(borrow_record)
        db.commit()
        db.refresh(borrow_record)
        
        return borrow_record
    
    @staticmethod
    def get_borrow_record_by_id(db: Session, record_id: int) -> Optional[BorrowRecord]:
        return db.query(BorrowRecord).filter(BorrowRecord.id == record_id).first()
    
    @staticmethod
    def get_user_borrow_records(db: Session, user_id: int, status: Optional[str] = None) -> List[BorrowRecord]:
        query = db.query(BorrowRecord).filter(BorrowRecord.user_id == user_id)
        if status:
            query = query.filter(BorrowRecord.status == status)
        return query.order_by(BorrowRecord.created_at.desc()).all()
    
    @staticmethod
    def get_pending_requests(db: Session) -> List[BorrowRecord]:
        return db.query(BorrowRecord).filter(
            BorrowRecord.status == 'pending'
        ).order_by(BorrowRecord.created_at.asc()).all()
    
    @staticmethod
    def approve_borrow_request(db: Session, record_id: int, approver_id: int) -> Optional[BorrowRecord]:
        record = db.query(BorrowRecord).filter(BorrowRecord.id == record_id).first()
        if not record or record.status != 'pending':
            return None
        
        record.status = 'approved'
        record.approved_by = approver_id
        record.approved_at = datetime.now()
        
        db.commit()
        db.refresh(record)
        
        return record
    
    @staticmethod
    def reject_borrow_request(db: Session, record_id: int, approver_id: int, 
                               rejection_reason: str) -> Optional[BorrowRecord]:
        record = db.query(BorrowRecord).filter(BorrowRecord.id == record_id).first()
        if not record or record.status != 'pending':
            return None
        
        record.status = 'rejected'
        record.approved_by = approver_id
        record.approved_at = datetime.now()
        record.rejection_reason = rejection_reason
        
        db.commit()
        db.refresh(record)
        
        return record
    
    @staticmethod
    def confirm_borrow(db: Session, record_id: int) -> Optional[BorrowRecord]:
        record = db.query(BorrowRecord).filter(BorrowRecord.id == record_id).first()
        if not record or record.status != 'approved':
            return None
        
        if record.deposit_amount > 0 and record.deposit_status != 'paid':
            return None
        
        document = db.query(Document).filter(Document.id == record.document_id).first()
        if document:
            document.status = 'borrowed'
        
        record.status = 'borrowed'
        record.borrow_date = datetime.now()
        
        db.commit()
        db.refresh(record)
        
        return record
    
    @staticmethod
    def return_document(db: Session, record_id: int, notes: str = None) -> Optional[BorrowRecord]:
        record = db.query(BorrowRecord).filter(BorrowRecord.id == record_id).first()
        if not record or record.status not in ['borrowed', 'overdue']:
            return None
        
        document = db.query(Document).filter(Document.id == record.document_id).first()
        if document:
            document.status = 'available'
        
        record.status = 'returned'
        record.actual_return_date = datetime.now()
        if notes:
            record.notes = notes
        
        db.commit()
        db.refresh(record)
        
        return record
    
    @staticmethod
    def get_overdue_records(db: Session) -> List[BorrowRecord]:
        now = datetime.now()
        records = db.query(BorrowRecord).filter(
            and_(
                BorrowRecord.status.in_(['borrowed', 'overdue']),
                BorrowRecord.due_date < now
            )
        ).all()
        
        for record in records:
            if record.status == 'borrowed':
                record.status = 'overdue'
        
        db.commit()
        return records
    
    @staticmethod
    def update_overdue_status(db: Session) -> int:
        now = datetime.now()
        count = db.query(BorrowRecord).filter(
            and_(
                BorrowRecord.status == 'borrowed',
                BorrowRecord.due_date < now
            )
        ).update({'status': 'overdue'}, synchronize_session=False)
        db.commit()
        return count
    
    @staticmethod
    def get_borrow_statistics(db: Session, start_date: datetime = None, 
                              end_date: datetime = None) -> dict:
        query = db.query(BorrowRecord)
        
        if start_date:
            query = query.filter(BorrowRecord.borrow_date >= start_date)
        if end_date:
            query = query.filter(BorrowRecord.borrow_date <= end_date)
        
        records = query.all()
        
        return {
            'total_borrows': len(records),
            'pending': sum(1 for r in records if r.status == 'pending'),
            'approved': sum(1 for r in records if r.status == 'approved'),
            'borrowed': sum(1 for r in records if r.status == 'borrowed'),
            'returned': sum(1 for r in records if r.status == 'returned'),
            'overdue': sum(1 for r in records if r.status == 'overdue'),
            'rejected': sum(1 for r in records if r.status == 'rejected')
        }
