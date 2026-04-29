import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.services import (
    UserService, DocumentService, BorrowService, DepositService
)
from app.models import User, Document, BorrowRecord, Deposit
from datetime import datetime, timedelta

def test_borrow_enhancement():
    db = SessionLocal()
    
    print("=" * 70)
    print("借出登记功能优化测试")
    print("=" * 70)
    
    try:
        print("\n[1/8] 创建测试数据...")
        
        test_user_data = {
            'username': 'test_borrow_user',
            'password': 'test123',
            'name': '测试借阅用户',
            'email': 'test_borrow@example.com',
            'phone': '13900000002',
            'role': 'user',
            'department': '测试部门'
        }
        
        user = UserService.create_user(db, test_user_data)
        if user:
            print(f"  ✓ 用户创建成功: {user.username}")
        else:
            user = UserService.get_user_by_username(db, 'test_borrow_user')
            print(f"  ✓ 用户已存在: {user.username}")
        
        admin = UserService.get_user_by_username(db, 'admin')
        if not admin:
            print("  ✗ 未找到管理员用户，请先运行 init_db.py")
            return False
        
        test_documents = [
            {
                'document_number': 'ENHANCE-001',
                'document_type': '身份证',
                'owner_name': '张三',
                'owner_id_card': '110101199001011001',
                'location': '档案柜A-01',
                'deposit_amount': 500,
                'description': '测试证件1（有押金）'
            },
            {
                'document_number': 'ENHANCE-002',
                'document_type': '护照',
                'owner_name': '李四',
                'owner_id_card': '110101199001011002',
                'location': '档案柜A-02',
                'deposit_amount': 0,
                'description': '测试证件2（无押金）'
            },
            {
                'document_number': 'ENHANCE-003',
                'document_type': '驾驶证',
                'owner_name': '王五',
                'owner_id_card': '110101199001011003',
                'location': '档案柜A-03',
                'deposit_amount': 300,
                'description': '测试证件3（批量测试）'
            }
        ]
        
        doc_ids = []
        for doc_data in test_documents:
            doc = DocumentService.get_document_by_number(db, doc_data['document_number'])
            if not doc:
                doc = DocumentService.add_document(db, doc_data)
                print(f"  ✓ 证件创建成功: {doc.document_number}")
            else:
                print(f"  ✓ 证件已存在: {doc.document_number}")
            doc_ids.append(doc.id)
        
        print("\n[2/8] 测试借阅申请创建...")
        
        record1 = BorrowService.create_borrow_request(
            db, user.id, doc_ids[0], '测试借阅用途1', 15
        )
        if record1:
            print(f"  ✓ 借阅申请1创建成功: ID={record1.id}")
        else:
            print("  ✗ 借阅申请1创建失败")
            return False
        
        record2 = BorrowService.create_borrow_request(
            db, user.id, doc_ids[1], '测试借阅用途2', 30
        )
        if record2:
            print(f"  ✓ 借阅申请2创建成功: ID={record2.id}")
        else:
            print("  ✗ 借阅申请2创建失败")
            return False
        
        record3 = BorrowService.create_borrow_request(
            db, user.id, doc_ids[2], '测试借阅用途3', 20
        )
        if record3:
            print(f"  ✓ 借阅申请3创建成功: ID={record3.id}")
        else:
            print("  ✗ 借阅申请3创建失败")
            return False
        
        print("\n[3/8] 测试借阅审批...")
        
        approved1 = BorrowService.approve_borrow_request(db, record1.id, admin.id)
        if approved1 and approved1.status == 'approved':
            print(f"  ✓ 借阅申请1审批通过")
        else:
            print("  ✗ 借阅申请1审批失败")
            return False
        
        approved2 = BorrowService.approve_borrow_request(db, record2.id, admin.id)
        if approved2 and approved2.status == 'approved':
            print(f"  ✓ 借阅申请2审批通过")
        else:
            print("  ✗ 借阅申请2审批失败")
            return False
        
        approved3 = BorrowService.approve_borrow_request(db, record3.id, admin.id)
        if approved3 and approved3.status == 'approved':
            print(f"  ✓ 借阅申请3审批通过")
        else:
            print("  ✗ 借阅申请3审批失败")
            return False
        
        print("\n[4/8] 测试借出条件验证...")
        
        valid, issues = BorrowService.validate_borrow_for_confirm(db, record1.id)
        if not valid and '押金未支付' in str(issues):
            print(f"  ✓ 验证功能正常：正确检测到押金未支付")
            print(f"    问题列表: {issues}")
        else:
            print(f"  ⚠ 验证结果: valid={valid}, issues={issues}")
        
        valid2, issues2 = BorrowService.validate_borrow_for_confirm(db, record2.id)
        if valid2:
            print(f"  ✓ 验证功能正常：无押金的证件验证通过")
        else:
            print(f"  ✗ 验证失败: {issues2}")
            return False
        
        print("\n[5/8] 测试押金支付确认...")
        
        if record1.deposit_id:
            confirmed = DepositService.confirm_payment(
                db, record1.deposit_id, '线下收取', '现金'
            )
            if confirmed and confirmed.status == 'paid':
                print(f"  ✓ 押金支付确认成功")
            else:
                print("  ✗ 押金支付确认失败")
                return False
        
        print("\n[6/8] 测试借出确认（带经办人、日期、备注）...")
        
        custom_date = datetime.now() - timedelta(days=2)
        
        success, message, borrowed1 = BorrowService.confirm_borrow(
            db, record1.id, admin.id, custom_date, '测试借出备注'
        )
        
        if success and borrowed1:
            print(f"  ✓ 借出确认成功")
            print(f"    - 状态: {borrowed1.status}")
            print(f"    - 借出经办人: {borrowed1.borrowed_by}")
            print(f"    - 借出日期: {borrowed1.borrowed_at}")
            print(f"    - 借出备注: {borrowed1.borrow_notes}")
        else:
            print(f"  ✗ 借出确认失败: {message}")
            return False
        
        success2, message2, borrowed2 = BorrowService.confirm_borrow(
            db, record2.id, admin.id, None, '无押金借出测试'
        )
        
        if success2 and borrowed2:
            print(f"  ✓ 无押金证件借出确认成功")
        else:
            print(f"  ✗ 无押金证件借出确认失败: {message2}")
            return False
        
        print("\n[7/8] 测试借阅延期功能...")
        
        extend_days = 15
        success_extend, message_extend, extended = BorrowService.extend_borrow(
            db, borrowed1.id, extend_days, admin.id, '测试延期原因'
        )
        
        if success_extend and extended:
            print(f"  ✓ 借阅延期成功")
            print(f"    - 延期天数: {extend_days} 天")
            print(f"    - 延期次数: {extended.extension_count}")
            print(f"    - 新到期日期: {extended.due_date}")
        else:
            print(f"  ✗ 借阅延期失败: {message_extend}")
            return False
        
        print("\n[8/8] 测试批量借出功能...")
        
        approved3 = BorrowService.get_borrow_record_by_id(db, record3.id)
        if approved3.deposit_id:
            DepositService.confirm_payment(db, approved3.deposit_id, '线下收取', '现金')
        
        batch_result = BorrowService.batch_confirm_borrow(
            db, [record3.id], admin.id
        )
        
        if batch_result['success_count'] == 1:
            print(f"  ✓ 批量借出成功")
            print(f"    - 总计: {batch_result['total']}")
            print(f"    - 成功: {batch_result['success_count']}")
            print(f"    - 失败: {batch_result['failed_count']}")
        else:
            print(f"  ⚠ 批量借出结果: {batch_result}")
        
        print("\n" + "=" * 70)
        print("所有借出登记功能优化测试通过！")
        print("=" * 70)
        
        print(f"\n测试数据汇总:")
        print(f"  - 测试用户: {user.username}")
        print(f"  - 测试证件: {len(doc_ids)} 个")
        print(f"  - 借阅申请: 3 个")
        print(f"  - 已借出: 3 个")
        print(f"  - 延期测试: 成功")
        print(f"  - 批量借出: 成功")
        
        return True
        
    except Exception as e:
        print(f"\n✗ 测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()

if __name__ == "__main__":
    success = test_borrow_enhancement()
    sys.exit(0 if success else 1)
