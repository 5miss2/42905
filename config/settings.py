import os
from datetime import timedelta

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATABASE_CONFIG = {
    'driver': 'sqlite',
    'database': os.path.join(BASE_DIR, 'data', 'document_borrow.db'),
    'echo': False
}

BORROW_CONFIG = {
    'default_borrow_days': 30,
    'max_borrow_days': 90,
    'reminder_days_before_due': 7,
    'max_borrow_per_user': 5,
    'max_extend_days': 30,
    'max_extensions': 3
}

USER_ROLES = {
    'admin': '管理员',
    'librarian': '图书管理员',
    'user': '普通用户'
}

DOCUMENT_TYPES = {
    '身份证': '身份证',
    '护照': '护照',
    '驾驶证': '驾驶证',
    '营业执照': '营业执照',
    '其他': '其他'
}

BORROW_STATUS = {
    'pending': '待审批',
    'approved': '已批准',
    'rejected': '已拒绝',
    'borrowed': '已借出',
    'returned': '已归还',
    'overdue': '已逾期'
}

DEPOSIT_STATUS = {
    'pending': '待支付',
    'paid': '已支付',
    'refunded': '已退还'
}
