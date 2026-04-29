from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from app.models import Deposit, BorrowRecord, User
from app.services import DepositService, BorrowService, UserService
from app.controllers import AuthController
from config.settings import DEPOSIT_STATUS

class DepositController:
    def __init__(self, db: Session, auth_controller: AuthController):
        self.db = db
        self.auth = auth_controller
    
    def get_user_deposits(self, status: str = None) -> Tuple[bool, List[dict]]:
        if not self.auth.is_logged_in():
            return False, []
        
        deposits = DepositService.get_user_deposits(
            self.db, self.auth.current_user.id, status
        )
        return True, [d.to_dict() for d in deposits]
    
    def get_all_deposits(self, status: str = None) -> Tuple[bool, List[dict]]:
        if not self.auth.is_librarian():
            return False, []
        
        query = self.db.query(Deposit)
        if status:
            query = query.filter(Deposit.status == status)
        deposits = query.order_by(Deposit.created_at.desc()).all()
        
        result = []
        for d in deposits:
            deposit_dict = d.to_dict()
            user = UserService.get_user_by_id(self.db, d.user_id)
            if user:
                deposit_dict['user'] = {'id': user.id, 'name': user.name, 'username': user.username}
            result.append(deposit_dict)
        
        return True, result
    
    def get_deposit_by_id(self, deposit_id: int) -> Tuple[bool, dict]:
        if not self.auth.is_logged_in():
            return False, {"error": "请先登录"}
        
        deposit = DepositService.get_deposit_by_id(self.db, deposit_id)
        if not deposit:
            return False, {"error": "押金记录不存在"}
        
        if not self.auth.is_librarian() and deposit.user_id != self.auth.current_user.id:
            return False, {"error": "没有权限查看此记录"}
        
        result = deposit.to_dict()
        user = UserService.get_user_by_id(self.db, deposit.user_id)
        if user:
            result['user'] = {'id': user.id, 'name': user.name, 'username': user.username}
        
        return True, result
    
    def confirm_payment(self, deposit_id: int, payment_method: str = None, 
                        transaction_id: str = None) -> Tuple[bool, str]:
        if not self.auth.is_librarian():
            return False, "没有权限确认支付"
        
        deposit = DepositService.confirm_payment(
            self.db, deposit_id, transaction_id, payment_method
        )
        
        if deposit:
            return True, f"押金支付确认成功，金额: {deposit.amount} 元"
        return False, "操作失败，请检查押金状态"
    
    def refund_deposit(self, deposit_id: int, refund_method: str = None,
                       refund_transaction_id: str = None, notes: str = None) -> Tuple[bool, str]:
        if not self.auth.is_librarian():
            return False, "没有权限退还押金"
        
        deposit = DepositService.refund_deposit(
            self.db, deposit_id, refund_method, refund_transaction_id, notes
        )
        
        if deposit:
            return True, f"押金退还成功，金额: {deposit.amount} 元"
        return False, "操作失败，请检查押金状态"
    
    def get_pending_deposits(self) -> Tuple[bool, List[dict]]:
        if not self.auth.is_librarian():
            return False, []
        
        deposits = DepositService.get_pending_deposits(self.db)
        result = []
        for d in deposits:
            deposit_dict = d.to_dict()
            user = UserService.get_user_by_id(self.db, d.user_id)
            if user:
                deposit_dict['user'] = {'id': user.id, 'name': user.name, 'username': user.username}
            result.append(deposit_dict)
        
        return True, result
    
    def get_deposit_statistics(self) -> Tuple[bool, dict]:
        if not self.auth.is_librarian():
            return False, {}
        
        total_paid = DepositService.get_total_deposit_amount(self.db, 'paid')
        total_pending = DepositService.get_total_deposit_amount(self.db, 'pending')
        total_refunded = DepositService.get_total_deposit_amount(self.db, 'refunded')
        
        return True, {
            'total_paid': total_paid,
            'total_pending': total_pending,
            'total_refunded': total_refunded,
            'current_held': total_paid - total_refunded
        }
    
    def get_deposit_status_list(self) -> dict:
        return DEPOSIT_STATUS
