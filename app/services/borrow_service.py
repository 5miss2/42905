from typing import List, Optional, Tuple, Dict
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
        
        due_date = datetime.now() + timedelta(days=borrow_days)
        
        borrow_record = BorrowRecord(
            document_id=document_id,
            user_id=user_id,
            borrow_purpose=borrow_purpose,
            borrow_date=datetime.now(),
            due_date=due_date,
            original_due_date=due_date,
            status='pending',
            deposit_amount=document.deposit_amount,
            deposit_status='pending' if document.deposit_amount > 0 else 'none',
            deposit_id=deposit_id,
            extension_count=0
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
    def get_approved_records(db: Session) -> List[BorrowRecord]:
        return db.query(BorrowRecord).filter(
            BorrowRecord.status == 'approved'
        ).order_by(BorrowRecord.approved_at.asc()).all()
    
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
    def confirm_borrow(db: Session, record_id: int, borrowed_by_id: int,
                       borrow_date: datetime = None, borrow_notes: str = None,
                       force: bool = False) -> Tuple[bool, str, Optional[BorrowRecord]]:
        record = db.query(BorrowRecord).filter(BorrowRecord.id == record_id).first()
        if not record:
            return False, "借阅记录不存在", None
        
        if record.status != 'approved':
            return False, f"当前状态为 {record.status}，只有已批准的记录可以借出", None
        
        if not force and record.deposit_amount > 0 and record.deposit_status != 'paid':
            return False, f"需要先支付押金 {record.deposit_amount} 元（使用force=True可强制借出）", None
        
        document = db.query(Document).filter(Document.id == record.document_id).first()
        if not document:
            return False, "关联的证件不存在", None
        
        if document.status != 'available':
            return False, f"证件当前状态为 {document.status}，不可借出", None
        
        actual_borrow_date = borrow_date if borrow_date else datetime.now()
        
        document.status = 'borrowed'
        
        record.status = 'borrowed'
        record.borrow_date = actual_borrow_date
        record.borrowed_by = borrowed_by_id
        record.borrowed_at = actual_borrow_date
        if borrow_notes:
            record.borrow_notes = borrow_notes
        
        db.commit()
        db.refresh(record)
        
        return True, "借出确认成功", record
    
    @staticmethod
    def batch_confirm_borrow(db: Session, record_ids: List[int], borrowed_by_id: int,
                              borrow_date: datetime = None) -> Dict[str, any]:
        results = {
            'success': [],
            'failed': [],
            'total': len(record_ids)
        }
        
        for record_id in record_ids:
            try:
                success, message, record = BorrowService.confirm_borrow(
                    db, record_id, borrowed_by_id, borrow_date
                )
                if success:
                    results['success'].append({
                        'id': record_id,
                        'message': message
                    })
                else:
                    results['failed'].append({
                        'id': record_id,
                        'message': message
                    })
            except Exception as e:
                results['failed'].append({
                    'id': record_id,
                    'message': str(e)
                })
        
        results['success_count'] = len(results['success'])
        results['failed_count'] = len(results['failed'])
        
        return results
    
    @staticmethod
    def extend_borrow(db: Session, record_id: int, extend_days: int,
                      extended_by_id: int, reason: str = None) -> Tuple[bool, str, Optional[BorrowRecord]]:
        record = db.query(BorrowRecord).filter(BorrowRecord.id == record_id).first()
        if not record:
            return False, "借阅记录不存在", None
        
        if record.status not in ['borrowed', 'overdue']:
            return False, f"当前状态为 {record.status}，无法延期", None
        
        if extend_days <= 0:
            return False, "延期天数必须大于0", None
        
        max_extend_days = BORROW_CONFIG.get('max_extend_days', 30)
        if extend_days > max_extend_days:
            return False, f"单次延期天数不能超过 {max_extend_days} 天", None
        
        if not record.due_date:
            return False, "到期日期为空，无法延期", None
        
        old_due_date = record.due_date
        new_due_date = old_due_date + timedelta(days=extend_days)
        
        record.due_date = new_due_date
        record.extension_count = (record.extension_count or 0) + 1
        
        if reason:
            existing_notes = record.notes or ""
            extension_note = f"\n[延期记录] 原到期: {old_due_date.strftime('%Y-%m-%d')}, 延期{extend_days}天, 新到期: {new_due_date.strftime('%Y-%m-%d')}"
            if reason:
                extension_note += f", 原因: {reason}"
            record.notes = existing_notes + extension_note
        
        db.commit()
        db.refresh(record)
        
        return True, f"延期成功，新到期日期: {new_due_date.strftime('%Y-%m-%d')}", record
    
    @staticmethod
    def return_document(db: Session, record_id: int, returned_by_id: int,
                        notes: str = None, return_date: datetime = None,
                        force: bool = False) -> Tuple[bool, str, Optional[BorrowRecord]]:
        record = db.query(BorrowRecord).filter(BorrowRecord.id == record_id).first()
        if not record:
            return False, "借阅记录不存在", None
        
        if record.status not in ['borrowed', 'overdue']:
            return False, f"当前状态为 {record.status}，无法归还", None
        
        document = db.query(Document).filter(Document.id == record.document_id).first()
        if document:
            document.status = 'available'
        
        actual_return_date = return_date if return_date else datetime.now()
        
        record.status = 'returned'
        record.actual_return_date = actual_return_date
        record.returned_by = returned_by_id
        
        if notes:
            if record.notes:
                record.notes += f"\n[归还备注] {notes}"
            else:
                record.notes = f"[归还备注] {notes}"
        
        db.commit()
        db.refresh(record)
        
        return True, "归还确认成功", record
    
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
    
    @staticmethod
    def validate_borrow_for_confirm(db: Session, record_id: int) -> Tuple[bool, List[str]]:
        record = db.query(BorrowRecord).filter(BorrowRecord.id == record_id).first()
        if not record:
            return False, ["借阅记录不存在"]
        
        issues = []
        
        if record.status != 'approved':
            issues.append(f"状态为 {record.status}，需要先审批通过")
        
        if record.deposit_amount > 0 and record.deposit_status != 'paid':
            issues.append(f"押金未支付（金额: {record.deposit_amount} 元）")
        
        document = db.query(Document).filter(Document.id == record.document_id).first()
        if not document:
            issues.append("关联的证件不存在")
        elif document.status != 'available':
            issues.append(f"证件状态为 {document.status}，不可借出")
        
        return len(issues) == 0, issues
