from typing import Optional
from sqlalchemy.orm import Session
from app.models import User
from app.services import UserService

class AuthController:
    def __init__(self, db: Session):
        self.db = db
        self.current_user = None
    
    def login(self, username: str, password: str) -> tuple[bool, str]:
        user = UserService.authenticate(self.db, username, password)
        if user:
            self.current_user = user
            return True, f"登录成功！欢迎 {user.name}"
        return False, "用户名或密码错误"
    
    def logout(self) -> tuple[bool, str]:
        if self.current_user:
            username = self.current_user.username
            self.current_user = None
            return True, f"用户 {username} 已登出"
        return False, "当前没有登录用户"
    
    def is_logged_in(self) -> bool:
        return self.current_user is not None
    
    def get_current_user(self) -> Optional[User]:
        return self.current_user
    
    def get_current_user_role(self) -> str:
        if self.current_user:
            return self.current_user.role
        return None
    
    def is_admin(self) -> bool:
        if self.current_user:
            return UserService.is_admin(self.db, self.current_user.id)
        return False
    
    def is_librarian(self) -> bool:
        if self.current_user:
            return UserService.is_librarian(self.db, self.current_user.id)
        return False
    
    def change_password(self, old_password: str, new_password: str) -> tuple[bool, str]:
        if not self.current_user:
            return False, "请先登录"
        
        if len(new_password) < 6:
            return False, "新密码长度至少为6位"
        
        success = UserService.change_password(
            self.db, self.current_user.id, old_password, new_password
        )
        
        if success:
            return True, "密码修改成功"
        return False, "原密码错误"
    
    def create_user(self, user_data: dict) -> tuple[bool, str]:
        if not self.is_admin():
            return False, "只有管理员可以创建用户"
        
        required_fields = ['username', 'password', 'name']
        for field in required_fields:
            if field not in user_data or not user_data[field]:
                return False, f"缺少必要字段: {field}"
        
        if len(user_data['password']) < 6:
            return False, "密码长度至少为6位"
        
        user = UserService.create_user(self.db, user_data)
        if user:
            return True, f"用户 {user.username} 创建成功"
        return False, "用户名已存在"
    
    def get_user_info(self, user_id: int = None) -> tuple[bool, dict]:
        if not self.is_logged_in():
            return False, {"error": "请先登录"}
        
        target_user_id = user_id if user_id else self.current_user.id
        
        if user_id and user_id != self.current_user.id and not self.is_librarian():
            return False, {"error": "没有权限查看其他用户信息"}
        
        user = UserService.get_user_by_id(self.db, target_user_id)
        if not user:
            return False, {"error": "用户不存在"}
        
        stats = UserService.get_user_statistics(self.db, target_user_id)
        
        return True, {
            "user": user.to_dict(),
            "statistics": stats
        }
    
    def update_profile(self, update_data: dict) -> tuple[bool, str]:
        if not self.is_logged_in():
            return False, "请先登录"
        
        if 'username' in update_data and update_data['username'] != self.current_user.username:
            return False, "不能修改用户名"
        
        if 'role' in update_data and not self.is_admin():
            return False, "只有管理员可以修改角色"
        
        user = UserService.update_user(self.db, self.current_user.id, update_data)
        if user:
            self.current_user = user
            return True, "个人信息更新成功"
        return False, "更新失败"
