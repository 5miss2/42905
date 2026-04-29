from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from app.models import Document, BorrowRecord
from app.services import DocumentService, BorrowService
from app.controllers import AuthController
from config.settings import DOCUMENT_TYPES

class DocumentController:
    def __init__(self, db: Session, auth_controller: AuthController):
        self.db = db
        self.auth = auth_controller
    
    def add_document(self, document_data: dict) -> Tuple[bool, str]:
        if not self.auth.is_librarian():
            return False, "没有权限添加证件"
        
        required_fields = ['document_number', 'document_type', 'owner_name']
        for field in required_fields:
            if field not in document_data or not document_data[field]:
                return False, f"缺少必要字段: {field}"
        
        if document_data['document_type'] not in DOCUMENT_TYPES:
            return False, f"证件类型无效，有效类型: {', '.join(DOCUMENT_TYPES.keys())}"
        
        existing = DocumentService.get_document_by_number(
            self.db, document_data['document_number']
        )
        if existing:
            return False, "证件编号已存在"
        
        document = DocumentService.add_document(self.db, document_data)
        if document:
            return True, f"证件 {document.document_number} 添加成功"
        return False, "添加失败"
    
    def get_document_by_id(self, document_id: int) -> Tuple[bool, dict]:
        if not self.auth.is_logged_in():
            return False, {"error": "请先登录"}
        
        document = DocumentService.get_document_by_id(self.db, document_id)
        if not document:
            return False, {"error": "证件不存在"}
        
        return True, document.to_dict()
    
    def get_all_documents(self, document_type: str = None, status: str = None) -> Tuple[bool, List[dict]]:
        if not self.auth.is_logged_in():
            return False, []
        
        documents = DocumentService.get_all_documents(self.db, document_type, status)
        return True, [doc.to_dict() for doc in documents]
    
    def search_documents(self, keyword: str) -> Tuple[bool, List[dict]]:
        if not self.auth.is_logged_in():
            return False, []
        
        documents = DocumentService.search_documents(self.db, keyword)
        return True, [doc.to_dict() for doc in documents]
    
    def update_document(self, document_id: int, update_data: dict) -> Tuple[bool, str]:
        if not self.auth.is_librarian():
            return False, "没有权限修改证件"
        
        document = DocumentService.get_document_by_id(self.db, document_id)
        if not document:
            return False, "证件不存在"
        
        if 'document_number' in update_data:
            existing = DocumentService.get_document_by_number(self.db, update_data['document_number'])
            if existing and existing.id != document_id:
                return False, "证件编号已存在"
        
        if 'document_type' in update_data and update_data['document_type'] not in DOCUMENT_TYPES:
            return False, f"证件类型无效，有效类型: {', '.join(DOCUMENT_TYPES.keys())}"
        
        updated = DocumentService.update_document(self.db, document_id, update_data)
        if updated:
            return True, "证件信息更新成功"
        return False, "更新失败"
    
    def delete_document(self, document_id: int) -> Tuple[bool, str]:
        if not self.auth.is_admin():
            return False, "只有管理员可以删除证件"
        
        document = DocumentService.get_document_by_id(self.db, document_id)
        if not document:
            return False, "证件不存在"
        
        active_borrows = self.db.query(BorrowRecord).filter(
            BorrowRecord.document_id == document_id,
            BorrowRecord.status.in_(['pending', 'approved', 'borrowed', 'overdue'])
        ).count()
        
        if active_borrows > 0:
            return False, "该证件有未完成的借阅记录，无法删除"
        
        deleted = DocumentService.delete_document(self.db, document_id)
        if deleted:
            return True, "证件删除成功"
        return False, "删除失败"
    
    def get_available_documents(self) -> Tuple[bool, List[dict]]:
        if not self.auth.is_logged_in():
            return False, []
        
        documents = DocumentService.get_available_documents(self.db)
        return True, [doc.to_dict() for doc in documents]
    
    def get_document_types(self) -> List[str]:
        return list(DOCUMENT_TYPES.keys())
