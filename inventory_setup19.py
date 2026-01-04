import os

if not os.path.exists('templates'):
    os.makedirs('templates')

APP_PY = r"""
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from datetime import datetime, timedelta, timezone
from functools import wraps
import uuid

app = Flask(__name__)
app.secret_key = 'unity_arena_ultra_v18_premium'

# --- India Timezone Helper ---
def get_india_time():
    # Fixed offset for India Standard Time (UTC+5:30)
    return datetime.now(timezone(timedelta(hours=5, minutes=30))).replace(tzinfo=None)

# --- Database Connection ---
DB_URL = 'postgresql://neondb_owner:npg_lXSIMtk05eHv@ep-bold-wave-adctsiey-pooler.c-2.us-east-1.aws.neon.tech/neondb?sslmode=require'
app.config['SQLALCHEMY_DATABASE_URI'] = DB_URL
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# --- Models ---
class Product(db.Model):
    __table_args__ = {'schema': 'testunity'}
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    category = db.Column(db.String(50)) 
    buy_price = db.Column(db.Integer, default=0)
    sell_price = db.Column(db.Integer, nullable=False)
    stock = db.Column(db.Integer, default=0)
    low_stock_limit = db.Column(db.Integer, default=5)

class Transaction(db.Model):
    __table_args__ = {'schema': 'testunity'}
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.String(50))
    item_name = db.Column(db.String(100))
    category = db.Column(db.String(50)) 
    qty = db.Column(db.Integer)
    total_sell = db.Column(db.Integer)
    total_cost = db.Column(db.Integer)
    court = db.Column(db.Integer, default=1)
    mobile = db.Column(db.String(20))
    description = db.Column(db.Text) 
    created_by = db.Column(db.String(50))
    status = db.Column(db.String(20), default='Completed')
    timestamp = db.Column(db.DateTime, default=get_india_time) # Uses India Time

class Expense(db.Model):
    __table_args__ = {'schema': 'testunity'}
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100))
    amount = db.Column(db.Integer)
    category = db.Column(db.String(50)) 
    created_by = db.Column(db.String(50))
    timestamp = db.Column(db.DateTime, default=get_india_time) # Uses India Time

class ExternalProfit(db.Model):
    __table_args__ = {'schema': 'testunity'}
    id = db.Column(db.Integer, primary_key=True)
    source = db.Column(db.String(50)) 
    amount = db.Column(db.Integer)
    description = db.Column(db.Text)
    created_by = db.Column(db.String(50))
    timestamp = db.Column(db.DateTime, default=get_india_time) # Uses India Time

with app.app_context():
    db.session.execute(text("CREATE SCHEMA IF NOT EXISTS testunity;"))
    try:
        db.create_all()
        db.session.execute(text("ALTER TABLE testunity.transaction ADD COLUMN IF NOT EXISTS status VARCHAR(20) DEFAULT 'Completed';"))
        db.session.commit()
    except:
        pass

# --- Auth ---
USERS = {'ram': 'unity77', 'ranvir': 'unity77', 'amrendra': 'unity77', 'sandeep': 'unity77', 'arun': 'manager123', 'gulesh': 'manager123'}
OWNERS = ['ram', 'ranvir', 'amrendra', 'sandeep']

def login_required(role_needed=None):
    def wrapper(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if 'user' not in session: return redirect(url_for('login'))
            if role_needed == 'owner' and session.get('role') != 'owner': return "Unauthorized", 403
            return f(*args, **kwargs)
        return decorated
    return wrapper

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        u, p = request.form.get('user').lower(), request.form.get('pass')
        if u in USERS and USERS[u] == p:
            session['user'] = u.capitalize()
            session['role'] = 'owner' if u in OWNERS else 'manager'
            return redirect(url_for('index'))
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/')
@login_required()
def index():
    now_ist = get_india_time()
    prods = Product.query.order_by(Product.name).all()
    # Query filtered by India current date
    today_txns = Transaction.query.filter(db.func.date(Transaction.timestamp) == now_ist.date()).order_by(Transaction.timestamp.desc()).all()
    today_total = sum(t.total_sell for t in today_txns if t.status == 'Completed')
    slots = ["6 AM", "7 AM", "8 AM", "9 AM", "10 AM", "11 AM", "12 PM", "1 PM", "2 PM", "3 PM", "4 PM", "5 PM", "6 PM", "7 PM", "8 PM", "9 PM", "10 PM", "11 PM", "12 AM", "1 AM"]
    return render_template('index.html', products=prods, slots=slots, today_txns=today_txns, today_total=today_total)

@app.route('/submit_order', methods=['POST'])
@login_required()
def submit_order():
    data = request.json
    order_id = str(uuid.uuid4())[:8]
    status = data.get('status', 'Completed')
    for item in data['items']:
        p = Product.query.filter_by(name=item['name']).first()
        cost = int(p.buy_price * item['qty']) if (p and p.category == 'Sale') else 0
        if p and p.category == 'Sale': p.stock -= item['qty']
        txn = Transaction(order_id=order_id, item_name=item['name'], category=item['category'], qty=item['qty'], total_sell=int(item['price'] * item['qty']), total_cost=cost, court=int(item.get('court', 1)), mobile=item.get('mobile', ''), description=item.get('desc', ''), created_by=session['user'], status=status, timestamp=get_india_time())
        db.session.add(txn)
    db.session.commit()
    return jsonify({"success": True})

@app.route('/complete_txn/<int:id>', methods=['POST'])
@login_required()
def complete_txn(id):
    t = Transaction.query.get(id)
    if t:
        t.status = 'Completed'
        db.session.commit()
    return redirect(url_for('index'))

@app.route('/undo_txn/<int:id>', methods=['POST'])
@login_required()
def undo_txn(id):
    t = Transaction.query.get(id)
    if t and t.category == 'Sale':
        p = Product.query.filter_by(name=t.item_name).first()
        if p: p.stock += t.qty
    db.session.delete(t)
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required('owner')
def dashboard():
    now_ist = get_india_time()
    start = request.args.get('start', (now_ist - timedelta(days=7)).strftime('%Y-%m-%d'))
    end = request.args.get('end', now_ist.strftime('%Y-%m-%d'))
    cat_filter = request.args.get('cat', 'All')
    
    t_q = Transaction.query.filter(db.func.date(Transaction.timestamp).between(start, end))
    e_q = Expense.query.filter(db.func.date(Expense.timestamp).between(start, end))
    ext_q = ExternalProfit.query.filter(db.func.date(ExternalProfit.timestamp).between(start, end))

    if cat_filter != 'All':
        if cat_filter in ['Sale', 'Rent', 'Booking']:
            t_q = t_q.filter(Transaction.category == cat_filter)
            e_q = e_q.filter(Expense.category == cat_filter)
            ext_q = ext_q.filter(db.false())
        elif cat_filter == 'Expense':
            t_q, ext_q = t_q.filter(db.false()), ext_q.filter(db.false())
        elif cat_filter == 'External':
            t_q, e_q = t_q.filter(db.false()), e_q.filter(db.false())

    txns, exps, ext = t_q.all(), e_q.all(), ext_q.all()
    rev = sum(t.total_sell for t in txns if t.status == 'Completed') + sum(p.amount for p in ext)
    exp_total = sum(e.amount for e in exps)
    
    chart_data = {}
    for t in txns: 
        if t.status == 'Completed':
            chart_data[t.category] = chart_data.get(t.category, 0) + t.total_sell
    for p in ext: chart_data[p.source] = chart_data.get(p.source, 0) + p.amount
    for e in exps: chart_data[f"Exp: {e.category}"] = chart_data.get(f"Exp: {e.category}", 0) + e.amount

    return render_template('dashboard.html', revenue=rev, expenses_total=exp_total, profit=rev-exp_total, txns=txns, exps=exps, ext=ext, start=start, end=end, cat_filter=cat_filter, chart_data=chart_data)

@app.route('/inventory')
@login_required('owner')
def inventory():
    products = Product.query.order_by(Product.name).all()
    return render_template('inventory.html', products=products)

@app.route('/product/add', methods=['POST'])
@login_required('owner')
def add_product():
    name, qty, buy, sell, cat = request.form['name'], int(request.form['stock']), int(request.form['buy']), int(request.form['sell']), request.form['cat']
    db.session.add(Expense(title=f"Stock Purchase: {name} (x{qty})", amount=buy*qty, category=cat, created_by=session['user']))
    p = Product.query.filter_by(name=name).first()
    if p:
        p.stock += qty; p.buy_price, p.sell_price = buy, sell
    else:
        db.session.add(Product(name=name, category=cat, buy_price=buy, sell_price=sell, stock=qty))
    db.session.commit()
    return redirect(url_for('inventory'))

@app.route('/add_external', methods=['POST'])
@login_required()
def add_external():
    date_val = request.form.get('date')
    ts = datetime.strptime(date_val, '%Y-%m-%d') if date_val else get_india_time()
    db.session.add(ExternalProfit(source=request.form['source'], amount=int(request.form['amount']), description=request.form['desc'], created_by=session['user'], timestamp=ts))
    db.session.commit()
    return redirect(url_for('dashboard'))

@app.route('/add_expense', methods=['POST'])
@login_required()
def add_expense():
    db.session.add(Expense(title=request.form['title'], amount=int(request.form['amount']), category=request.form['cat'], created_by=session['user'], timestamp=get_india_time()))
    db.session.commit()
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
"""

