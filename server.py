from flask import Flask, request, jsonify, render_template
import sqlite3
from datetime import datetime

app = Flask(__name__)

# 数据库文件路径
DATABASE = 'finance.db'

# 初始化数据库
def init_db():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # 创建账单表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL,  -- income 或 expense
            amount REAL NOT NULL,
            category TEXT,
            description TEXT,
            date TEXT NOT NULL,
            employee_id INTEGER,
            FOREIGN KEY (employee_id) REFERENCES employees (id)
        )
    ''')
    
    # 创建员工表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            position TEXT,
            salary REAL NOT NULL,
            bonus REAL DEFAULT 0,
            created_date TEXT
        )
    ''')
    
    # 创建工资记录表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS salary_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER,
            month TEXT NOT NULL,
            base_salary REAL NOT NULL,
            bonus REAL DEFAULT 0,
            deductions REAL DEFAULT 0,
            total REAL NOT NULL,
            paid_date TEXT,
            FOREIGN KEY (employee_id) REFERENCES employees (id)
        )
    ''')
    
    conn.commit()
    conn.close()

# 获取数据库连接
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# 首页路由
@app.route('/')
def index():
    return render_template('index.html')

# 获取所有账单
@app.route('/api/transactions', methods=['GET'])
def get_transactions():
    conn = get_db_connection()
    transactions = conn.execute('SELECT * FROM transactions ORDER BY date DESC').fetchall()
    conn.close()
    
    return jsonify([dict(transaction) for transaction in transactions])

# 添加账单
@app.route('/api/transactions', methods=['POST'])
def add_transaction():
    data = request.get_json()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO transactions (type, amount, category, description, date, employee_id)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (
        data['type'],
        data['amount'],
        data['category'],
        data['description'],
        data['date'],
        data.get('employee_id')
    ))
    
    conn.commit()
    transaction_id = cursor.lastrowid
    conn.close()
    
    return jsonify({'id': transaction_id, 'message': '账单添加成功'})

# 更新账单
@app.route('/api/transactions/<int:id>', methods=['PUT'])
def update_transaction(id):
    data = request.get_json()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE transactions
        SET type=?, amount=?, category=?, description=?, date=?, employee_id=?
        WHERE id=?
    ''', (
        data['type'],
        data['amount'],
        data['category'],
        data['description'],
        data['date'],
        data.get('employee_id'),
        id
    ))
    
    conn.commit()
    conn.close()
    
    return jsonify({'message': '账单更新成功'})

# 删除账单
@app.route('/api/transactions/<int:id>', methods=['DELETE'])
def delete_transaction(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM transactions WHERE id=?', (id,))
    
    conn.commit()
    conn.close()
    
    return jsonify({'message': '账单删除成功'})

# 获取所有员工
@app.route('/api/employees', methods=['GET'])
def get_employees():
    conn = get_db_connection()
    employees = conn.execute('SELECT * FROM employees ORDER BY name').fetchall()
    conn.close()
    
    return jsonify([dict(employee) for employee in employees])

# 添加员工
@app.route('/api/employees', methods=['POST'])
def add_employee():
    data = request.get_json()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO employees (name, position, salary, bonus, created_date)
        VALUES (?, ?, ?, ?, ?)
    ''', (
        data['name'],
        data['position'],
        data['salary'],
        data.get('bonus', 0),
        datetime.now().strftime('%Y-%m-%d')
    ))
    
    conn.commit()
    employee_id = cursor.lastrowid
    conn.close()
    
    return jsonify({'id': employee_id, 'message': '员工添加成功'})

# 更新员工
@app.route('/api/employees/<int:id>', methods=['PUT'])
def update_employee(id):
    data = request.get_json()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE employees
        SET name=?, position=?, salary=?, bonus=?
        WHERE id=?
    ''', (
        data['name'],
        data['position'],
        data['salary'],
        data.get('bonus', 0),
        id
    ))
    
    conn.commit()
    conn.close()
    
    return jsonify({'message': '员工信息更新成功'})

# 删除员工
@app.route('/api/employees/<int:id>', methods=['DELETE'])
def delete_employee(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM employees WHERE id=?', (id,))
    
    conn.commit()
    conn.close()
    
    return jsonify({'message': '员工删除成功'})

# 添加工资记录
@app.route('/api/salary_records', methods=['POST'])
def add_salary_record():
    data = request.get_json()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO salary_records (employee_id, month, base_salary, bonus, deductions, total, paid_date)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (
        data['employee_id'],
        data['month'],
        data['base_salary'],
        data.get('bonus', 0),
        data.get('deductions', 0),
        data['total'],
        data.get('paid_date')
    ))
    
    conn.commit()
    record_id = cursor.lastrowid
    conn.close()
    
    return jsonify({'id': record_id, 'message': '工资记录添加成功'})

