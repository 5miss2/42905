from typing import Tuple, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from app.models import BorrowRecord, Document, User, Deposit
from app.services import BorrowService, DocumentService, DepositService, UserService
from app.controllers import AuthController
from datetime import datetime, timedelta

class StatisticsController:
    def __init__(self, db: Session, auth_controller: AuthController):
        self.db = db
        self.auth = auth_controller
    
    def get_overall_statistics(self) -> Tuple[bool, dict]:
        if not self.auth.is_librarian():
            return False, {"error": "没有权限查看统计信息"}
        
        total_documents = self.db.query(Document).count()
        available_documents = self.db.query(Document).filter(
            Document.status == 'available'
        ).count()
        borrowed_documents = self.db.query(Document).filter(
            Document.status == 'borrowed'
        ).count()
        
        total_users = self.db.query(User).count()
        total_borrows = self.db.query(BorrowRecord).count()
        
        overdue_records = self.db.query(BorrowRecord).filter(
            and_(
                BorrowRecord.status.in_(['borrowed', 'overdue']),
                BorrowRecord.due_date < datetime.now()
            )
        ).count()
        
        total_deposit_paid = DepositService.get_total_deposit_amount(self.db, 'paid')
        total_deposit_refunded = DepositService.get_total_deposit_amount(self.db, 'refunded')
        
        return True, {
            'documents': {
                'total': total_documents,
                'available': available_documents,
                'borrowed': borrowed_documents,
                'other': total_documents - available_documents - borrowed_documents
            },
            'users': {
                'total': total_users
            },
            'borrows': {
                'total': total_borrows,
                'overdue': overdue_records
            },
            'deposits': {
                'total_paid': total_deposit_paid,
                'total_refunded': total_deposit_refunded,
                'current_held': total_deposit_paid - total_deposit_refunded
            }
        }
    
    def get_borrow_statistics(self, start_date: datetime = None, 
                               end_date: datetime = None) -> Tuple[bool, dict]:
        if not self.auth.is_librarian():
            return False, {"error": "没有权限查看统计信息"}
        
        if not start_date:
            start_date = datetime.now() - timedelta(days=30)
        if not end_date:
            end_date = datetime.now()
        
        stats = BorrowService.get_borrow_statistics(self.db, start_date, end_date)
        
        return True, {
            'period': {
                'start_date': start_date.strftime('%Y-%m-%d'),
                'end_date': end_date.strftime('%Y-%m-%d')
            },
            'statistics': stats
        }
    
    def get_document_type_statistics(self) -> Tuple[bool, dict]:
        if not self.auth.is_librarian():
            return False, {"error": "没有权限查看统计信息"}
        
        result = self.db.query(
            Document.document_type,
            func.count(Document.id).label('count')
        ).group_by(Document.document_type).all()
        
        type_stats = {row[0]: row[1] for row in result}
        
        return True, type_stats
    
    def get_daily_borrow_trend(self, days: int = 30) -> Tuple[bool, list]:
        if not self.auth.is_librarian():
            return False, []
        
        start_date = datetime.now() - timedelta(days=days)
        
        result = self.db.query(
            func.date(BorrowRecord.borrow_date).label('date'),
            func.count(BorrowRecord.id).label('count')
        ).filter(
            BorrowRecord.borrow_date >= start_date
        ).group_by(
            func.date(BorrowRecord.borrow_date)
        ).order_by(
            func.date(BorrowRecord.borrow_date)
        ).all()
        
        trend = [{'date': str(row[0]), 'count': row[1]} for row in result]
        
        return True, trend
    
    def get_top_borrowers(self, limit: int = 10) -> Tuple[bool, list]:
        if not self.auth.is_librarian():
            return False, []
        
        result = self.db.query(
            BorrowRecord.user_id,
            func.count(BorrowRecord.id).label('borrow_count')
        ).group_by(
            BorrowRecord.user_id
        ).order_by(
            func.count(BorrowRecord.id).desc()
        ).limit(limit).all()
        
        top_borrowers = []
        for row in result:
            user = UserService.get_user_by_id(self.db, row[0])
            if user:
                top_borrowers.append({
                    'user_id': user.id,
                    'username': user.username,
                    'name': user.name,
                    'borrow_count': row[1]
                })
        
        return True, top_borrowers
    
    def get_overdue_statistics(self) -> Tuple[bool, dict]:
        if not self.auth.is_librarian():
            return False, {"error": "没有权限查看统计信息"}
        
        overdue_records = self.db.query(BorrowRecord).filter(
            and_(
                BorrowRecord.status.in_(['borrowed', 'overdue']),
                BorrowRecord.due_date < datetime.now()
            )
        ).all()
        
        total_overdue = len(overdue_records)
        
        overdue_by_days = {
            '1-7天': 0,
            '8-30天': 0,
            '31-90天': 0,
            '90天以上': 0
        }
        
        for record in overdue_records:
            if record.due_date:
                overdue_days = (datetime.now() - record.due_date).days
                if 1 <= overdue_days <= 7:
                    overdue_by_days['1-7天'] += 1
                elif 8 <= overdue_days <= 30:
                    overdue_by_days['8-30天'] += 1
                elif 31 <= overdue_days <= 90:
                    overdue_by_days['31-90天'] += 1
                elif overdue_days > 90:
                    overdue_by_days['90天以上'] += 1
        
        return True, {
            'total_overdue': total_overdue,
            'overdue_by_days': overdue_by_days
        }
