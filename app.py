from flask import Flask, render_template, request, redirect, session
from models import db, Violation
import qrcode
import os

app = Flask(__name__)
app.secret_key = "secret123"

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///violations.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    db.create_all()


# 🔐 LOGIN
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.form.get('username') == "admin" and request.form.get('password') == "1234":
            session['user'] = "admin"
            return redirect('/')
    return render_template('login.html')


# 🚪 LOGOUT
@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect('/login')


# 📊 DASHBOARD
@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/login')

    total = Violation.query.count()
    paid = Violation.query.filter_by(status="Paid").count()
    unpaid = Violation.query.filter_by(status="Unpaid").count()

    # 💰 TOTAL FINE CALCULATION
    total_fine = sum([v.fine for v in Violation.query.all()])

    return render_template(
        'dashboard.html',
        total=total,
        paid=paid,
        unpaid=unpaid,
        total_fine=total_fine
    )


# ➕ ADD
@app.route('/', methods=['GET', 'POST'])
def add():
    if 'user' not in session:
        return redirect('/login')

    if request.method == 'POST':
        new = Violation(
            vehicle_number=request.form.get('vehicle'),
            violation_type=request.form.get('type'),
            location=request.form.get('location'),
            date=request.form.get('date'),
            fine=int(request.form.get('fine'))   # ⚠️ ensure integer
        )

        db.session.add(new)
        db.session.commit()

        os.makedirs("static/qr_codes", exist_ok=True)

        url = f"http://127.0.0.1:5000/status/{new.id}"
        img = qrcode.make(url)
        img.save(f"static/qr_codes/{new.id}.png")

        return redirect('/view')

    return render_template('add.html')


# 🔍 VIEW + SEARCH
@app.route('/view', methods=['GET', 'POST'])
def view():
    if 'user' not in session:
        return redirect('/login')

    if request.method == 'POST':
        search = request.form.get('search')
        data = Violation.query.filter_by(vehicle_number=search).all()
    else:
        data = Violation.query.all()

    return render_template('view.html', data=data)


# 🔄 PAY
@app.route('/pay/<int:id>')
def pay(id):
    if 'user' not in session:
        return redirect('/login')

    record = Violation.query.get(id)
    if record:
        record.status = "Paid"
        db.session.commit()

    return redirect('/view')


# 🔳 STATUS
@app.route('/status/<int:id>')
def status(id):
    record = Violation.query.get(id)
    return render_template('status.html', record=record)


if __name__ == '__main__':
    app.run(debug=True)