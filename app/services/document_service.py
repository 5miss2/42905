from typing import List, Optional
from sqlalchemy.orm import Session
from app.models import Document
from datetime import datetime

class DocumentService:
    @staticmethod
    def add_document(db: Session, document_data: dict) -> Document:
        document = Document(
            document_number=document_data['document_number'],
            document_type=document_data['document_type'],
            owner_name=document_data['owner_name'],
            owner_id_card=document_data.get('owner_id_card'),
            issue_date=document_data.get('issue_date'),
            expiry_date=document_data.get('expiry_date'),
            status='available',
            location=document_data.get('location'),
            deposit_amount=document_data.get('deposit_amount', 0),
            description=document_data.get('description')
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        return document
    
    @staticmethod
    def get_document_by_id(db: Session, document_id: int) -> Optional[Document]:
        return db.query(Document).filter(Document.id == document_id).first()
    
    @staticmethod
    def get_document_by_number(db: Session, document_number: str) -> Optional[Document]:
        return db.query(Document).filter(Document.document_number == document_number).first()
    
    @staticmethod
    def get_all_documents(db: Session, document_type: Optional[str] = None, 
                          status: Optional[str] = None) -> List[Document]:
        query = db.query(Document)
        if document_type:
            query = query.filter(Document.document_type == document_type)
        if status:
            query = query.filter(Document.status == status)
        return query.all()
    
    @staticmethod
    def update_document(db: Session, document_id: int, update_data: dict) -> Optional[Document]:
        document = db.query(Document).filter(Document.id == document_id).first()
        if document:
            for key, value in update_data.items():
                if hasattr(document, key) and value is not None:
                    setattr(document, key, value)
            db.commit()
            db.refresh(document)
        return document
    
    @staticmethod
    def delete_document(db: Session, document_id: int) -> bool:
        document = db.query(Document).filter(Document.id == document_id).first()
        if document:
            db.delete(document)
            db.commit()
            return True
        return False
    
    @staticmethod
    def search_documents(db: Session, keyword: str) -> List[Document]:
        return db.query(Document).filter(
            (Document.document_number.contains(keyword)) |
            (Document.owner_name.contains(keyword)) |
            (Document.document_type.contains(keyword))
        ).all()
    
    @staticmethod
    def get_available_documents(db: Session) -> List[Document]:
        return db.query(Document).filter(Document.status == 'available').all()
    
    @staticmethod
    def get_borrowed_documents(db: Session) -> List[Document]:
        return db.query(Document).filter(Document.status == 'borrowed').all()