# ... (Rest of HTML strings remain same as the previous response with the 'Pending' feature)
BASE_HTML = r"""
<!DOCTYPE html><html><head>
    <title>Unity Arena ERP</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { background:#f4f7fa; font-family: 'Inter', system-ui, -apple-system, sans-serif; }
        .navbar { background: #111827 !important; padding: 0.8rem 1.5rem; }
        .card { border: none; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); }
        .btn-primary { background: #2563eb; border: none; border-radius: 8px; }
        #loader { position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(255,255,255,0.8); z-index: 9999; display: none; justify-content: center; align-items: center; }
        .spinner { width: 40px; height: 40px; border: 4px solid #f3f3f3; border-top: 4px solid #2563eb; border-radius: 50%; animation: spin 1s linear infinite; }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
        .low-stock { border: 2px solid #ef4444 !important; animation: glow 2s infinite; }
        @keyframes glow { 0%, 100% { box-shadow: 0 0 5px rgba(239, 68, 68, 0.2); } 50% { box-shadow: 0 0 15px rgba(239, 68, 68, 0.5); } }
        .status-pending { background: #fffbeb; color: #92400e; border: 1px solid #fef3c7; }
    </style>
</head>
<body>
    <div id="loader"><div class="spinner"></div></div>
    <nav class="navbar navbar-expand-lg navbar-dark shadow mb-4">
        <a class="navbar-brand fw-bold" href="/">🏸 UNITY ARENA</a>
        <div class="ms-auto d-flex align-items-center gap-2">
            {% if session['role'] == 'owner' %}
            <a href="/dashboard" class="btn btn-sm btn-outline-light">Analytics</a>
            <a href="/inventory" class="btn btn-sm btn-outline-light">Stock</a>
            {% endif %}
            <a href="/" class="btn btn-sm btn-primary">POS</a>
            <a href="/logout" class="btn btn-sm btn-danger">Logout</a>
        </div>
    </nav>
    <div class="container-fluid px-4">{% block content %}{% endblock %}</div>
    <script>
        function showLoader() { document.getElementById('loader').style.display = 'flex'; }
        window.addEventListener('beforeunload', showLoader);
        document.querySelectorAll('form').forEach(f => f.addEventListener('submit', function(e) { if(!f.classList.contains('no-loader')) showLoader(); }));
    </script>
    {% block scripts %}{% endblock %}
</body></html>
"""

