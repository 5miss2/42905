import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 60)
print("模块导入测试")
print("=" * 60)

try:
    print("\n[1/6] 测试配置模块导入...")
    from config.settings import BORROW_CONFIG, DOCUMENT_TYPES
    print(f"  ✓ 配置模块导入成功")
    print(f"    - 默认借阅天数: {BORROW_CONFIG.get('default_borrow_days')}")
    print(f"    - 证件类型: {list(DOCUMENT_TYPES.keys())}")
except Exception as e:
    print(f"  ✗ 配置模块导入失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

try:
    print("\n[2/6] 测试数据库模块导入...")
    from app.database import Base, engine, SessionLocal, init_db
    print(f"  ✓ 数据库模块导入成功")
except Exception as e:
    print(f"  ✗ 数据库模块导入失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

try:
    print("\n[3/6] 测试数据模型导入...")
    from app.models import User, Document, BorrowRecord, Deposit, Reminder
    print(f"  ✓ 数据模型导入成功")
    print(f"    - User: {User.__tablename__}")
    print(f"    - Document: {Document.__tablename__}")
    print(f"    - BorrowRecord: {BorrowRecord.__tablename__}")
    print(f"    - Deposit: {Deposit.__tablename__}")
    print(f"    - Reminder: {Reminder.__tablename__}")
except Exception as e:
    print(f"  ✗ 数据模型导入失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

try:
    print("\n[4/6] 测试服务模块导入...")
    from app.services import UserService, DocumentService, BorrowService, DepositService, ReminderService
    print(f"  ✓ 服务模块导入成功")
except Exception as e:
    print(f"  ✗ 服务模块导入失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

try:
    print("\n[5/6] 测试控制器模块导入...")
    from app.controllers import AuthController, DocumentController, BorrowController, DepositController, ReminderController, StatisticsController
    print(f"  ✓ 控制器模块导入成功")
except Exception as e:
    print(f"  ✗ 控制器模块导入失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

try:
    print("\n[6/6] 测试工具模块导入...")
    from app.utils.helpers import print_header, get_input, confirm_action
    print(f"  ✓ 工具模块导入成功")
except Exception as e:
    print(f"  ✗ 工具模块导入失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 60)
print("所有模块导入测试通过！")
print("=" * 60)

print("\n尝试创建数据库会话...")
try:
    db = SessionLocal()
    print("  ✓ 数据库会话创建成功")
    db.close()
    print("  ✓ 数据库会话关闭成功")
except Exception as e:
    print(f"  ✗ 数据库会话操作失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("系统完整性检查完成！")
print("=" * 60)
