import sqlite3
import hashlib
import os
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, session, url_for, flash, g

app = Flask(__name__)
app.secret_key = os.urandom(24)
DATABASE = os.path.join(app.instance_path, 'agriconnect.db')

os.makedirs(app.instance_path, exist_ok=True)

ROLES = {
    'farmer': 'Farmer',
    'buyer_domestic': 'Domestic Buyer',
    'buyer_international': 'International Buyer',
    'storage': 'Cold Storage Operator',
    'expert': 'Agriculture Expert',
    'logistics': 'Logistics Provider',
    'financial': 'Financial Institution',
    'gov': 'Government / Certification Agency',
}

ROLE_DESCRIPTIONS = {
    'farmer': 'Grow and sell crops directly to buyers.',
    'buyer_domestic': 'Purchase crops from farmers for local distribution.',
    'buyer_international': 'Import/export crops across borders.',
    'storage': 'Store crops in cold storage / warehouses.',
    'expert': 'Provide guidance on crop lifecycle & best practices.',
    'logistics': 'Transport crops from farm to buyer.',
    'financial': 'Process payments and provide crop loans.',
    'gov': 'Issue certifications and verify compliance.',
}

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA journal_mode=WAL")
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        db.executescript('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                business_name TEXT,
                phone TEXT,
                address TEXT,
                verified INTEGER DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS crops (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                farmer_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                variety TEXT,
                quantity REAL NOT NULL,
                unit TEXT DEFAULT 'kg',
                price_per_unit REAL NOT NULL,
                description TEXT,
                status TEXT DEFAULT 'available',
                image_url TEXT,
        certification TEXT,
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (farmer_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                crop_id INTEGER NOT NULL,
                buyer_id INTEGER NOT NULL,
                farmer_id INTEGER NOT NULL,
                quantity REAL NOT NULL,
                total_price REAL NOT NULL,
                status TEXT DEFAULT 'pending',
                payment_status TEXT DEFAULT 'pending',
                storage_id INTEGER,
                logistics_id INTEGER,
                delivery_address TEXT,
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (crop_id) REFERENCES crops(id),
                FOREIGN KEY (buyer_id) REFERENCES users(id),
                FOREIGN KEY (farmer_id) REFERENCES users(id),
                FOREIGN KEY (storage_id) REFERENCES users(id),
                FOREIGN KEY (logistics_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                from_user_id INTEGER NOT NULL,
                to_user_id INTEGER NOT NULL,
                method TEXT DEFAULT 'bank_transfer',
                status TEXT DEFAULT 'pending',
                created_at TEXT DEFAULT (datetime('now')),
                processed_at TEXT,
                FOREIGN KEY (order_id) REFERENCES orders(id),
                FOREIGN KEY (from_user_id) REFERENCES users(id),
                FOREIGN KEY (to_user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS storage_facilities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                operator_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                location TEXT,
                capacity_kg REAL NOT NULL,
                available_kg REAL NOT NULL,
                price_per_kg REAL DEFAULT 0,
                type TEXT DEFAULT 'cold_storage',
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (operator_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS storage_assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                facility_id INTEGER NOT NULL,
                quantity_kg REAL NOT NULL,
                fee REAL NOT NULL,
                status TEXT DEFAULT 'active',
                start_date TEXT DEFAULT (datetime('now')),
                end_date TEXT,
                FOREIGN KEY (order_id) REFERENCES orders(id),
                FOREIGN KEY (facility_id) REFERENCES storage_facilities(id)
            );

            CREATE TABLE IF NOT EXISTS expert_advice (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                farmer_id INTEGER NOT NULL,
                expert_id INTEGER NOT NULL,
                crop_id INTEGER,
                title TEXT NOT NULL,
                advice TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (farmer_id) REFERENCES users(id),
                FOREIGN KEY (expert_id) REFERENCES users(id),
                FOREIGN KEY (crop_id) REFERENCES crops(id)
            );

            CREATE TABLE IF NOT EXISTS logistics_routes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                provider_id INTEGER NOT NULL,
                order_id INTEGER NOT NULL,
                pickup_from TEXT NOT NULL,
                deliver_to TEXT NOT NULL,
                distance_km REAL,
                fee REAL,
                status TEXT DEFAULT 'pending',
                created_at TEXT DEFAULT (datetime('now')),
                completed_at TEXT,
                FOREIGN KEY (provider_id) REFERENCES users(id),
                FOREIGN KEY (order_id) REFERENCES orders(id)
            );
        ''')
        db.commit()

def seed_data():
    db = get_db()
    if db.execute("SELECT COUNT(*) FROM users").fetchone()[0] > 0:
        return

    def hash_pw(pw):
        return hashlib.sha256(pw.encode()).hexdigest()

    users = [
        ('farmer1', 'ram@farm.com', hash_pw('pass123'), 'farmer', 'Ram\'s Organic Farm', '9876543210', 'Village Palam, Punjab', 1),
        ('farmer2', 'lakshmi@farm.com', hash_pw('pass123'), 'farmer', 'Lakshmi Agri Produce', '9876543211', 'Krishna District, Andhra', 1),
        ('buyer1', 'amit@bazaar.com', hash_pw('pass123'), 'buyer_domestic', 'Amit Wholesale Bazaar', '9876543212', 'Azadpur Mandi, Delhi', 1),
        ('buyer2', 'priya@mart.com', hash_pw('pass123'), 'buyer_domestic', 'Priya Retail Mart', '9876543213', 'MG Road, Bangalore', 1),
        ('importer1', 'carlos@trade.com', hash_pw('pass123'), 'buyer_international', 'Carlos Global Imports', '9876543214', 'Rotterdam, Netherlands', 1),
        ('coldstore1', 'rakesh@cold.com', hash_pw('pass123'), 'storage', 'Rakesh Cold Storage', '9876543215', 'Ludhiana, Punjab', 1),
        ('expert1', 'dr.sharma@agri.com', hash_pw('pass123'), 'expert', 'Dr. Sharma Agri Consulting', '9876543216', 'ICAR, New Delhi', 1),
        ('logistics1', 'gopal@logistics.com', hash_pw('pass123'), 'logistics', 'Gopal Transport Services', '9876543217', 'GT Road, Karnal', 1),
        ('fin1', 'sbi@finance.com', hash_pw('pass123'), 'financial', 'State Bank Agri Finance', '9876543218', 'Mumbai, Maharashtra', 1),
        ('gov1', 'inspector@agri.gov.in', hash_pw('pass123'), 'gov', 'AGMARK Certification', '9876543219', 'Krishi Bhawan, Delhi', 1),
    ]
    db.executemany("INSERT INTO users (username, email, password_hash, role, business_name, phone, address, verified) VALUES (?,?,?,?,?,?,?,?)", [(u[0], u[1], u[2], u[3], u[4], u[5], u[6], u[7]) for u in users])

    crops = [
        (1, 'Basmati Rice', 'Pusa 1121', 5000, 'kg', 85, 'Premium long-grain basmati, single polished', 'available', 'Organic India'),
        (1, 'Wheat', 'HD 2967', 10000, 'kg', 28, 'High-protein winter wheat', 'available', 'FSSAI'),
        (2, 'Mangoes', 'Alphonso', 2000, 'kg', 150, 'Ratnagiri Alphonso, export quality', 'available', 'GI Tagged'),
        (2, 'Cotton', 'Bt Cotton', 5000, 'kg', 65, 'High-grade cotton bales', 'available', 'NAB'),
    ]
    db.executemany("INSERT INTO crops (farmer_id, name, variety, quantity, unit, price_per_unit, description, status, certification) VALUES (?,?,?,?,?,?,?,?,?)", crops)

    facilities = [
        (6, 'Rakesh Mega Cold Storage', 'Ludhiana, Punjab', 50000, 35000, 5, 'cold_storage'),
        (6, 'Punjab Agri Warehouse', 'Jalandhar, Punjab', 100000, 80000, 3, 'dry_storage'),
    ]
    db.executemany("INSERT INTO storage_facilities (operator_id, name, location, capacity_kg, available_kg, price_per_kg, type) VALUES (?,?,?,?,?,?,?)", facilities)

    advice_list = [
        (1, 7, 1, 'Optimal Irrigation Schedule', 'For Basmati rice, maintain 5cm standing water during flowering stage. Reduce water 2 weeks before harvest for better grain quality.'),
        (2, 7, 3, 'Alphonso Harvest Timing', 'Harvest at 75-80% maturity. The mangoes will ripen naturally during transit. Dip in hot water (52°C for 5 min) for export quarantine compliance.'),
    ]
    db.executemany("INSERT INTO expert_advice (farmer_id, expert_id, crop_id, title, advice) VALUES (?,?,?,?,?)", advice_list)

    db.commit()

with app.app_context():
    init_db()
    seed_data()

def login_required(f):
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    wrapper.__doc__ = f.__doc__
    return wrapper

def role_required(*roles):
    def make_decorator(f):
        def wrapper(*args, **kwargs):
            if 'role' not in session or session['role'] not in roles:
                flash('Access denied for your role', 'danger')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        wrapper.__name__ = f.__name__
        wrapper.__doc__ = f.__doc__
        return wrapper
    return make_decorator
    return decorator

@app.context_processor
def inject_globals():
    return dict(roles=ROLES, role_desc=ROLE_DESCRIPTIONS, now=datetime.now())

@app.route('/')
def index():
    db = get_db()
    crop_count = db.execute("SELECT COUNT(*) FROM crops WHERE status='available'").fetchone()[0]
    user_count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    order_count = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    return render_template('index.html', crop_count=crop_count, user_count=user_count, order_count=order_count)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if user and user['password_hash'] == hashlib.sha256(password.encode()).hexdigest():
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            session['business_name'] = user['business_name']
            flash(f'Welcome back, {user["business_name"]}!', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid username or password', 'danger')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']
        business_name = request.form['business_name']
        phone = request.form.get('phone', '')
        address = request.form.get('address', '')
        db = get_db()
        existing = db.execute("SELECT id FROM users WHERE username = ? OR email = ?", (username, email)).fetchone()
        if existing:
            flash('Username or email already exists', 'danger')
            return render_template('register.html', roles=ROLES)
        db.execute("INSERT INTO users (username, email, password_hash, role, business_name, phone, address) VALUES (?,?,?,?,?,?,?)",
                   (username, email, hashlib.sha256(password.encode()).hexdigest(), role, business_name, phone, address))
        db.commit()
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', roles=ROLES)

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    db = get_db()
    role = session['role']
    user_id = session['user_id']

    if role == 'farmer':
        crops = db.execute("SELECT * FROM crops WHERE farmer_id = ? ORDER BY created_at DESC", (user_id,)).fetchall()
        orders = db.execute("""
            SELECT o.*, c.name as crop_name, u.business_name as buyer_name
            FROM orders o JOIN crops c ON o.crop_id = c.id
            JOIN users u ON o.buyer_id = u.id
            WHERE o.farmer_id = ? ORDER BY o.created_at DESC
        """, (user_id,)).fetchall()
        advice = db.execute("""
            SELECT ea.*, u.business_name as expert_name
            FROM expert_advice ea JOIN users u ON ea.expert_id = u.id
            WHERE ea.farmer_id = ? ORDER BY ea.created_at DESC
        """, (user_id,)).fetchall()
        total_earnings = db.execute("SELECT COALESCE(SUM(total_price),0) FROM orders WHERE farmer_id = ? AND payment_status='paid'", (user_id,)).fetchone()[0]
        return render_template('farmer/dashboard.html', crops=crops, orders=orders, advices=advice, total_earnings=total_earnings)

    elif role in ('buyer_domestic', 'buyer_international'):
        orders = db.execute("""
            SELECT o.*, c.name as crop_name, c.variety, u.business_name as farmer_name, c.unit
            FROM orders o JOIN crops c ON o.crop_id = c.id
            JOIN users u ON o.farmer_id = u.id
            WHERE o.buyer_id = ? ORDER BY o.created_at DESC
        """, (user_id,)).fetchall()
        total_spent = db.execute("SELECT COALESCE(SUM(total_price),0) FROM orders WHERE buyer_id = ? AND payment_status='paid'", (user_id,)).fetchone()[0]
        return render_template('buyer/dashboard.html', orders=orders, total_spent=total_spent, is_international=(role == 'buyer_international'))

    elif role == 'storage':
        facilities = db.execute("SELECT * FROM storage_facilities WHERE operator_id = ?", (user_id,)).fetchall()
        assignments = db.execute("""
            SELECT sa.*, sf.name as facility_name, o.id as order_id, c.name as crop_name
            FROM storage_assignments sa
            JOIN storage_facilities sf ON sa.facility_id = sf.id
            JOIN orders o ON sa.order_id = o.id
            JOIN crops c ON o.crop_id = c.id
            WHERE sf.operator_id = ?
        """, (user_id,)).fetchall()
        return render_template('storage/dashboard.html', facilities=facilities, assignments=assignments)

    elif role == 'expert':
        advice_given = db.execute("""
            SELECT ea.*, u.business_name as farmer_name, c.name as crop_name
            FROM expert_advice ea
            JOIN users u ON ea.farmer_id = u.id
            LEFT JOIN crops c ON ea.crop_id = c.id
            WHERE ea.expert_id = ? ORDER BY ea.created_at DESC
        """, (user_id,)).fetchall()
        return render_template('expert/dashboard.html', advices=advice_given)

    elif role == 'logistics':
        routes = db.execute("""
            SELECT lr.*, o.id as order_id, c.name as crop_name
            FROM logistics_routes lr
            JOIN orders o ON lr.order_id = o.id
            JOIN crops c ON o.crop_id = c.id
            WHERE lr.provider_id = ?
        """, (user_id,)).fetchall()
        return render_template('logistics/dashboard.html', routes=routes)

    elif role == 'financial':
        payments = db.execute("""
            SELECT p.*, o.id as order_id, c.name as crop_name,
                   fu.business_name as from_name, tu.business_name as to_name
            FROM payments p
            JOIN orders o ON p.order_id = o.id
            JOIN crops c ON o.crop_id = c.id
            JOIN users fu ON p.from_user_id = fu.id
            JOIN users tu ON p.to_user_id = tu.id
            ORDER BY p.created_at DESC
        """).fetchall()
        return render_template('financial/dashboard.html', payments=payments)

    elif role == 'gov':
        unverified_farmers = db.execute("SELECT * FROM users WHERE role='farmer' AND verified=0").fetchall()
        recent_crops = db.execute("""
            SELECT c.*, u.business_name as farmer_name
            FROM crops c JOIN users u ON c.farmer_id = u.id
            ORDER BY c.created_at DESC LIMIT 20
        """).fetchall()
        return render_template('gov/dashboard.html', unverified_farmers=unverified_farmers, recent_crops=recent_crops)

    return redirect(url_for('index'))

@app.route('/marketplace')
@login_required
@role_required('buyer_domestic', 'buyer_international', 'gov')
def marketplace():
    db = get_db()
    search = request.args.get('q', '')
    min_price = request.args.get('min_price', 0, type=float)
    max_price = request.args.get('max_price', 0, type=float)
    query = "SELECT c.*, u.business_name as farmer_name, u.phone as farmer_phone, u.address as farmer_address FROM crops c JOIN users u ON c.farmer_id = u.id WHERE c.status='available'"
    params = []
    if search:
        query += " AND (c.name LIKE ? OR c.variety LIKE ? OR c.description LIKE ?)"
        params.extend([f'%{search}%'] * 3)
    if min_price:
        query += " AND c.price_per_unit >= ?"
        params.append(min_price)
    if max_price:
        query += " AND c.price_per_unit <= ?"
        params.append(max_price)
    query += " ORDER BY c.created_at DESC"
    crops = db.execute(query, params).fetchall()
    return render_template('buyer/marketplace.html', crops=crops)

@app.route('/crop/add', methods=['GET', 'POST'])
@login_required
@role_required('farmer')
def add_crop():
    if request.method == 'POST':
        db = get_db()
        db.execute("INSERT INTO crops (farmer_id, name, variety, quantity, unit, price_per_unit, description, certification) VALUES (?,?,?,?,?,?,?,?)",
                   (session['user_id'], request.form['name'], request.form['variety'],
                    float(request.form['quantity']), request.form['unit'],
                    float(request.form['price_per_unit']), request.form['description'],
                    request.form.get('certification', '')))
        db.commit()
        flash('Crop listed successfully!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('farmer/add_crop.html')

@app.route('/order/create/<int:crop_id>', methods=['POST'])
@login_required
@role_required('buyer_domestic', 'buyer_international')
def create_order(crop_id):
    db = get_db()
    crop = db.execute("SELECT * FROM crops WHERE id = ? AND status='available'", (crop_id,)).fetchone()
    if not crop:
        flash('Crop not available', 'danger')
        return redirect(url_for('marketplace'))
    quantity = float(request.form['quantity'])
    if quantity > crop['quantity']:
        flash('Requested quantity exceeds available stock', 'danger')
        return redirect(url_for('marketplace'))
    total_price = quantity * crop['price_per_unit']
    delivery = request.form.get('delivery_address', '')
    db.execute("INSERT INTO orders (crop_id, buyer_id, farmer_id, quantity, total_price, status, delivery_address) VALUES (?,?,?,?,?,?,?)",
               (crop_id, session['user_id'], crop['farmer_id'], quantity, total_price, 'confirmed', delivery))
    remaining = crop['quantity'] - quantity
    if remaining <= 0:
        db.execute("UPDATE crops SET status='sold', quantity=0 WHERE id=?", (crop_id,))
    else:
        db.execute("UPDATE crops SET quantity=? WHERE id=?", (remaining, crop_id))
    db.commit()
    flash(f'Order placed! Total: ₹{total_price:,.2f}', 'success')
    return redirect(url_for('dashboard'))

@app.route('/payment/make/<int:order_id>', methods=['POST'])
@login_required
def make_payment(order_id):
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if not order:
        flash('Order not found', 'danger')
        return redirect(url_for('dashboard'))
    user_id = session['user_id']
    if order['buyer_id'] != user_id:
        flash('Only the buyer can make payments', 'danger')
        return redirect(url_for('dashboard'))

    fin_users = db.execute("SELECT id FROM users WHERE role='financial'").fetchall()
    fin_id = fin_users[0]['id'] if fin_users else user_id

    db.execute("UPDATE orders SET payment_status='paid', status='completed' WHERE id=?", (order_id,))
    db.execute("INSERT INTO payments (order_id, amount, from_user_id, to_user_id, status, processed_at) VALUES (?,?,?,?,?,datetime('now'))",
               (order_id, order['total_price'], user_id, order['farmer_id'], 'processed'))
    flash(f'Payment of ₹{order["total_price"]:,.2f} processed!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/storage/assign', methods=['POST'])
@login_required
@role_required('storage')
def assign_storage():
    db = get_db()
    order_id = request.form['order_id']
    facility_id = request.form['facility_id']
    quantity = float(request.form['quantity_kg'])
    facility = db.execute("SELECT * FROM storage_facilities WHERE id = ?", (facility_id,)).fetchone()
    if not facility or facility['available_kg'] < quantity:
        flash('Insufficient storage capacity', 'danger')
        return redirect(url_for('dashboard'))
    fee = quantity * facility['price_per_kg']
    db.execute("INSERT INTO storage_assignments (order_id, facility_id, quantity_kg, fee) VALUES (?,?,?,?)",
               (order_id, facility_id, quantity, fee))
    db.execute("UPDATE storage_facilities SET available_kg = available_kg - ? WHERE id=?", (quantity, facility_id))
    db.execute("UPDATE orders SET storage_id=? WHERE id=?", (session['user_id'], order_id))
    db.commit()
    flash(f'Storage assigned. Fee: ₹{fee:,.2f}', 'success')
    return redirect(url_for('dashboard'))

@app.route('/logistics/assign', methods=['POST'])
@login_required
@role_required('logistics')
def assign_logistics():
    db = get_db()
    order_id = request.form['order_id']
    pickup = request.form['pickup_from']
    deliver = request.form['deliver_to']
    distance = float(request.form.get('distance_km', 0))
    fee = float(request.form.get('fee', distance * 10))
    db.execute("INSERT INTO logistics_routes (provider_id, order_id, pickup_from, deliver_to, distance_km, fee, status) VALUES (?,?,?,?,?,?,?)",
               (session['user_id'], order_id, pickup, deliver, distance, fee, 'in_transit'))
    db.execute("UPDATE orders SET logistics_id=?, status='in_transit' WHERE id=?", (session['user_id'], order_id))
    db.commit()
    flash(f'Logistics assigned! Fee: ₹{fee:,.2f}', 'success')
    return redirect(url_for('dashboard'))

@app.route('/logistics/complete/<int:route_id>', methods=['POST'])
@login_required
@role_required('logistics')
def complete_logistics(route_id):
    db = get_db()
    route = db.execute("SELECT * FROM logistics_routes WHERE id = ?", (route_id,)).fetchone()
    if route:
        db.execute("UPDATE logistics_routes SET status='delivered', completed_at=datetime('now') WHERE id=?", (route_id,))
        db.execute("UPDATE orders SET status='delivered' WHERE id=?", (route['order_id'],))
        db.commit()
        flash('Delivery completed!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/expert/advise', methods=['GET', 'POST'])
@login_required
@role_required('expert')
def give_advice():
    if request.method == 'POST':
        db = get_db()
        db.execute("INSERT INTO expert_advice (farmer_id, expert_id, crop_id, title, advice) VALUES (?,?,?,?,?)",
                   (request.form['farmer_id'], session['user_id'],
                    int(request.form['crop_id']) if request.form.get('crop_id') else None,
                    request.form['title'], request.form['advice']))
        db.commit()
        flash('Advice published!', 'success')
        return redirect(url_for('dashboard'))
    db = get_db()
    farmers = db.execute("SELECT id, business_name FROM users WHERE role='farmer'").fetchall()
    crops = db.execute("SELECT id, name, variety FROM crops").fetchall()
    return render_template('expert/give_advice.html', farmers=farmers, crops=crops)

@app.route('/gov/verify/<int:user_id>', methods=['POST'])
@login_required
@role_required('gov')
def verify_user(user_id):
    db = get_db()
    db.execute("UPDATE users SET verified=1 WHERE id=?", (user_id,))
    db.commit()
    flash('User verified successfully', 'success')
    return redirect(url_for('dashboard'))

@app.route('/gov/certify/<int:crop_id>', methods=['POST'])
@login_required
@role_required('gov')
def certify_crop(crop_id):
    db = get_db()
    cert = request.form.get('certification', 'AGMARK Certified')
    db.execute("UPDATE crops SET certification=? WHERE id=?", (cert, crop_id))
    db.commit()
    flash('Crop certified!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/profile')
@login_required
def profile():
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (session['user_id'],)).fetchone()
    return render_template('profile.html', user=user)

@app.route('/profile/update', methods=['POST'])
@login_required
def update_profile():
    db = get_db()
    db.execute("UPDATE users SET business_name=?, phone=?, address=? WHERE id=?",
               (request.form['business_name'], request.form['phone'], request.form['address'], session['user_id']))
    db.commit()
    session['business_name'] = request.form['business_name']
    flash('Profile updated!', 'success')
    return redirect(url_for('profile'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5500)