INDEX_HTML = r"""
{% extends "base.html" %}
{% block content %}
<div class="row g-4">
    <div class="col-md-8">
        <div class="row g-3 mb-4">
            {% for p in products %}
            <div class="col-md-3">
                <div class="card p-3 text-center cursor-pointer h-100 position-relative {% if p.stock <= p.low_stock_limit %}low-stock{% endif %}" onclick="addToCart('{{p.name}}', {{p.sell_price}}, '{{p.category}}')">
                    {% if p.stock <= p.low_stock_limit %}<span class="position-absolute top-0 start-50 translate-middle badge rounded-pill bg-danger" style="font-size:0.6rem">LOW</span>{% endif %}
                    <div class="fw-bold small">{{p.name}}</div>
                    <div class="text-primary fw-bold h5">₹{{p.sell_price}}</div>
                    <small class="text-muted">In Stock: {{p.stock}}</small>
                </div>
            </div>
            {% endfor %}
        </div>

        <div class="card p-4 mb-4">
            <h6 class="fw-bold text-primary mb-3">📅 New Court Booking</h6>
            <div class="row g-2">
                <div class="col-md-4"><input type="text" id="b_name" class="form-control" placeholder="Player Name*"></div>
                <div class="col-md-4"><input type="text" id="b_mobile" class="form-control" placeholder="Mobile Number"></div>
                <div class="col-md-2"><select id="b_court" class="form-select"><option value="1">C1</option><option value="2">C2</option><option value="3">C3</option><option value="4">C4</option></select></div>
                <div class="col-md-2"><input type="date" id="b_date" class="form-control" onchange="calcPrice()"></div>
                <div class="col-md-4"><select id="b_slot" class="form-select" onchange="calcPrice()">{% for s in slots %}<option>{{s}}</option>{% endfor %}</select></div>
                <div class="col-md-3"><div class="input-group"><span class="input-group-text">₹</span><input type="number" id="b_price" class="form-control fw-bold" value="279"></div></div>
                <div class="col-md-5"><input type="text" id="b_desc" class="form-control" placeholder="Booking Description"></div>
                <button class="btn btn-primary w-100 mt-2 fw-bold py-2" onclick="addBooking()">Add Booking to Cart</button>
            </div>
        </div>

        <div class="card p-0 overflow-hidden">
            <div class="p-3 bg-white border-bottom d-flex justify-content-between align-items-center">
                <h6 class="mb-0 fw-bold">Daily Ledger</h6>
                <div class="text-success fw-bold">Daily Revenue: ₹{{today_total}}</div>
            </div>
            <div class="table-responsive">
                <table class="table table-sm table-hover mb-0">
                    <thead class="table-light small"><tr><th>Time</th><th>Item</th><th>Court</th><th>Price</th><th>Status</th><th>Action</th></tr></thead>
                    <tbody>{% for t in today_txns %}
                    <tr class="{% if t.status == 'Pending' %}status-pending{% endif %}">
                        <td class="small">{{t.timestamp.strftime('%H:%M')}}</td>
                        <td><b>{{t.item_name}}</b></td>
                        <td>C{{t.court}}</td>
                        <td>₹{{t.total_sell}}</td>
                        <td>
                            {% if t.status == 'Pending' %}
                            <span class="badge bg-warning text-dark">Pending</span>
                            {% else %}
                            <span class="badge bg-success">Paid</span>
                            {% endif %}
                        </td>
                        <td class="d-flex gap-2">
                            {% if t.status == 'Pending' %}
                            <form action="/complete_txn/{{t.id}}" method="POST" class="no-loader"><button class="btn btn-link text-success p-0 small fw-bold">Mark Paid</button></form>
                            {% endif %}
                            <form action="/undo_txn/{{t.id}}" method="POST" class="no-loader"><button class="btn btn-link text-danger p-0 small">Undo</button></form>
                        </td>
                    </tr>{% endfor %}</tbody>
                </table>
            </div>
        </div>
    </div>

    <div class="col-md-4">
        <div class="card p-4 shadow-lg sticky-top" style="top:20px; border-top: 5px solid #2563eb;">
            <h5 class="fw-bold mb-4">Shopping Cart</h5>
            <div id="cart-list" style="min-height: 250px;"></div>
            <div class="d-flex justify-content-between h3 fw-bold border-top pt-3 mt-3"><span>Total</span><span>₹<span id="cart-total">0</span></span></div>
            
            <div class="row g-2 mt-3">
                <div class="col-6"><button class="btn btn-success w-100 py-3 fw-bold" onclick="checkout('Completed')">Checkout (Paid)</button></div>
                <div class="col-6"><button class="btn btn-warning w-100 py-3 fw-bold" onclick="checkout('Pending')">Mark Pending</button></div>
            </div>
        </div>
    </div>
</div>
{% endblock %}
{% block scripts %}
<script>
let cart = [];

function calcPrice(){
    const dateInput = document.getElementById('b_date').value;
    const slot = document.getElementById('b_slot').value;
    const d = dateInput ? new Date(dateInput) : new Date();
    const day = d.getDay(); 
    const isPM = slot.includes("PM");
    const hr = parseInt(slot);
    let price = 279;
    if(day >= 1 && day <= 4 && isPM && hr >= 5 && hr < 12) price = 333;
    if((day == 5 && isPM && hr >= 5 && hr < 12) || day == 0 || day == 6) price = 379;
    document.getElementById('b_price').value = price;
}

// Set default input date to today based on LOCAL machine time (browser)
document.getElementById('b_date').valueAsDate = new Date();
calcPrice();

function addToCart(n, p, c){
    let ex = cart.find(i=>i.name===n);
    if(ex) ex.qty++; else cart.push({name:n, price:p, category:c, qty:1});
    render();
}

function removeFromCart(i){ cart.splice(i, 1); render(); }

function addBooking(){ 
    let n = document.getElementById('b_name').value;
    if(!n) return alert("Player Name is Required");
    cart.push({
        name: `B: ${n}`, 
        price: parseInt(document.getElementById('b_price').value), 
        category: 'Booking', 
        qty: 1, 
        court: document.getElementById('b_court').value, 
        mobile: document.getElementById('b_mobile').value, 
        desc: document.getElementById('b_desc').value
    });
    render();
}

function render(){
    let h='', t=0;
    cart.forEach((it, i)=>{
        t += it.price * it.qty;
        h += `<div class="d-flex justify-content-between align-items-center mb-2 p-2 bg-light rounded shadow-sm">
                <div class="small"><b>${it.name}</b><br>₹${it.price} x ${it.qty}</div>
                <button class="btn btn-sm btn-outline-danger border-0" onclick="removeFromCart(${i})">✕</button>
              </div>`;
    });
    document.getElementById('cart-list').innerHTML = h || '<div class="text-center py-5 text-muted small">Cart is empty</div>';
    document.getElementById('cart-total').innerText = t;
}

function checkout(status){
    if(!cart.length) return;
    showLoader();
    fetch('/submit_order',{
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body:JSON.stringify({items:cart, status: status})
    }).then(()=>location.reload());
}
</script>
{% endblock %}
"""

