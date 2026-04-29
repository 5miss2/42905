import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.services import (
    UserService, DocumentService, BorrowService, DepositService, ReminderService
)
from app.models import User, Document, BorrowRecord, Deposit

def test_system():
    db = SessionLocal()
    
    print("=" * 60)
    print("证件借阅系统 - 功能测试")
    print("=" * 60)
    
    try:
        print("\n[1/7] 测试用户管理...")
        
        test_user_data = {
            'username': 'testuser',
            'password': 'test123',
            'name': '测试用户',
            'email': 'test@example.com',
            'phone': '13800000001',
            'role': 'user',
            'department': '测试部门'
        }
        
        user = UserService.create_user(db, test_user_data)
        if user:
            print(f"  ✓ 用户创建成功: {user.username}")
        else:
            print(f"  ✗ 用户创建失败")
            return False
        
        auth_user = UserService.authenticate(db, 'testuser', 'test123')
        if auth_user:
            print(f"  ✓ 用户认证成功: {auth_user.name}")
        else:
            print(f"  ✗ 用户认证失败")
            return False
        
        print("\n[2/7] 测试证件管理...")
        
        test_document_data = {
            'document_number': 'TEST-001',
            'document_type': '身份证',
            'owner_name': '张三',
            'owner_id_card': '110101199001011234',
            'location': '档案柜A-01',
            'deposit_amount': 500,
            'description': '测试证件'
        }
        
        document = DocumentService.add_document(db, test_document_data)
        if document:
            print(f"  ✓ 证件添加成功: {document.document_number}")
        else:
            print(f"  ✗ 证件添加失败")
            return False
        
        found_doc = DocumentService.get_document_by_number(db, 'TEST-001')
        if found_doc and found_doc.id == document.id:
            print(f"  ✓ 证件查询成功")
        else:
            print(f"  ✗ 证件查询失败")
            return False
        
        print("\n[3/7] 测试借阅申请...")
        
        borrow_record = BorrowService.create_borrow_request(
            db, user.id, document.id, '测试借阅用途', 15
        )
        
        if borrow_record:
            print(f"  ✓ 借阅申请创建成功: ID={borrow_record.id}")
            print(f"    - 状态: {borrow_record.status}")
            print(f"    - 押金金额: {borrow_record.deposit_amount} 元")
        else:
            print(f"  ✗ 借阅申请创建失败")
            return False
        
        print("\n[4/7] 测试借阅审批...")
        
        admin = UserService.get_user_by_username(db, 'admin')
        if not admin:
            print(f"  ✗ 未找到管理员用户")
            return False
        
        approved = BorrowService.approve_borrow_request(db, borrow_record.id, admin.id)
        if approved and approved.status == 'approved':
            print(f"  ✓ 借阅申请审批通过")
        else:
            print(f"  ✗ 借阅申请审批失败")
            return False
        
        print("\n[5/7] 测试押金管理...")
        
        if borrow_record.deposit_id:
            deposit = DepositService.get_deposit_by_id(db, borrow_record.deposit_id)
            if deposit:
                print(f"  ✓ 找到押金记录: 金额={deposit.amount} 元, 状态={deposit.status}")
                
                confirmed = DepositService.confirm_payment(db, deposit.id, '现金支付', '现金')
                if confirmed and confirmed.status == 'paid':
                    print(f"  ✓ 押金支付确认成功")
                else:
                    print(f"  ✗ 押金支付确认失败")
                    return False
            else:
                print(f"  ✗ 未找到押金记录")
                return False
        
        print("\n[6/7] 测试借出确认...")
        
        borrowed = BorrowService.confirm_borrow(db, borrow_record.id)
        if borrowed and borrowed.status == 'borrowed':
            print(f"  ✓ 借出确认成功")
            
            doc = DocumentService.get_document_by_id(db, document.id)
            if doc and doc.status == 'borrowed':
                print(f"  ✓ 证件状态已更新为已借出")
            else:
                print(f"  ✗ 证件状态更新失败")
                return False
        else:
            print(f"  ✗ 借出确认失败")
            return False
        
        print("\n[7/7] 测试归还确认...")
        
        returned = BorrowService.return_document(db, borrow_record.id, '测试归还备注')
        if returned and returned.status == 'returned':
            print(f"  ✓ 归还确认成功")
            
            doc = DocumentService.get_document_by_id(db, document.id)
            if doc and doc.status == 'available':
                print(f"  ✓ 证件状态已更新为可用")
            else:
                print(f"  ✗ 证件状态更新失败")
                return False
            
            if borrow_record.deposit_id:
                refunded = DepositService.refund_deposit(db, borrow_record.deposit_id, '现金退还')
                if refunded and refunded.status == 'refunded':
                    print(f"  ✓ 押金退还成功")
                else:
                    print(f"  ✗ 押金退还失败")
                    return False
        else:
            print(f"  ✗ 归还确认失败")
            return False
        
        print("\n" + "=" * 60)
        print("所有测试通过！系统功能正常。")
        print("=" * 60)
        
        print("\n测试数据汇总:")
        print(f"  - 测试用户: {user.username} ({user.name})")
        print(f"  - 测试证件: {document.document_number}")
        print(f"  - 借阅记录ID: {borrow_record.id}")
        
        return True
        
    except Exception as e:
        print(f"\n✗ 测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()

if __name__ == "__main__":
    success = test_system()
    sys.exit(0 if success else 1)