# 获取指定月份的账单统计
@app.route('/api/statistics/monthly/<string:month>', methods=['GET'])
def get_monthly_statistics(month):
    conn = get_db_connection()
    
    # 获取该月的所有交易
    transactions = conn.execute('''
        SELECT * FROM transactions 
        WHERE date LIKE ?
        ORDER BY date DESC
    ''', (f'{month}%',)).fetchall()
    
    # 计算总收入和总支出
    total_income = sum(t['amount'] for t in transactions if t['type'] == 'income')
    total_expense = sum(t['amount'] for t in transactions if t['type'] == 'expense')
    
    # 按类别分组统计
    category_stats = {}
    for t in transactions:
        category = t['category'] or '未分类'
        if category not in category_stats:
            category_stats[category] = {'income': 0, 'expense': 0}
        
        if t['type'] == 'income':
            category_stats[category]['income'] += t['amount']
        else:
            category_stats[category]['expense'] += t['amount']
    
    conn.close()
    
    return jsonify({
        'month': month,
        'total_income': total_income,
        'total_expense': total_expense,
        'net_profit': total_income - total_expense,
        'category_stats': category_stats,
        'transaction_count': len(transactions)
    })

# 获取上个月的统计信息用于对比
@app.route('/api/statistics/monthly/<string:month>/previous', methods=['GET'])
def get_previous_month_statistics(month):
    # 简单的日期处理，实际应用中应该更精确
    year, month_num = map(int, month.split('-'))
    if month_num == 1:
        prev_year = year - 1
        prev_month = 12
    else:
        prev_year = year
        prev_month = month_num - 1
    
    prev_month_str = f"{prev_year}-{prev_month:02d}"
    
    conn = get_db_connection()
    
    # 获取上个月的所有交易
    transactions = conn.execute('''
        SELECT * FROM transactions 
        WHERE date LIKE ?
        ORDER BY date DESC
    ''', (f'{prev_month_str}%',)).fetchall()
    
    # 计算总收入和总支出
    total_income = sum(t['amount'] for t in transactions if t['type'] == 'income')
    total_expense = sum(t['amount'] for t in transactions if t['type'] == 'expense')
    
    conn.close()
    
    return jsonify({
        'month': prev_month_str,
        'total_income': total_income,
        'total_expense': total_expense,
        'net_profit': total_income - total_expense
    })

# 获取员工工资统计
@app.route('/api/statistics/employee/<int:employee_id>', methods=['GET'])
def get_employee_salary_stats(employee_id):
    conn = get_db_connection()
    
    # 获取员工信息
    employee = conn.execute('SELECT * FROM employees WHERE id=?', (employee_id,)).fetchone()
    
    # 获取该员工的工资记录
    salary_records = conn.execute('''
        SELECT * FROM salary_records 
        WHERE employee_id=?
        ORDER BY month DESC
    ''', (employee_id,)).fetchall()
    
    conn.close()
    
    if not employee:
        return jsonify({'error': '员工不存在'}), 404
    
    return jsonify({
        'employee': dict(employee),
        'salary_records': [dict(record) for record in salary_records]
    })

# 获取所有员工工资记录
@app.route('/api/salary_records', methods=['GET'])
def get_all_salary_records():
    conn = get_db_connection()
    records = conn.execute('''
        SELECT sr.*, e.name as employee_name 
        FROM salary_records sr 
        JOIN employees e ON sr.employee_id = e.id
        ORDER BY sr.month DESC, e.name
    ''').fetchall()
    conn.close()
    
    return jsonify([dict(record) for record in records])

# 获取月度收支趋势数据
@app.route('/api/statistics/monthly_trend', methods=['GET'])
def get_monthly_trend():
    conn = get_db_connection()
    
    # 获取最近6个月的收支数据
    # 这里我们通过SQL查询按月份分组的收入和支出总额
    trend_data = conn.execute('''
        SELECT
            strftime('%Y-%m', date) as month,
            SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END) as total_income,
            SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END) as total_expense
        FROM transactions
        GROUP BY strftime('%Y-%m', date)
        ORDER BY month DESC
        LIMIT 6
    ''').fetchall()
    
    conn.close()
    
    # 反转数据顺序，使时间从早到晚显示
    result = [dict(row) for row in trend_data]
    result.reverse()
    
    # 确保所有数值都是数字类型
    for item in result:
        item['total_income'] = float(item['total_income']) if item['total_income'] else 0
        item['total_expense'] = float(item['total_expense']) if item['total_expense'] else 0
    
    return jsonify(result)

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=4413, ssl_context='adhoc')