DASHBOARD_HTML = r"""
{% extends "base.html" %}
{% block content %}
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<div class="row mb-4 align-items-center">
    <div class="col-md-4"><h3>Business Analytics</h3></div>
    <div class="col-md-8 text-end">
        <form class="d-flex gap-2 justify-content-end align-items-center no-loader" id="filterForm">
            <span class="small fw-bold text-muted">Auto-Filter:</span>
            <select name="cat" class="form-select form-select-sm w-auto shadow-sm" onchange="this.form.submit()">
                <option value="All" {% if cat_filter == 'All' %}selected{% endif %}>All Records</option>
                <option value="Booking" {% if cat_filter == 'Booking' %}selected{% endif %}>Bookings</option>
                <option value="Sale" {% if cat_filter == 'Sale' %}selected{% endif %}>Sales</option>
                <option value="Rent" {% if cat_filter == 'Rent' %}selected{% endif %}>Rents</option>
                <option value="Expense" {% if cat_filter == 'Expense' %}selected{% endif %}>Business Expenses</option>
                <option value="External" {% if cat_filter == 'External' %}selected{% endif %}>External Partners</option>
            </select>
            <input type="date" name="start" value="{{start}}" class="form-control form-control-sm w-auto shadow-sm" onchange="this.form.submit()">
            <input type="date" name="end" value="{{end}}" class="form-control form-control-sm w-auto shadow-sm" onchange="this.form.submit()">
        </form>
    </div>
</div>

<div class="row g-3 mb-5 text-center">
    <div class="col-md-4"><div class="card p-3 border-start border-5 border-primary"><h6>Revenue (Paid)</h6><h2 class="text-primary fw-bold">₹{{revenue}}</h2></div></div>
    <div class="col-md-4"><div class="card p-3 border-start border-5 border-danger"><h6>Expenses</h6><h2 class="text-danger fw-bold">₹{{expenses_total}}</h2></div></div>
    <div class="col-md-4"><div class="card p-3 border-start border-5 border-success"><h6>Net Profit</h6><h2 class="text-success fw-bold">₹{{profit}}</h2></div></div>
</div>

<div class="row g-4">
    <div class="col-md-4">
        <div class="card p-4 mb-4"><h6>Category Split</h6><canvas id="revChart"></canvas></div>
        
        <div class="card p-4 mb-4">
            <h6 class="fw-bold mb-3 text-danger">Log Business Expense</h6>
            <form action="/add_expense" method="POST">
                <input name="title" class="form-control mb-2" placeholder="Detail (Electricity, Salary)" required>
                <input name="amount" type="number" class="form-control mb-2" placeholder="Amount" required>
                <select name="cat" class="form-select mb-2"><option>Electricity</option><option>Salary</option><option>Misc</option></select>
                <button class="btn btn-danger btn-sm w-100 fw-bold">Add Expense</button>
            </form>
        </div>

        <div class="card p-4">
            <h6 class="fw-bold mb-3 text-success">Log External Partner Income</h6>
            <form action="/add_external" method="POST">
                <select name="source" class="form-select mb-2"><option>Playo</option><option>Khelomore</option><option>Other</option></select>
                <input name="amount" type="number" class="form-control mb-2" placeholder="Amount" required>
                <input name="date" type="date" class="form-control mb-2">
                <button class="btn btn-success btn-sm w-100 fw-bold">Add Partner Income</button>
            </form>
        </div>
    </div>
    
    <div class="col-md-8">
        <div class="card p-0 shadow-sm overflow-hidden">
            <div class="p-3 bg-white border-bottom fw-bold">Unified Transaction Ledger</div>
            <div class="table-responsive" style="max-height: 500px;">
                <table class="table table-hover mb-0">
                    <thead class="table-light small"><tr><th>Date</th><th>Category</th><th>Details</th><th>Status</th><th>Income</th><th>Expense</th></tr></thead>
                    <tbody class="small">
                        {% for t in txns %}<tr><td>{{t.timestamp.strftime('%d %b')}}</td><td>{{t.category}}</td><td>{{t.item_name}}</td><td>{{t.status}}</td><td class="text-success">₹{{t.total_sell}}</td><td>-</td></tr>{% endfor %}
                        {% for p in ext %}<tr><td>{{p.timestamp.strftime('%d %b')}}</td><td>External</td><td>{{p.source}}</td><td>Paid</td><td class="text-success">₹{{p.amount}}</td><td>-</td></tr>{% endfor %}
                        {% for e in exps %}<tr><td>{{e.timestamp.strftime('%d %b')}}</td><td>Expense</td><td>{{e.title}}</td><td>-</td><td>-</td><td class="text-danger">₹{{e.amount}}</td></tr>{% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </div>
</div>

<script>
new Chart(document.getElementById('revChart'), { 
    type:'doughnut', 
    data:{ 
        labels:Object.keys({{chart_data|tojson}}), 
        datasets:[{
            data:Object.values({{chart_data|tojson}}), 
            backgroundColor:['#2563eb','#10b981','#f59e0b','#ef4444','#8b5cf6']
        }] 
    },
    options: { plugins: { legend: { position: 'bottom' } } }
});
</script>
{% endblock %}
"""

