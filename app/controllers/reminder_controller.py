from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from app.models import Reminder, BorrowRecord, Document
from app.services import ReminderService, BorrowService, DocumentService
from app.controllers import AuthController

class ReminderController:
    def __init__(self, db: Session, auth_controller: AuthController):
        self.db = db
        self.auth = auth_controller
    
    def get_user_reminders(self, read_status: str = None) -> Tuple[bool, List[dict]]:
        if not self.auth.is_logged_in():
            return False, []
        
        reminders = ReminderService.get_user_reminders(
            self.db, self.auth.current_user.id, read_status
        )
        return True, [self._enrich_reminder(r) for r in reminders]
    
    def get_unread_count(self) -> Tuple[bool, int]:
        if not self.auth.is_logged_in():
            return False, 0
        
        count = ReminderService.get_unread_count(self.db, self.auth.current_user.id)
        return True, count
    
    def mark_as_read(self, reminder_id: int) -> Tuple[bool, str]:
        if not self.auth.is_logged_in():
            return False, "请先登录"
        
        reminder = ReminderService.get_reminder_by_id(self.db, reminder_id)
        if not reminder:
            return False, "提醒不存在"
        
        if reminder.user_id != self.auth.current_user.id and not self.auth.is_librarian():
            return False, "没有权限操作此提醒"
        
        reminder = ReminderService.mark_as_read(self.db, reminder_id)
        if reminder:
            return True, "已标记为已读"
        return False, "操作失败"
    
    def mark_all_as_read(self) -> Tuple[bool, str]:
        if not self.auth.is_logged_in():
            return False, "请先登录"
        
        count = ReminderService.mark_all_as_read(self.db, self.auth.current_user.id)
        return True, f"已标记 {count} 条提醒为已读"
    
    def respond_to_reminder(self, reminder_id: int, response_content: str) -> Tuple[bool, str]:
        if not self.auth.is_logged_in():
            return False, "请先登录"
        
        if not response_content or not response_content.strip():
            return False, "回复内容不能为空"
        
        reminder = ReminderService.get_reminder_by_id(self.db, reminder_id)
        if not reminder:
            return False, "提醒不存在"
        
        if reminder.user_id != self.auth.current_user.id:
            return False, "没有权限回复此提醒"
        
        reminder = ReminderService.add_response(self.db, reminder_id, response_content)
        if reminder:
            return True, "回复成功"
        return False, "回复失败"
    
    def run_reminder_check(self) -> Tuple[bool, dict]:
        if not self.auth.is_librarian():
            return False, {"error": "没有权限执行提醒检查"}
        
        result = ReminderService.run_reminder_check(self.db)
        return True, result
    
    def get_reminder_detail(self, reminder_id: int) -> Tuple[bool, dict]:
        if not self.auth.is_logged_in():
            return False, {"error": "请先登录"}
        
        reminder = ReminderService.get_reminder_by_id(self.db, reminder_id)
        if not reminder:
            return False, {"error": "提醒不存在"}
        
        if reminder.user_id != self.auth.current_user.id and not self.auth.is_librarian():
            return False, {"error": "没有权限查看此提醒"}
        
        return True, self._enrich_reminder(reminder)
    
    def _enrich_reminder(self, reminder: Reminder) -> dict:
        result = reminder.to_dict()
        
        borrow_record = BorrowService.get_borrow_record_by_id(self.db, reminder.borrow_record_id)
        if borrow_record:
            result['borrow_record'] = {
                'id': borrow_record.id,
                'status': borrow_record.status,
                'due_date': borrow_record.due_date.strftime('%Y-%m-%d') if borrow_record.due_date else None
            }
            
            document = DocumentService.get_document_by_id(self.db, borrow_record.document_id)
            if document:
                result['document'] = {
                    'id': document.id,
                    'document_number': document.document_number,
                    'document_type': document.document_type,
                    'owner_name': document.owner_name
                }
        
        return result
