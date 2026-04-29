import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.controllers import (
    AuthController, DocumentController, BorrowController,
    DepositController, ReminderController, StatisticsController
)
from app.utils.helpers import (
    print_header, print_menu, get_user_choice, get_input,
    get_integer, confirm_action, print_table, pause,
    print_success, print_error, print_info, print_warning,
    format_date
)
from config.settings import DOCUMENT_TYPES

class DocumentBorrowSystem:
    def __init__(self):
        self.db = SessionLocal()
        self.auth = AuthController(self.db)
        self.doc_ctrl = DocumentController(self.db, self.auth)
        self.borrow_ctrl = BorrowController(self.db, self.auth)
        self.deposit_ctrl = DepositController(self.db, self.auth)
        self.reminder_ctrl = ReminderController(self.db, self.auth)
        self.stats_ctrl = StatisticsController(self.db, self.auth)
        
        self.running = True
    
    def run(self):
        while self.running:
            if not self.auth.is_logged_in():
                self.show_login_menu()
            else:
                self.show_main_menu()
    
    def show_login_menu(self):
        print_header("证件借阅系统 - 登录")
        
        print("\n1. 用户登录")
        print("0. 退出系统")
        
        choice = get_user_choice("请选择: ", ['1', '0'])
        
        if choice == '1':
            self.handle_login()
        elif choice == '0':
            self.running = False
    
    def handle_login(self):
        print_header("用户登录")
        
        username = get_input("用户名")
        password = get_input("密码")
        
        success, message = self.auth.login(username, password)
        
        if success:
            print_success(message)
            
            unread_count = self.reminder_ctrl.get_unread_count()
            if unread_count[0] and unread_count[1] > 0:
                print_warning(f"您有 {unread_count[1]} 条未读提醒")
            
            pause()
        else:
            print_error(message)
            pause()
    
    def show_main_menu(self):
        user = self.auth.get_current_user()
        
        print_header("证件借阅系统 - 主菜单")
        print(f"当前用户: {user.name} ({user.role})")
        
        menu_options = []
        
        menu_options.append("我的借阅记录")
        menu_options.append("证件查询")
        menu_options.append("我的提醒")
        
        if self.auth.is_librarian():
            menu_options.append("证件管理")
            menu_options.append("借阅审批")
            menu_options.append("押金管理")
            menu_options.append("催还提醒管理")
        
        if self.auth.is_admin():
            menu_options.append("用户管理")
            menu_options.append("统计报表")
        
        menu_options.append("个人信息管理")
        
        print_menu(menu_options, "功能菜单")
        
        choice = get_user_choice("请选择: ")
        
        try:
            choice_num = int(choice)
            if choice_num == 0:
                self.handle_logout()
            elif 1 <= choice_num <= len(menu_options):
                self.handle_menu_choice(choice_num, menu_options)
            else:
                print_error("无效选择")
                pause()
        except ValueError:
            print_error("请输入有效的数字")
            pause()
    
    def handle_logout(self):
        if confirm_action("确定要退出登录吗？"):
            success, message = self.auth.logout()
            if success:
                print_success(message)
                pause()
    
    def handle_menu_choice(self, choice_num, menu_options):
        option = menu_options[choice_num - 1]
        
        if option == "我的借阅记录":
            self.show_my_borrow_records()
        elif option == "证件查询":
            self.show_document_search()
        elif option == "我的提醒":
            self.show_my_reminders()
        elif option == "证件管理":
            self.show_document_management()
        elif option == "借阅审批":
            self.show_borrow_approval()
        elif option == "押金管理":
            self.show_deposit_management()
        elif option == "催还提醒管理":
            self.show_reminder_management()
        elif option == "用户管理":
            self.show_user_management()
        elif option == "统计报表":
            self.show_statistics()
        elif option == "个人信息管理":
            self.show_profile_management()
    
    def show_my_borrow_records(self):
        print_header("我的借阅记录")
        
        print("\n1. 查看所有记录")
        print("2. 查看待审批记录")
        print("3. 查看已借出记录")
        print("4. 查看已归还记录")
        print("5. 申请借阅证件")
        print("0. 返回")
        
        choice = get_user_choice("请选择: ", ['0', '1', '2', '3', '4', '5'])
        
        if choice == '0':
            return
        elif choice == '5':
            self.handle_create_borrow_request()
            return
        
        status_map = {
            '1': None,
            '2': 'pending',
            '3': 'borrowed',
            '4': 'returned'
        }
        
        status = status_map.get(choice)
        
        success, records = self.borrow_ctrl.get_user_borrow_records(status)
        
        if not success or not records:
            print_info("暂无借阅记录")
            pause()
            return
        
        headers = ["ID", "证件编号", "证件类型", "借阅日期", "到期日期", "状态", "剩余天数"]
        rows = []
        
        for r in records:
            doc = r.get('document', {})
            rows.append([
                r['id'],
                doc.get('document_number', '未知'),
                doc.get('document_type', '未知'),
                format_date(r.get('borrow_date'))[:10] if r.get('borrow_date') else '未知',
                format_date(r.get('due_date'))[:10] if r.get('due_date') else '未知',
                r.get('status', '未知'),
                r.get('remaining_days', 'N/A')
            ])
        
        print_table(headers, rows, "借阅记录列表")
        
        if self.auth.is_librarian():
            record_id = get_integer("请输入要查看详情的记录ID (0返回)", min_value=0)
            if record_id > 0:
                self.show_borrow_record_detail(record_id)
        else:
            pause()
    
    def handle_create_borrow_request(self):
        print_header("申请借阅证件")
        
        success, documents = self.doc_ctrl.get_available_documents()
        
        if not success or not documents:
            print_error("暂无可用证件")
            pause()
            return
        
        headers = ["ID", "证件编号", "证件类型", "持有人", "押金金额"]
        rows = []
        for doc in documents:
            rows.append([
                doc['id'],
                doc['document_number'],
                doc['document_type'],
                doc['owner_name'],
                f"{doc['deposit_amount']} 元" if doc['deposit_amount'] > 0 else "无"
            ])
        
        print_table(headers, rows, "可用证件列表")
        
        document_id = get_integer("请选择要借阅的证件ID (0返回)", min_value=0)
        if document_id == 0:
            return
        
        borrow_purpose = get_input("借阅用途")
        borrow_days = get_integer("借阅天数 (默认30天)", min_value=1, max_value=90, default=30)
        
        if confirm_action("确定要提交借阅申请吗？"):
            success, message = self.borrow_ctrl.create_borrow_request(
                document_id, borrow_purpose, borrow_days
            )
            
            if success:
                print_success(message)
            else:
                print_error(message)
        
        pause()
    
    def show_borrow_record_detail(self, record_id):
        success, record = self.borrow_ctrl.get_borrow_record_detail(record_id)
        
        if not success:
            print_error(record.get('error', '记录不存在'))
            pause()
            return
        
        print_header("借阅记录详情")
        
        print(f"\n记录ID: {record['id']}")
        print(f"状态: {record['status']}")
        
        doc = record.get('document', {})
        print(f"\n证件信息:")
        print(f"  证件编号: {doc.get('document_number', '未知')}")
        print(f"  证件类型: {doc.get('document_type', '未知')}")
        print(f"  持有人: {doc.get('owner_name', '未知')}")
        
        print(f"\n借阅信息:")
        print(f"  借阅用途: {record.get('borrow_purpose', '未知')}")
        print(f"  借阅日期: {format_date(record.get('borrow_date'))}")
        print(f"  到期日期: {format_date(record.get('due_date'))}")
        print(f"  实际归还日期: {format_date(record.get('actual_return_date'))}")
        
        if record['deposit_amount'] > 0:
            print(f"\n押金信息:")
            print(f"  押金金额: {record['deposit_amount']} 元")
            print(f"  押金状态: {record['deposit_status']}")
        
        if record.get('rejection_reason'):
            print(f"\n拒绝原因: {record['rejection_reason']}")
        
        pause()
    
    def show_document_search(self):
        print_header("证件查询")
        
        print("\n1. 查看所有证件")
        print("2. 按类型查询")
        print("3. 关键词搜索")
        print("0. 返回")
        
        choice = get_user_choice("请选择: ", ['0', '1', '2', '3'])
        
        if choice == '0':
            return
        elif choice == '1':
            success, documents = self.doc_ctrl.get_all_documents()
        elif choice == '2':
            print(f"\n可用证件类型: {', '.join(self.doc_ctrl.get_document_types())}")
            doc_type = get_input("请输入证件类型")
            success, documents = self.doc_ctrl.get_all_documents(document_type=doc_type)
        elif choice == '3':
            keyword = get_input("请输入搜索关键词")
            success, documents = self.doc_ctrl.search_documents(keyword)
        
        if not success or not documents:
            print_info("未找到符合条件的证件")
            pause()
            return
        
        headers = ["ID", "证件编号", "证件类型", "持有人", "状态", "押金"]
        rows = []
        for doc in documents:
            rows.append([
                doc['id'],
                doc['document_number'],
                doc['document_type'],
                doc['owner_name'],
                doc['status'],
                f"{doc['deposit_amount']}元" if doc['deposit_amount'] > 0 else "无"
            ])
        
        print_table(headers, rows, "证件列表")
        pause()
    
    def show_my_reminders(self):
        print_header("我的提醒")
        
        success, count = self.reminder_ctrl.get_unread_count()
        if success and count > 0:
            print_warning(f"未读提醒: {count} 条")
        
        print("\n1. 查看所有提醒")
        print("2. 查看未读提醒")
        print("3. 标记所有为已读")
        print("0. 返回")
        
        choice = get_user_choice("请选择: ", ['0', '1', '2', '3'])
        
        if choice == '0':
            return
        elif choice == '3':
            success, message = self.reminder_ctrl.mark_all_as_read()
            if success:
                print_success(message)
            else:
                print_error(message)
            pause()
            return
        
        read_status = None if choice == '1' else 'unread'
        
        success, reminders = self.reminder_ctrl.get_user_reminders(read_status)
        
        if not success or not reminders:
            print_info("暂无提醒")
            pause()
            return
        
        headers = ["ID", "类型", "内容摘要", "发送时间", "状态"]
        rows = []
        for r in reminders:
            content = r.get('reminder_content', '')[:30] + '...' if len(r.get('reminder_content', '')) > 30 else r.get('reminder_content', '')
            rows.append([
                r['id'],
                r['reminder_type'],
                content,
                format_date(r.get('sent_at'))[:10] if r.get('sent_at') else '未知',
                r.get('read_status', '未知')
            ])
        
        print_table(headers, rows, "提醒列表")
        
        reminder_id = get_integer("请输入要查看详情的提醒ID (0返回)", min_value=0)
        if reminder_id > 0:
            self.show_reminder_detail(reminder_id)
        else:
            pause()
    
    def show_reminder_detail(self, reminder_id):
        success, reminder = self.reminder_ctrl.get_reminder_detail(reminder_id)
        
        if not success:
            print_error(reminder.get('error', '提醒不存在'))
            pause()
            return
        
        if reminder.get('read_status') == 'unread':
            self.reminder_ctrl.mark_as_read(reminder_id)
        
        print_header("提醒详情")
        
        print(f"\n提醒ID: {reminder['id']}")
        print(f"类型: {reminder['reminder_type']}")
        print(f"发送时间: {format_date(reminder.get('sent_at'))}")
        print(f"状态: {reminder['read_status']}")
        print(f"\n内容: {reminder.get('reminder_content', '无')}")
        
        if reminder.get('response_content'):
            print(f"\n我的回复: {reminder['response_content']}")
            print(f"回复时间: {format_date(reminder.get('response_at'))}")
        else:
            if confirm_action("是否要回复此提醒？"):
                response = get_input("请输入回复内容")
                success, message = self.reminder_ctrl.respond_to_reminder(reminder_id, response)
                if success:
                    print_success(message)
                else:
                    print_error(message)
        
        pause()
    
    def show_document_management(self):
        print_header("证件管理")
        
        print("\n1. 添加证件")
        print("2. 查看所有证件")
        print("3. 修改证件信息")
        print("4. 删除证件")
        print("0. 返回")
        
        choice = get_user_choice("请选择: ", ['0', '1', '2', '3', '4'])
        
        if choice == '0':
            return
        elif choice == '1':
            self.handle_add_document()
        elif choice == '2':
            success, documents = self.doc_ctrl.get_all_documents()
            if not success or not documents:
                print_info("暂无证件")
            else:
                headers = ["ID", "证件编号", "证件类型", "持有人", "状态", "押金"]
                rows = []
                for doc in documents:
                    rows.append([
                        doc['id'],
                        doc['document_number'],
                        doc['document_type'],
                        doc['owner_name'],
                        doc['status'],
                        f"{doc['deposit_amount']}元" if doc['deposit_amount'] > 0 else "无"
                    ])
                print_table(headers, rows, "证件列表")
            pause()
        elif choice == '3':
            self.handle_update_document()
        elif choice == '4':
            self.handle_delete_document()
    
    def handle_add_document(self):
        print_header("添加证件")
        
        print(f"\n可用证件类型: {', '.join(self.doc_ctrl.get_document_types())}")
        
        document_data = {
            'document_number': get_input("证件编号"),
            'document_type': get_input("证件类型"),
            'owner_name': get_input("持有人姓名"),
            'owner_id_card': get_input("持有人身份证号", required=False),
            'location': get_input("存放位置", required=False),
            'deposit_amount': get_integer("押金金额 (元)", min_value=0, default=0),
            'description': get_input("备注说明", required=False)
        }
        
        if confirm_action("确定要添加此证件吗？"):
            success, message = self.doc_ctrl.add_document(document_data)
            if success:
                print_success(message)
            else:
                print_error(message)
        
        pause()
    
    def handle_update_document(self):
        print_header("修改证件信息")
        
        document_id = get_integer("请输入要修改的证件ID", min_value=1)
        
        success, document = self.doc_ctrl.get_document_by_id(document_id)
        
        if not success:
            print_error(document.get('error', '证件不存在'))
            pause()
            return
        
        print(f"\n当前证件信息:")
        print(f"  证件编号: {document['document_number']}")
        print(f"  证件类型: {document['document_type']}")
        print(f"  持有人: {document['owner_name']}")
        print(f"  状态: {document['status']}")
        print(f"  押金: {document['deposit_amount']} 元")
        
        print("\n请输入新的信息 (直接回车保持原值):")
        
        update_data = {}
        
        new_type = get_input(f"证件类型 [{document['document_type']}]", required=False)
        if new_type:
            update_data['document_type'] = new_type
        
        new_owner = get_input(f"持有人 [{document['owner_name']}]", required=False)
        if new_owner:
            update_data['owner_name'] = new_owner
        
        new_location = get_input(f"存放位置 [{document.get('location', '无')}]", required=False)
        if new_location:
            update_data['location'] = new_location
        
        new_deposit = get_integer(f"押金金额 [{document['deposit_amount']}]", min_value=0, default=document['deposit_amount'])
        if new_deposit != document['deposit_amount']:
            update_data['deposit_amount'] = new_deposit
        
        if not update_data:
            print_info("没有任何修改")
            pause()
            return
        
        if confirm_action("确定要修改证件信息吗？"):
            success, message = self.doc_ctrl.update_document(document_id, update_data)
            if success:
                print_success(message)
            else:
                print_error(message)
        
        pause()
    
    def handle_delete_document(self):
        print_header("删除证件")
        
        document_id = get_integer("请输入要删除的证件ID", min_value=1)
        
        success, document = self.doc_ctrl.get_document_by_id(document_id)
        
        if not success:
            print_error(document.get('error', '证件不存在'))
            pause()
            return
        
        print(f"\n证件信息:")
        print(f"  证件编号: {document['document_number']}")
        print(f"  证件类型: {document['document_type']}")
        print(f"  持有人: {document['owner_name']}")
        print(f"  状态: {document['status']}")
        
        if confirm_action("确定要删除此证件吗？此操作不可恢复！"):
            success, message = self.doc_ctrl.delete_document(document_id)
            if success:
                print_success(message)
            else:
                print_error(message)
        
        pause()
    
    def show_borrow_approval(self):
        print_header("借阅审批")
        
        print("\n1. 查看待审批申请")
        print("2. 查看已批准待借出记录")
        print("3. 确认借出")
        print("4. 批量借出")
        print("5. 确认归还")
        print("6. 借阅延期")
        print("7. 查看逾期记录")
        print("8. 查看所有借阅记录")
        print("0. 返回")
        
        choice = get_user_choice("请选择: ", ['0', '1', '2', '3', '4', '5', '6', '7', '8'])
        
        if choice == '0':
            return
        elif choice == '1':
            self.show_pending_requests()
        elif choice == '2':
            self.show_approved_records()
        elif choice == '3':
            self.handle_confirm_borrow()
        elif choice == '4':
            self.handle_batch_confirm_borrow()
        elif choice == '5':
            self.handle_return_document()
        elif choice == '6':
            self.handle_extend_borrow()
        elif choice == '7':
            self.show_overdue_records()
        elif choice == '8':
            self.show_all_borrow_records()
    
    def show_pending_requests(self):
        print_header("待审批借阅申请")
        
        success, records = self.borrow_ctrl.get_pending_requests()
        
        if not success or not records:
            print_info("暂无待审批的借阅申请")
            pause()
            return
        
        headers = ["ID", "申请人", "证件编号", "证件类型", "申请日期", "用途"]
        rows = []
        for r in records:
            user = r.get('user', {})
            doc = r.get('document', {})
            rows.append([
                r['id'],
                user.get('name', '未知'),
                doc.get('document_number', '未知'),
                doc.get('document_type', '未知'),
                format_date(r.get('created_at'))[:10] if r.get('created_at') else '未知',
                r.get('borrow_purpose', '')[:20]
            ])
        
        print_table(headers, rows, "待审批申请列表")
        
        record_id = get_integer("请输入要处理的申请ID (0返回)", min_value=0)
        if record_id > 0:
            self.handle_approval_action(record_id)
        else:
            pause()
    
    def handle_approval_action(self, record_id):
        success, record = self.borrow_ctrl.get_borrow_record_detail(record_id)
        
        if not success:
            print_error(record.get('error', '记录不存在'))
            pause()
            return
        
        print_header("借阅申请详情")
        
        user = record.get('user', {})
        doc = record.get('document', {})
        
        print(f"\n申请人: {user.get('name', '未知')} ({user.get('username', '未知')})")
        print(f"证件编号: {doc.get('document_number', '未知')}")
        print(f"证件类型: {doc.get('document_type', '未知')}")
        print(f"持有人: {doc.get('owner_name', '未知')}")
        print(f"申请日期: {format_date(record.get('created_at'))}")
        print(f"借阅用途: {record.get('borrow_purpose', '未知')}")
        print(f"预计到期: {format_date(record.get('due_date'))}")
        
        if record['deposit_amount'] > 0:
            print(f"押金金额: {record['deposit_amount']} 元")
        
        print("\n1. 批准申请")
        print("2. 拒绝申请")
        print("0. 返回")
        
        choice = get_user_choice("请选择: ", ['0', '1', '2'])
        
        if choice == '0':
            return
        elif choice == '1':
            if confirm_action("确定要批准此借阅申请吗？"):
                success, message = self.borrow_ctrl.approve_borrow_request(record_id)
                if success:
                    print_success(message)
                else:
                    print_error(message)
        elif choice == '2':
            reason = get_input("请输入拒绝理由")
            if confirm_action("确定要拒绝此借阅申请吗？"):
                success, message = self.borrow_ctrl.reject_borrow_request(record_id, reason)
                if success:
                    print_success(message)
                else:
                    print_error(message)
        
        pause()
    
    def show_all_borrow_records(self):
        print_header("所有借阅记录")
        
        success, records = self.borrow_ctrl.get_user_borrow_records()
        
        if not success or not records:
            print_info("暂无借阅记录")
            pause()
            return
        
        headers = ["ID", "申请人", "证件编号", "借阅日期", "到期日期", "状态"]
        rows = []
        for r in records:
            user = r.get('user', {})
            doc = r.get('document', {})
            rows.append([
                r['id'],
                user.get('name', '未知'),
                doc.get('document_number', '未知'),
                format_date(r.get('borrow_date'))[:10] if r.get('borrow_date') else '未知',
                format_date(r.get('due_date'))[:10] if r.get('due_date') else '未知',
                r.get('status', '未知')
            ])
        
        print_table(headers, rows, "借阅记录列表")
        
        record_id = get_integer("请输入要查看详情的记录ID (0返回)", min_value=0)
        if record_id > 0:
            self.show_borrow_record_detail(record_id)
        else:
            pause()
    
    def show_approved_records(self):
        print_header("已批准待借出记录")
        
        success, records = self.borrow_ctrl.get_approved_records()
        
        if not success or not records:
            print_info("暂无已批准待借出的记录")
            pause()
            return
        
        headers = ["ID", "申请人", "证件编号", "证件类型", "批准日期", "押金"]
        rows = []
        for r in records:
            user = r.get('user', {})
            doc = r.get('document', {})
            deposit_info = f"{r['deposit_amount']}元/{r['deposit_status']}" if r['deposit_amount'] > 0 else "无"
            rows.append([
                r['id'],
                user.get('name', '未知'),
                doc.get('document_number', '未知'),
                doc.get('document_type', '未知'),
                format_date(r.get('approved_at'))[:10] if r.get('approved_at') else '未知',
                deposit_info
            ])
        
        print_table(headers, rows, "已批准待借出记录列表")
        
        record_id = get_integer("请输入要处理的记录ID (0返回)", min_value=0)
        if record_id > 0:
            self._process_approved_record(record_id)
        else:
            pause()
    
    def _process_approved_record(self, record_id):
        success, record = self.borrow_ctrl.get_borrow_record_detail(record_id)
        
        if not success:
            print_error(record.get('error', '记录不存在'))
            pause()
            return
        
        if record['status'] != 'approved':
            print_error(f"当前状态为 {record['status']}，无法处理")
            pause()
            return
        
        print_header("借阅记录详情 - 待借出")
        
        user = record.get('user', {})
        doc = record.get('document', {})
        
        print(f"\n【申请人信息】")
        print(f"  姓名: {user.get('name', '未知')}")
        print(f"  用户名: {user.get('username', '未知')}")
        
        print(f"\n【证件信息】")
        print(f"  证件编号: {doc.get('document_number', '未知')}")
        print(f"  证件类型: {doc.get('document_type', '未知')}")
        print(f"  持有人: {doc.get('owner_name', '未知')}")
        
        print(f"\n【借阅信息】")
        print(f"  借阅用途: {record.get('borrow_purpose', '未知')}")
        print(f"  批准日期: {format_date(record.get('approved_at'))}")
        print(f"  预计到期: {format_date(record.get('due_date'))}")
        
        if record['deposit_amount'] > 0:
            print(f"\n【押金信息】")
            print(f"  金额: {record['deposit_amount']} 元")
            print(f"  状态: {record['deposit_status']}")
        
        print(f"\n【操作选项】")
        print("1. 确认借出")
        print("2. 验证借出条件")
        print("0. 返回")
        
        choice = get_user_choice("请选择: ", ['0', '1', '2'])
        
        if choice == '0':
            return
        elif choice == '2':
            self._validate_borrow(record_id)
            pause()
            return
        elif choice == '1':
            self._do_confirm_borrow(record_id, record)
    
    def _validate_borrow(self, record_id):
        print_header("验证借出条件")
        
        success, issues = self.borrow_ctrl.validate_borrow_for_confirm(record_id)
        
        if success:
            print_success("所有条件验证通过，可以借出！")
        else:
            print_warning("发现以下问题：")
            for i, issue in enumerate(issues, 1):
                print(f"  {i}. {issue}")
        
        return success
    
    def _do_confirm_borrow(self, record_id, record):
        print_header("确认借出")
        
        user = record.get('user', {})
        doc = record.get('document', {})
        
        force_borrow = False
        borrow_notes = None
        
        if record['deposit_amount'] > 0 and record['deposit_status'] != 'paid':
            print_warning(f"押金尚未支付（金额: {record['deposit_amount']} 元）")
            if confirm_action("是否强制借出（线下已收取押金）？"):
                force_borrow = True
                borrow_notes = get_input("请输入押金收取备注 (可选)", required=False)
        
        print(f"\n【借出设置】")
        print(f"  申请人: {user.get('name', '未知')}")
        print(f"  证件: {doc.get('document_number', '未知')}")
        
        print("\n是否需要设置借出日期？(默认使用当前时间)")
        use_custom_date = confirm_action("设置自定义借出日期？")
        
        borrow_date = None
        if use_custom_date:
            date_str = get_input("请输入借出日期 (格式: YYYY-MM-DD)")
            try:
                from datetime import datetime
                borrow_date = datetime.strptime(date_str, '%Y-%m-%d')
            except ValueError:
                print_error("日期格式错误，将使用当前时间")
                borrow_date = None
        
        if not borrow_notes:
            borrow_notes = get_input("借出备注 (可选)", required=False)
        
        print(f"\n【确认信息】")
        print(f"  借出日期: {borrow_date.strftime('%Y-%m-%d') if borrow_date else '当前时间'}")
        print(f"  借出备注: {borrow_notes or '无'}")
        print(f"  强制借出: {'是' if force_borrow else '否'}")
        
        if confirm_action("确定要确认借出吗？"):
            success, message = self.borrow_ctrl.confirm_borrow(
                record_id, borrow_date, borrow_notes, force_borrow
            )
            if success:
                print_success(message)
            else:
                print_error(message)
        
        pause()
    
    def handle_confirm_borrow(self):
        print_header("确认借出")
        
        print("\n1. 从已批准列表选择")
        print("2. 直接输入记录ID")
        print("0. 返回")
        
        choice = get_user_choice("请选择: ", ['0', '1', '2'])
        
        if choice == '0':
            return
        elif choice == '1':
            self.show_approved_records()
            return
        elif choice == '2':
            record_id = get_integer("请输入借阅记录ID", min_value=1)
            self._process_approved_record(record_id)
            return
    
    def handle_batch_confirm_borrow(self):
        print_header("批量借出")
        
        success, records = self.borrow_ctrl.get_approved_records()
        
        if not success or not records:
            print_info("暂无已批准待借出的记录")
            pause()
            return
        
        print(f"\n找到 {len(records)} 条已批准待借出的记录：")
        headers = ["ID", "申请人", "证件编号", "押金状态"]
        rows = []
        for r in records:
            user = r.get('user', {})
            doc = r.get('document', {})
            rows.append([
                r['id'],
                user.get('name', '未知'),
                doc.get('document_number', '未知'),
                r['deposit_status']
            ])
        
        print_table(headers, rows, "可借出记录列表")
        
        print(f"\n请输入要批量借出的记录ID，多个ID用逗号分隔 (例如: 1,3,5)")
        id_input = get_input("记录ID列表")
        
        try:
            record_ids = [int(id.strip()) for id in id_input.split(',') if id.strip()]
        except ValueError:
            print_error("输入格式错误，请输入有效的数字ID")
            pause()
            return
        
        if not record_ids:
            print_error("没有输入有效的ID")
            pause()
            return
        
        print(f"\n将批量借出以下记录: {', '.join(map(str, record_ids))}")
        
        if confirm_action("确定要批量借出这些记录吗？"):
            result = self.borrow_ctrl.batch_confirm_borrow(record_ids)
            
            print(f"\n【批量借出结果】")
            print(f"  总计: {result['total']} 条")
            print(f"  成功: {result['success_count']} 条")
            print(f"  失败: {result['failed_count']} 条")
            
            if result['success']:
                print(f"\n成功的记录:")
                for item in result['success']:
                    print(f"  - ID {item['id']}: {item['message']}")
            
            if result['failed']:
                print(f"\n失败的记录:")
                for item in result['failed']:
                    print(f"  - ID {item['id']}: {item['message']}")
        
        pause()
    
    def handle_extend_borrow(self):
        print_header("借阅延期")
        
        record_id = get_integer("请输入借阅记录ID", min_value=1)
        
        success, record = self.borrow_ctrl.get_borrow_record_detail(record_id)
        
        if not success:
            print_error(record.get('error', '记录不存在'))
            pause()
            return
        
        if record['status'] not in ['borrowed', 'overdue']:
            print_error(f"当前状态为 {record['status']}，无法延期")
            pause()
            return
        
        extend_config = self.borrow_ctrl.get_extend_config()
        max_extend_days = extend_config['max_extend_days']
        max_extensions = extend_config['max_extensions']
        
        user = record.get('user', {})
        doc = record.get('document', {})
        
        print(f"\n【当前借阅信息】")
        print(f"  申请人: {user.get('name', '未知')}")
        print(f"  证件: {doc.get('document_number', '未知')}")
        print(f"  当前状态: {record['status']}")
        print(f"  当前到期: {format_date(record.get('due_date'))}")
        print(f"  已延期次数: {record.get('extension_count', 0)} / {max_extensions}")
        
        if record.get('extension_count', 0) >= max_extensions:
            print_error(f"已达到最大延期次数 {max_extensions} 次，无法继续延期")
            pause()
            return
        
        if record['status'] == 'overdue':
            print_warning("此证件已逾期，延期后将从当前时间重新计算到期日期")
        
        extend_days = get_integer(f"请输入延期天数 (最大 {max_extend_days} 天)", min_value=1, max_value=max_extend_days)
        
        reason = get_input("延期原因 (可选)", required=False)
        
        print(f"\n【延期信息】")
        print(f"  延期天数: {extend_days} 天")
        print(f"  延期原因: {reason or '无'}")
        
        if confirm_action("确定要执行延期吗？"):
            success, message = self.borrow_ctrl.extend_borrow(record_id, extend_days, reason)
            if success:
                print_success(message)
            else:
                print_error(message)
        
        pause()
    
    def handle_return_document(self):
        print_header("确认归还")
        
        record_id = get_integer("请输入借阅记录ID", min_value=1)
        
        success, record = self.borrow_ctrl.get_borrow_record_detail(record_id)
        
        if not success:
            print_error(record.get('error', '记录不存在'))
            pause()
            return
        
        if record['status'] not in ['borrowed', 'overdue']:
            print_error(f"当前状态为 {record['status']}，无法确认归还")
            pause()
            return
        
        user = record.get('user', {})
        doc = record.get('document', {})
        
        print(f"\n申请人: {user.get('name', '未知')}")
        print(f"证件编号: {doc.get('document_number', '未知')}")
        print(f"借阅日期: {format_date(record.get('borrow_date'))}")
        print(f"到期日期: {format_date(record.get('due_date'))}")
        
        if record['status'] == 'overdue':
            print_warning("此证件已逾期")
        
        notes = get_input("归还备注 (可选)", required=False)
        
        if confirm_action("确定要确认归还吗？"):
            success, message = self.borrow_ctrl.return_document(record_id, notes)
            if success:
                print_success(message)
                
                if record['deposit_amount'] > 0 and record['deposit_status'] == 'paid':
                    if confirm_action("是否要退还押金？"):
                        success, deposits = self.deposit_ctrl.get_deposits_by_borrow_record(record_id)
                        if success and deposits:
                            deposit = deposits[0]
                            refund_method = get_input("退款方式", required=False)
                            success, msg = self.deposit_ctrl.refund_deposit(
                                deposit['id'], refund_method
                            )
                            if success:
                                print_success(msg)
                            else:
                                print_error(msg)
            else:
                print_error(message)
        
        pause()
    
    def show_overdue_records(self):
        print_header("逾期记录")
        
        success, records = self.borrow_ctrl.get_overdue_records()
        
        if not success or not records:
            print_info("暂无逾期记录")
            pause()
            return
        
        headers = ["ID", "申请人", "证件编号", "到期日期", "逾期天数"]
        rows = []
        for r in records:
            user = r.get('user', {})
            doc = r.get('document', {})
            overdue_days = abs(r.get('remaining_days', 0)) if r.get('remaining_days', 0) < 0 else 0
            rows.append([
                r['id'],
                user.get('name', '未知'),
                doc.get('document_number', '未知'),
                format_date(r.get('due_date'))[:10] if r.get('due_date') else '未知',
                overdue_days
            ])
        
        print_table(headers, rows, "逾期记录列表")
        pause()
    
    def show_deposit_management(self):
        print_header("押金管理")
        
        success, stats = self.deposit_ctrl.get_deposit_statistics()
        if success:
            print(f"\n押金统计:")
            print(f"  已收取押金总额: {stats['total_paid']} 元")
            print(f"  已退还押金总额: {stats['total_refunded']} 元")
            print(f"  当前持有押金: {stats['current_held']} 元")
        
        print("\n1. 查看待支付押金")
        print("2. 确认押金支付")
        print("3. 退还押金")
        print("4. 查看所有押金记录")
        print("0. 返回")
        
        choice = get_user_choice("请选择: ", ['0', '1', '2', '3', '4'])
        
        if choice == '0':
            return
        elif choice == '1':
            self.show_pending_deposits()
        elif choice == '2':
            self.handle_confirm_deposit()
        elif choice == '3':
            self.handle_refund_deposit()
        elif choice == '4':
            self.show_all_deposits()
    
    def show_pending_deposits(self):
        print_header("待支付押金")
        
        success, deposits = self.deposit_ctrl.get_pending_deposits()
        
        if not success or not deposits:
            print_info("暂无待支付押金")
            pause()
            return
        
        headers = ["ID", "用户", "金额", "创建时间"]
        rows = []
        for d in deposits:
            user = d.get('user', {})
            rows.append([
                d['id'],
                user.get('name', '未知'),
                f"{d['amount']} 元",
                format_date(d.get('created_at'))
            ])
        
        print_table(headers, rows, "待支付押金列表")
        pause()
    
    def handle_confirm_deposit(self):
        print_header("确认押金支付")
        
        deposit_id = get_integer("请输入押金记录ID", min_value=1)
        
        success, deposit = self.deposit_ctrl.get_deposit_by_id(deposit_id)
        
        if not success:
            print_error(deposit.get('error', '记录不存在'))
            pause()
            return
        
        if deposit['status'] != 'pending':
            print_error(f"当前状态为 {deposit['status']}，无法确认支付")
            pause()
            return
        
        user = deposit.get('user', {})
        
        print(f"\n用户: {user.get('name', '未知')}")
        print(f"金额: {deposit['amount']} 元")
        print(f"创建时间: {format_date(deposit.get('created_at'))}")
        
        payment_method = get_input("支付方式 (可选)", required=False)
        transaction_id = get_input("交易单号 (可选)", required=False)
        
        if confirm_action("确定要确认押金支付吗？"):
            success, message = self.deposit_ctrl.confirm_payment(
                deposit_id, payment_method, transaction_id
            )
            if success:
                print_success(message)
            else:
                print_error(message)
        
        pause()
    
    def handle_refund_deposit(self):
        print_header("退还押金")
        
        deposit_id = get_integer("请输入押金记录ID", min_value=1)
        
        success, deposit = self.deposit_ctrl.get_deposit_by_id(deposit_id)
        
        if not success:
            print_error(deposit.get('error', '记录不存在'))
            pause()
            return
        
        if deposit['status'] != 'paid':
            print_error(f"当前状态为 {deposit['status']}，无法退还")
            pause()
            return
        
        user = deposit.get('user', {})
        
        print(f"\n用户: {user.get('name', '未知')}")
        print(f"金额: {deposit['amount']} 元")
        print(f"支付时间: {format_date(deposit.get('paid_at'))}")
        
        refund_method = get_input("退款方式 (可选)", required=False)
        refund_transaction_id = get_input("退款交易单号 (可选)", required=False)
        notes = get_input("备注 (可选)", required=False)
        
        if confirm_action("确定要退还押金吗？"):
            success, message = self.deposit_ctrl.refund_deposit(
                deposit_id, refund_method, refund_transaction_id, notes
            )
            if success:
                print_success(message)
            else:
                print_error(message)
        
        pause()
    
    def show_all_deposits(self):
        print_header("所有押金记录")
        
        success, deposits = self.deposit_ctrl.get_all_deposits()
        
        if not success or not deposits:
            print_info("暂无押金记录")
            pause()
            return
        
        headers = ["ID", "用户", "金额", "状态", "创建时间"]
        rows = []
        for d in deposits:
            user = d.get('user', {})
            rows.append([
                d['id'],
                user.get('name', '未知'),
                f"{d['amount']} 元",
                d['status'],
                format_date(d.get('created_at'))
            ])
        
        print_table(headers, rows, "押金记录列表")
        pause()
    
    def show_reminder_management(self):
        print_header("催还提醒管理")
        
        print("\n1. 执行提醒检查 (发送到期/逾期提醒)")
        print("2. 查看所有提醒")
        print("0. 返回")
        
        choice = get_user_choice("请选择: ", ['0', '1', '2'])
        
        if choice == '0':
            return
        elif choice == '1':
            self.run_reminder_check()
        elif choice == '2':
            self.show_all_reminders()
    
    def run_reminder_check(self):
        print_header("执行提醒检查")
        
        print_info("正在检查并发送提醒...")
        
        success, result = self.reminder_ctrl.run_reminder_check()
        
        if success:
            print_success(f"提醒检查完成:")
            print(f"  发送到期提醒: {result['due_reminders_sent']} 条")
            print(f"  发送逾期提醒: {result['overdue_reminders_sent']} 条")
            print(f"  总计: {result['total_reminders_sent']} 条")
        else:
            print_error(result.get('error', '检查失败'))
        
        pause()
    
    def show_all_reminders(self):
        print_header("所有提醒")
        
        success, reminders = self.reminder_ctrl.get_user_reminders()
        
        if not success or not reminders:
            print_info("暂无提醒")
            pause()
            return
        
        headers = ["ID", "用户ID", "类型", "状态", "发送时间"]
        rows = []
        for r in reminders:
            rows.append([
                r['id'],
                r['user_id'],
                r['reminder_type'],
                r['read_status'],
                format_date(r.get('sent_at'))
            ])
        
        print_table(headers, rows, "提醒列表")
        
        reminder_id = get_integer("请输入要查看详情的提醒ID (0返回)", min_value=0)
        if reminder_id > 0:
            self.show_reminder_detail(reminder_id)
        else:
            pause()
    
    def show_user_management(self):
        print_header("用户管理")
        
        from app.services import UserService
        
        print("\n1. 查看所有用户")
        print("2. 创建新用户")
        print("3. 修改用户信息")
        print("4. 删除用户")
        print("0. 返回")
        
        choice = get_user_choice("请选择: ", ['0', '1', '2', '3', '4'])
        
        if choice == '0':
            return
        elif choice == '1':
            users = UserService.get_all_users(self.db)
            if not users:
                print_info("暂无用户")
            else:
                headers = ["ID", "用户名", "姓名", "角色", "部门", "创建时间"]
                rows = []
                for u in users:
                    rows.append([
                        u.id,
                        u.username,
                        u.name,
                        u.role,
                        u.department or '无',
                        format_date(u.created_at)
                    ])
                print_table(headers, rows, "用户列表")
            pause()
        elif choice == '2':
            self.handle_create_user()
        elif choice == '3':
            self.handle_update_user()
        elif choice == '4':
            self.handle_delete_user()
    
    def handle_create_user(self):
        print_header("创建新用户")
        
        print("\n用户角色: admin (管理员), librarian (图书管理员), user (普通用户)")
        
        user_data = {
            'username': get_input("用户名"),
            'password': get_input("密码 (至少6位)"),
            'name': get_input("姓名"),
            'email': get_input("邮箱 (可选)", required=False),
            'phone': get_input("电话 (可选)", required=False),
            'role': get_input("角色", default='user'),
            'department': get_input("部门 (可选)", required=False)
        }
        
        if confirm_action("确定要创建此用户吗？"):
            success, message = self.auth.create_user(user_data)
            if success:
                print_success(message)
            else:
                print_error(message)
        
        pause()
    
    def handle_update_user(self):
        from app.services import UserService
        
        print_header("修改用户信息")
        
        user_id = get_integer("请输入用户ID", min_value=1)
        
        user = UserService.get_user_by_id(self.db, user_id)
        if not user:
            print_error("用户不存在")
            pause()
            return
        
        print(f"\n当前信息:")
        print(f"  用户名: {user.username}")
        print(f"  姓名: {user.name}")
        print(f"  角色: {user.role}")
        print(f"  邮箱: {user.email or '无'}")
        print(f"  电话: {user.phone or '无'}")
        print(f"  部门: {user.department or '无'}")
        
        print("\n请输入新的信息 (直接回车保持原值):")
        
        update_data = {}
        
        new_name = get_input(f"姓名 [{user.name}]", required=False)
        if new_name:
            update_data['name'] = new_name
        
        new_email = get_input(f"邮箱 [{user.email or '无'}]", required=False)
        if new_email:
            update_data['email'] = new_email
        
        new_phone = get_input(f"电话 [{user.phone or '无'}]", required=False)
        if new_phone:
            update_data['phone'] = new_phone
        
        new_role = get_input(f"角色 [{user.role}]", required=False)
        if new_role:
            update_data['role'] = new_role
        
        new_department = get_input(f"部门 [{user.department or '无'}]", required=False)
        if new_department:
            update_data['department'] = new_department
        
        if confirm_action("是否要修改密码？"):
            new_password = get_input("新密码 (至少6位)")
            if len(new_password) >= 6:
                update_data['password'] = new_password
            else:
                print_warning("密码长度不足，未修改密码")
        
        if not update_data:
            print_info("没有任何修改")
            pause()
            return
        
        if confirm_action("确定要修改用户信息吗？"):
            user = UserService.update_user(self.db, user_id, update_data)
            if user:
                print_success("用户信息更新成功")
            else:
                print_error("更新失败")
        
        pause()
    
    def handle_delete_user(self):
        from app.services import UserService
        
        print_header("删除用户")
        
        user_id = get_integer("请输入用户ID", min_value=1)
        
        user = UserService.get_user_by_id(self.db, user_id)
        if not user:
            print_error("用户不存在")
            pause()
            return
        
        print(f"\n用户信息:")
        print(f"  用户名: {user.username}")
        print(f"  姓名: {user.name}")
        print(f"  角色: {user.role}")
        
        if confirm_action("确定要删除此用户吗？有未完成借阅记录的用户无法删除！"):
            success = UserService.delete_user(self.db, user_id)
            if success:
                print_success("用户删除成功")
            else:
                print_error("删除失败，可能是用户有未完成的借阅记录")
        
        pause()
    
    def show_statistics(self):
        print_header("统计报表")
        
        print("\n1. 总体统计")
        print("2. 借阅趋势 (近30天)")
        print("3. 证件类型统计")
        print("4. 逾期统计")
        print("5. 借阅排行榜")
        print("0. 返回")
        
        choice = get_user_choice("请选择: ", ['0', '1', '2', '3', '4', '5'])
        
        if choice == '0':
            return
        elif choice == '1':
            self.show_overall_statistics()
        elif choice == '2':
            self.show_borrow_trend()
        elif choice == '3':
            self.show_document_type_stats()
        elif choice == '4':
            self.show_overdue_stats()
        elif choice == '5':
            self.show_top_borrowers()
    
    def show_overall_statistics(self):
        print_header("总体统计")
        
        success, stats = self.stats_ctrl.get_overall_statistics()
        
        if not success:
            print_error(stats.get('error', '获取统计失败'))
            pause()
            return
        
        doc_stats = stats.get('documents', {})
        user_stats = stats.get('users', {})
        borrow_stats = stats.get('borrows', {})
        deposit_stats = stats.get('deposits', {})
        
        print(f"\n【证件统计】")
        print(f"  证件总数: {doc_stats.get('total', 0)}")
        print(f"  可用证件: {doc_stats.get('available', 0)}")
        print(f"  已借出: {doc_stats.get('borrowed', 0)}")
        print(f"  其他状态: {doc_stats.get('other', 0)}")
        
        print(f"\n【用户统计】")
        print(f"  用户总数: {user_stats.get('total', 0)}")
        
        print(f"\n【借阅统计】")
        print(f"  总借阅次数: {borrow_stats.get('total', 0)}")
        print(f"  逾期记录: {borrow_stats.get('overdue', 0)}")
        
        print(f"\n【押金统计】")
        print(f"  已收取总额: {deposit_stats.get('total_paid', 0)} 元")
        print(f"  已退还总额: {deposit_stats.get('total_refunded', 0)} 元")
        print(f"  当前持有: {deposit_stats.get('current_held', 0)} 元")
        
        pause()
    
    def show_borrow_trend(self):
        print_header("借阅趋势 (近30天)")
        
        success, trend = self.stats_ctrl.get_daily_borrow_trend(30)
        
        if not success or not trend:
            print_info("暂无借阅趋势数据")
            pause()
            return
        
        headers = ["日期", "借阅数量"]
        rows = [[t['date'], t['count']] for t in trend]
        
        print_table(headers, rows, "每日借阅趋势")
        pause()
    
    def show_document_type_stats(self):
        print_header("证件类型统计")
        
        success, stats = self.stats_ctrl.get_document_type_statistics()
        
        if not success:
            print_error(stats.get('error', '获取统计失败'))
            pause()
            return
        
        if not stats:
            print_info("暂无数据")
            pause()
            return
        
        headers = ["证件类型", "数量"]
        rows = [[k, v] for k, v in stats.items()]
        
        print_table(headers, rows, "证件类型分布")
        pause()
    
    def show_overdue_stats(self):
        print_header("逾期统计")
        
        success, stats = self.stats_ctrl.get_overdue_statistics()
        
        if not success:
            print_error(stats.get('error', '获取统计失败'))
            pause()
            return
        
        print(f"\n逾期总数: {stats.get('total_overdue', 0)}")
        
        overdue_by_days = stats.get('overdue_by_days', {})
        if overdue_by_days:
            print(f"\n逾期天数分布:")
            for period, count in overdue_by_days.items():
                print(f"  {period}: {count} 条")
        
        pause()
    
    def show_top_borrowers(self):
        print_header("借阅排行榜")
        
        success, top_borrowers = self.stats_ctrl.get_top_borrowers(10)
        
        if not success or not top_borrowers:
            print_info("暂无数据")
            pause()
            return
        
        headers = ["排名", "用户名", "姓名", "借阅次数"]
        rows = []
        for i, borrower in enumerate(top_borrowers, 1):
            rows.append([
                i,
                borrower['username'],
                borrower['name'],
                borrower['borrow_count']
            ])
        
        print_table(headers, rows, "借阅次数最多的用户")
        pause()
    
    def show_profile_management(self):
        print_header("个人信息管理")
        
        user = self.auth.get_current_user()
        
        print(f"\n当前信息:")
        print(f"  用户名: {user.username}")
        print(f"  姓名: {user.name}")
        print(f"  角色: {user.role}")
        print(f"  邮箱: {user.email or '无'}")
        print(f"  电话: {user.phone or '无'}")
        print(f"  部门: {user.department or '无'}")
        
        print("\n1. 修改个人信息")
        print("2. 修改密码")
        print("0. 返回")
        
        choice = get_user_choice("请选择: ", ['0', '1', '2'])
        
        if choice == '0':
            return
        elif choice == '1':
            self.handle_update_profile()
        elif choice == '2':
            self.handle_change_password()
    
    def handle_update_profile(self):
        print_header("修改个人信息")
        
        user = self.auth.get_current_user()
        
        print("\n请输入新的信息 (直接回车保持原值):")
        
        update_data = {}
        
        new_name = get_input(f"姓名 [{user.name}]", required=False)
        if new_name:
            update_data['name'] = new_name
        
        new_email = get_input(f"邮箱 [{user.email or '无'}]", required=False)
        if new_email:
            update_data['email'] = new_email
        
        new_phone = get_input(f"电话 [{user.phone or '无'}]", required=False)
        if new_phone:
            update_data['phone'] = new_phone
        
        if not update_data:
            print_info("没有任何修改")
            pause()
            return
        
        if confirm_action("确定要修改个人信息吗？"):
            success, message = self.auth.update_profile(update_data)
            if success:
                print_success(message)
            else:
                print_error(message)
        
        pause()
    
    def handle_change_password(self):
        print_header("修改密码")
        
        old_password = get_input("请输入原密码")
        new_password = get_input("请输入新密码 (至少6位)")
        confirm_password = get_input("请确认新密码")
        
        if new_password != confirm_password:
            print_error("两次输入的新密码不一致")
            pause()
            return
        
        if len(new_password) < 6:
            print_error("新密码长度至少为6位")
            pause()
            return
        
        if confirm_action("确定要修改密码吗？"):
            success, message = self.auth.change_password(old_password, new_password)
            if success:
                print_success(message)
            else:
                print_error(message)
        
        pause()
    
    def close(self):
        self.db.close()

def main():
    try:
        system = DocumentBorrowSystem()
        system.run()
    except KeyboardInterrupt:
        print("\n\n程序已退出")
    finally:
        if 'system' in locals():
            system.close()

if __name__ == "__main__":
    main()