INVENTORY_HTML = r"""
{% extends "base.html" %}
{% block content %}
<div class="card p-4 mb-4">
    <h4 class="fw-bold mb-4">Inventory Management</h4>
    <form action="/product/add" method="POST" class="row g-2 p-3 bg-light rounded">
        <div class="col-md-3"><input name="name" class="form-control" placeholder="Item Name" required></div>
        <div class="col-md-2"><select name="cat" class="form-select"><option>Sale</option><option>Rent</option></select></div>
        <div class="col-md-2"><input type="number" name="buy" class="form-control" placeholder="Unit Cost" required></div>
        <div class="col-md-2"><input type="number" name="sell" class="form-control" placeholder="Sell Price" required></div>
        <div class="col-md-2"><input type="number" name="stock" class="form-control" placeholder="Qty" required></div>
        <div class="col-md-1"><button class="btn btn-primary w-100">Add</button></div>
    </form>
</div>
<div class="card p-0 shadow-sm overflow-hidden">
    <table class="table table-hover align-middle mb-0">
        <thead class="table-light"><tr><th>Product</th><th>Type</th><th>Cost</th><th>Price</th><th>Stock Status</th></tr></thead>
        <tbody>
            {% for p in products %}
            <tr>
                <td><b>{{p.name}}</b></td>
                <td><span class="badge {% if p.category=='Sale' %}bg-info{% else %}bg-warning text-dark{% endif %}">{{p.category}}</span></td>
                <td>₹{{p.buy_price}}</td><td>₹{{p.sell_price}}</td>
                <td>
                    {% if p.stock <= p.low_stock_limit %}<span class="text-danger fw-bold">LOW: {{p.stock}}</span>
                    {% else %}<span class="text-success">{{p.stock}}</span>{% endif %}
                </td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</div>
{% endblock %}
"""

