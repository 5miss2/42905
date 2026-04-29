import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import init_db, SessionLocal
from app.models import User
from datetime import datetime
import hashlib

def create_default_admin():
    db = SessionLocal()
    try:
        admin_exists = db.query(User).filter(User.username == 'admin').first()
        if not admin_exists:
            admin = User(
                username='admin',
                password=hashlib.sha256('admin123'.encode()).hexdigest(),
                name='系统管理员',
                email='admin@example.com',
                phone='13800138000',
                role='admin',
                department='系统管理部'
            )
            db.add(admin)
            db.commit()
            print("默认管理员账号创建成功！")
            print("用户名: admin")
            print("密码: admin123")
            print("请登录后及时修改密码！")
        else:
            print("默认管理员账号已存在。")
    except Exception as e:
        print(f"创建管理员账号时出错: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    print("正在初始化数据库...")
    init_db()
    print("正在创建默认管理员账号...")
    create_default_admin()
    print("数据库初始化完成！")
