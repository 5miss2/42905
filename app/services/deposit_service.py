from typing import List, Optional
from sqlalchemy.orm import Session
from app.models import Deposit, BorrowRecord, User
from datetime import datetime

class DepositService:
    @staticmethod
    def create_deposit(db: Session, user_id: int, amount: int, 
                       payment_method: str = None) -> Optional[Deposit]:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return None
        
        deposit = Deposit(
            user_id=user_id,
            amount=amount,
            payment_method=payment_method,
            status='pending'
        )
        
        db.add(deposit)
        db.commit()
        db.refresh(deposit)
        
        return deposit
    
    @staticmethod
    def get_deposit_by_id(db: Session, deposit_id: int) -> Optional[Deposit]:
        return db.query(Deposit).filter(Deposit.id == deposit_id).first()
    
    @staticmethod
    def get_user_deposits(db: Session, user_id: int, status: str = None) -> List[Deposit]:
        query = db.query(Deposit).filter(Deposit.user_id == user_id)
        if status:
            query = query.filter(Deposit.status == status)
        return query.order_by(Deposit.created_at.desc()).all()
    
    @staticmethod
    def get_deposits_by_borrow_record(db: Session, borrow_record_id: int) -> List[Deposit]:
        borrow_record = db.query(BorrowRecord).filter(
            BorrowRecord.id == borrow_record_id
        ).first()
        if borrow_record and borrow_record.deposit_id:
            deposit = db.query(Deposit).filter(
                Deposit.id == borrow_record.deposit_id
            ).first()
            return [deposit] if deposit else []
        return []
    
    @staticmethod
    def confirm_payment(db: Session, deposit_id: int, transaction_id: str = None,
                       payment_method: str = None) -> Optional[Deposit]:
        deposit = db.query(Deposit).filter(Deposit.id == deposit_id).first()
        if not deposit or deposit.status != 'pending':
            return None
        
        deposit.status = 'paid'
        deposit.paid_at = datetime.now()
        if transaction_id:
            deposit.transaction_id = transaction_id
        if payment_method:
            deposit.payment_method = payment_method
        
        borrow_record = db.query(BorrowRecord).filter(
            BorrowRecord.deposit_id == deposit_id
        ).first()
        if borrow_record:
            borrow_record.deposit_status = 'paid'
        
        db.commit()
        db.refresh(deposit)
        
        return deposit
    
    @staticmethod
    def refund_deposit(db: Session, deposit_id: int, refund_method: str = None,
                       refund_transaction_id: str = None, notes: str = None) -> Optional[Deposit]:
        deposit = db.query(Deposit).filter(Deposit.id == deposit_id).first()
        if not deposit or deposit.status != 'paid':
            return None
        
        deposit.status = 'refunded'
        deposit.refunded_at = datetime.now()
        if refund_method:
            deposit.refund_method = refund_method
        if refund_transaction_id:
            deposit.refund_transaction_id = refund_transaction_id
        if notes:
            deposit.notes = notes
        
        borrow_record = db.query(BorrowRecord).filter(
            BorrowRecord.deposit_id == deposit_id
        ).first()
        if borrow_record:
            borrow_record.deposit_status = 'refunded'
        
        db.commit()
        db.refresh(deposit)
        
        return deposit
    
    @staticmethod
    def get_total_deposit_amount(db: Session, status: str = None) -> int:
        query = db.query(Deposit)
        if status:
            query = query.filter(Deposit.status == status)
        deposits = query.all()
        return sum(d.amount for d in deposits)
    
    @staticmethod
    def get_pending_deposits(db: Session) -> List[Deposit]:
        return db.query(Deposit).filter(
            Deposit.status == 'pending'
        ).order_by(Deposit.created_at.asc()).all()
    
    @staticmethod
    def get_paid_deposits(db: Session) -> List[Deposit]:
        return db.query(Deposit).filter(
            Deposit.status == 'paid'
        ).order_by(Deposit.created_at.desc()).all()