LOGIN_HTML = r"""
<!DOCTYPE html><html><head><title>Login</title><link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet"></head>
<body class="bg-dark d-flex align-items-center" style="height:100vh">
<form method="POST" class="card p-5 m-auto shadow-lg" style="width:400px; border-radius: 20px;">
    <h2 class="text-center fw-bold text-primary mb-4">UNITY ARENA</h2>
    <div class="mb-3"><label class="small fw-bold">Admin Username</label><input name="user" class="form-control form-control-lg" required></div>
    <div class="mb-3"><label class="small fw-bold">Password</label><input name="pass" type="password" class="form-control form-control-lg" required></div>
    <button class="btn btn-primary btn-lg w-100 fw-bold">LOGIN</button>
</form></body></html>
"""

with open('app.py', 'w', encoding='utf-8') as f: f.write(APP_PY)
with open('templates/base.html', 'w', encoding='utf-8') as f: f.write(BASE_HTML)
with open('templates/login.html', 'w', encoding='utf-8') as f: f.write(LOGIN_HTML)
with open('templates/index.html', 'w', encoding='utf-8') as f: f.write(INDEX_HTML)
with open('templates/dashboard.html', 'w', encoding='utf-8') as f: f.write(DASHBOARD_HTML)
with open('templates/inventory.html', 'w', encoding='utf-8') as f: f.write(INVENTORY_HTML)

print("✅ SUCCESS: Unity ERP v18 with India Timezone (IST) fix applied.")