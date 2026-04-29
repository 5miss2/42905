from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.models import User, BorrowRecord
from datetime import datetime
import hashlib

class UserService:
    @staticmethod
    def create_user(db: Session, user_data: dict) -> Optional[User]:
        existing_user = db.query(User).filter(
            User.username == user_data['username']
        ).first()
        if existing_user:
            return None
        
        user = User(
            username=user_data['username'],
            password=hashlib.sha256(user_data['password'].encode()).hexdigest(),
            name=user_data['name'],
            email=user_data.get('email'),
            phone=user_data.get('phone'),
            role=user_data.get('role', 'user'),
            department=user_data.get('department')
        )
        
        db.add(user)
        db.commit()
        db.refresh(user)
        
        return user
    
    @staticmethod
    def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
        return db.query(User).filter(User.id == user_id).first()
    
    @staticmethod
    def get_user_by_username(db: Session, username: str) -> Optional[User]:
        return db.query(User).filter(User.username == username).first()
    
    @staticmethod
    def get_all_users(db: Session, role: str = None) -> List[User]:
        query = db.query(User)
        if role:
            query = query.filter(User.role == role)
        return query.order_by(User.created_at.desc()).all()
    
    @staticmethod
    def update_user(db: Session, user_id: int, update_data: dict) -> Optional[User]:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return None
        
        for key, value in update_data.items():
            if key == 'password' and value:
                setattr(user, key, hashlib.sha256(value.encode()).hexdigest())
            elif hasattr(user, key) and value is not None and key != 'password':
                setattr(user, key, value)
        
        db.commit()
        db.refresh(user)
        
        return user
    
    @staticmethod
    def delete_user(db: Session, user_id: int) -> bool:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return False
        
        active_borrows = db.query(BorrowRecord).filter(
            and_(
                BorrowRecord.user_id == user_id,
                BorrowRecord.status.in_(['pending', 'approved', 'borrowed', 'overdue'])
            )
        ).count()
        
        if active_borrows > 0:
            return False
        
        db.delete(user)
        db.commit()
        
        return True
    
    @staticmethod
    def authenticate(db: Session, username: str, password: str) -> Optional[User]:
        user = db.query(User).filter(User.username == username).first()
        if not user:
            return None
        
        hashed_password = hashlib.sha256(password.encode()).hexdigest()
        if user.password == hashed_password:
            return user
        
        return None
    
    @staticmethod
    def change_password(db: Session, user_id: int, old_password: str, new_password: str) -> bool:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return False
        
        hashed_old_password = hashlib.sha256(old_password.encode()).hexdigest()
        if user.password != hashed_old_password:
            return False
        
        user.password = hashlib.sha256(new_password.encode()).hexdigest()
        db.commit()
        
        return True
    
    @staticmethod
    def search_users(db: Session, keyword: str) -> List[User]:
        return db.query(User).filter(
            (User.username.contains(keyword)) |
            (User.name.contains(keyword)) |
            (User.email.contains(keyword)) |
            (User.phone.contains(keyword))
        ).all()
    
    @staticmethod
    def get_user_statistics(db: Session, user_id: int) -> dict:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {}
        
        borrow_records = db.query(BorrowRecord).filter(
            BorrowRecord.user_id == user_id
        ).all()
        
        return {
            'total_borrows': len(borrow_records),
            'active_borrows': sum(1 for r in borrow_records if r.status in ['pending', 'approved', 'borrowed']),
            'returned_borrows': sum(1 for r in borrow_records if r.status == 'returned'),
            'overdue_borrows': sum(1 for r in borrow_records if r.status == 'overdue')
        }
    
    @staticmethod
    def is_admin(db: Session, user_id: int) -> bool:
        user = db.query(User).filter(User.id == user_id).first()
        return user and user.role == 'admin'
    
    @staticmethod
    def is_librarian(db: Session, user_id: int) -> bool:
        user = db.query(User).filter(User.id == user_id).first()
        return user and user.role in ['admin', 'librarian']
