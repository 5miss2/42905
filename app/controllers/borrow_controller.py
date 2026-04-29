from typing import List, Optional, Tuple, Dict
from sqlalchemy.orm import Session
from app.models import BorrowRecord, Document, User
from app.services import BorrowService, DocumentService, UserService, DepositService
from app.controllers import AuthController
from config.settings import BORROW_CONFIG, BORROW_STATUS
from datetime import datetime

class BorrowController:
    def __init__(self, db: Session, auth_controller: AuthController):
        self.db = db
        self.auth = auth_controller
    
    def create_borrow_request(self, document_id: int, borrow_purpose: str, 
                               borrow_days: int = None) -> Tuple[bool, str]:
        if not self.auth.is_logged_in():
            return False, "请先登录"
        
        if not borrow_purpose or not borrow_purpose.strip():
            return False, "借阅用途不能为空"
        
        document = DocumentService.get_document_by_id(self.db, document_id)
        if not document:
            return False, "证件不存在"
        
        if document.status != 'available':
            return False, f"证件当前状态不可借阅: {document.status}"
        
        if borrow_days is None:
            borrow_days = BORROW_CONFIG['default_borrow_days']
        
        if borrow_days > BORROW_CONFIG['max_borrow_days']:
            return False, f"借阅天数不能超过 {BORROW_CONFIG['max_borrow_days']} 天"
        
        record = BorrowService.create_borrow_request(
            self.db, self.auth.current_user.id, document_id, 
            borrow_purpose, borrow_days
        )
        
        if record:
            due_date = record.due_date.strftime('%Y-%m-%d') if record.due_date else '未知'
            msg = f"借阅申请已提交，预计到期日期: {due_date}"
            if document.deposit_amount > 0:
                msg += f"\n需要支付押金: {document.deposit_amount} 元"
            return True, msg
        
        return False, "借阅申请创建失败"
    
    def get_user_borrow_records(self, status: str = None) -> Tuple[bool, List[dict]]:
        if not self.auth.is_logged_in():
            return False, []
        
        records = BorrowService.get_user_borrow_records(
            self.db, self.auth.current_user.id, status
        )
        return True, [self._enrich_borrow_record(r) for r in records]
    
    def get_pending_requests(self) -> Tuple[bool, List[dict]]:
        if not self.auth.is_librarian():
            return False, []
        
        records = BorrowService.get_pending_requests(self.db)
        return True, [self._enrich_borrow_record(r) for r in records]
    
    def get_approved_records(self) -> Tuple[bool, List[dict]]:
        if not self.auth.is_librarian():
            return False, []
        
        records = BorrowService.get_approved_records(self.db)
        return True, [self._enrich_borrow_record(r) for r in records]
    
    def approve_borrow_request(self, record_id: int) -> Tuple[bool, str]:
        if not self.auth.is_librarian():
            return False, "没有权限审批借阅申请"
        
        record = BorrowService.approve_borrow_request(
            self.db, record_id, self.auth.current_user.id
        )
        
        if record:
            return True, "借阅申请已批准"
        return False, "审批失败，请检查申请状态"
    
    def reject_borrow_request(self, record_id: int, reason: str) -> Tuple[bool, str]:
        if not self.auth.is_librarian():
            return False, "没有权限拒绝借阅申请"
        
        if not reason or not reason.strip():
            return False, "拒绝理由不能为空"
        
        record = BorrowService.reject_borrow_request(
            self.db, record_id, self.auth.current_user.id, reason
        )
        
        if record:
            return True, "借阅申请已拒绝"
        return False, "操作失败，请检查申请状态"
    
    def validate_borrow_for_confirm(self, record_id: int) -> Tuple[bool, List[str]]:
        if not self.auth.is_librarian():
            return False, ["没有权限"]
        
        return BorrowService.validate_borrow_for_confirm(self.db, record_id)
    
    def confirm_borrow(self, record_id: int, borrow_date: datetime = None,
                       borrow_notes: str = None, force: bool = False) -> Tuple[bool, str]:
        if not self.auth.is_librarian():
            return False, "没有权限确认借出"
        
        success, message, record = BorrowService.confirm_borrow(
            self.db, record_id, self.auth.current_user.id,
            borrow_date, borrow_notes, force
        )
        
        return success, message
    
    def batch_confirm_borrow(self, record_ids: List[int], 
                              borrow_date: datetime = None) -> Dict[str, any]:
        if not self.auth.is_librarian():
            return {
                'success': [],
                'failed': [{'id': rid, 'message': '没有权限'} for rid in record_ids],
                'total': len(record_ids),
                'success_count': 0,
                'failed_count': len(record_ids)
            }
        
        return BorrowService.batch_confirm_borrow(
            self.db, record_ids, self.auth.current_user.id, borrow_date
        )
    
    def extend_borrow(self, record_id: int, extend_days: int, 
                      reason: str = None) -> Tuple[bool, str]:
        if not self.auth.is_librarian():
            return False, "没有权限进行延期操作"
        
        if extend_days <= 0:
            return False, "延期天数必须大于0"
        
        max_extend_days = BORROW_CONFIG.get('max_extend_days', 30)
        if extend_days > max_extend_days:
            return False, f"单次延期天数不能超过 {max_extend_days} 天"
        
        record = BorrowService.get_borrow_record_by_id(self.db, record_id)
        if record:
            max_extensions = BORROW_CONFIG.get('max_extensions', 3)
            if (record.extension_count or 0) >= max_extensions:
                return False, f"已达到最大延期次数 {max_extensions} 次"
        
        success, message, record = BorrowService.extend_borrow(
            self.db, record_id, extend_days, self.auth.current_user.id, reason
        )
        
        return success, message
    
    def return_document(self, record_id: int, notes: str = None,
                        return_date: datetime = None) -> Tuple[bool, str]:
        if not self.auth.is_librarian():
            return False, "没有权限确认归还"
        
        success, message, record = BorrowService.return_document(
            self.db, record_id, self.auth.current_user.id, notes, return_date
        )
        
        return success, message
    
    def get_overdue_records(self) -> Tuple[bool, List[dict]]:
        if not self.auth.is_librarian():
            return False, []
        
        records = BorrowService.get_overdue_records(self.db)
        return True, [self._enrich_borrow_record(r) for r in records]
    
    def get_borrow_record_detail(self, record_id: int) -> Tuple[bool, dict]:
        if not self.auth.is_logged_in():
            return False, {"error": "请先登录"}
        
        record = BorrowService.get_borrow_record_by_id(self.db, record_id)
        if not record:
            return False, {"error": "借阅记录不存在"}
        
        if not self.auth.is_librarian() and record.user_id != self.auth.current_user.id:
            return False, {"error": "没有权限查看此记录"}
        
        return True, self._enrich_borrow_record(record)
    
    def _enrich_borrow_record(self, record: BorrowRecord) -> dict:
        result = record.to_dict()
        
        document = DocumentService.get_document_by_id(self.db, record.document_id)
        if document:
            result['document'] = document.to_dict()
        
        user = UserService.get_user_by_id(self.db, record.user_id)
        if user:
            result['user'] = {'id': user.id, 'name': user.name, 'username': user.username}
        
        if record.approved_by:
            approver = UserService.get_user_by_id(self.db, record.approved_by)
            if approver:
                result['approver'] = {'id': approver.id, 'name': approver.name}
        
        if record.borrowed_by:
            borrowed_by = UserService.get_user_by_id(self.db, record.borrowed_by)
            if borrowed_by:
                result['borrowed_by_user'] = {'id': borrowed_by.id, 'name': borrowed_by.name}
        
        if record.returned_by:
            returned_by = UserService.get_user_by_id(self.db, record.returned_by)
            if returned_by:
                result['returned_by_user'] = {'id': returned_by.id, 'name': returned_by.name}
        
        if record.deposit_id:
            deposit = DepositService.get_deposit_by_id(self.db, record.deposit_id)
            if deposit:
                result['deposit_info'] = deposit.to_dict()
        
        return result
    
    def get_borrow_status_list(self) -> dict:
        return BORROW_STATUS
    
    def get_extend_config(self) -> dict:
        return {
            'max_extend_days': BORROW_CONFIG.get('max_extend_days', 30),
            'max_extensions': BORROW_CONFIG.get('max_extensions', 3)
        }
