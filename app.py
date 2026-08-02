import os
import json
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, UserMixin, login_user,
    logout_user, login_required, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-to-something-random")

app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", "mysql+pymysql://root:root@localhost/aura_cafe"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.init_app(app)


# ---------------- MODELS ----------------

class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="employee")
    last_login = db.Column(db.DateTime)
    loyalty_points = db.Column(db.Integer, nullable=False, default=0)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class ContactMessage(db.Model):
    __tablename__ = "contact_messages"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20))
    reason = db.Column(db.String(100))
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pending")
    booking_date = db.Column(db.Date)
    booking_time = db.Column(db.String(20))
    guests = db.Column(db.Integer)


class Bill(db.Model):
    __tablename__ = "bills"

    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(100), nullable=False)
    customer_email = db.Column(db.String(120))
    items = db.Column(db.Text, nullable=False)
    total = db.Column(db.Numeric(10, 2), nullable=False)
    created_by = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    def data(self):
        return json.loads(self.items)


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    item_name = db.Column(db.String(150), nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    table_pref = db.Column(db.String(50))
    status = db.Column(db.String(20), nullable=False, default="placed")
    rating = db.Column(db.Integer)
    review = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    user = db.relationship("User", backref="orders")


class Favorite(db.Model):
    __tablename__ = "favorites"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    item_name = db.Column(db.String(150), nullable=False)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---------------- MENU DATA ----------------

MENU_ITEMS = {
    "Coffee": [
        {"name": "Pour Over — Ethiopia Guji", "price": 280},
        {"name": "Espresso", "price": 140},
        {"name": "Cortado", "price": 190},
        {"name": "Oat Cardamom Latte", "price": 240},
        {"name": "Cold Brew Concentrate", "price": 220},
        {"name": "Affogato", "price": 260},
    ],
    "Tea & Other": [
        {"name": "Assam Breakfast", "price": 150},
        {"name": "Chamomile & Honey", "price": 160},
        {"name": "Ginger Turmeric Tonic", "price": 170},
        {"name": "House Chai", "price": 130},
    ],
    "Breakfast": [
        {"name": "Courtyard Fig Toast", "price": 320},
        {"name": "Smoked Egg Bowl", "price": 380},
        {"name": "Oak Street Porridge", "price": 260},
        {"name": "Herb Omelette", "price": 300},
    ],
    "Pastries": [
        {"name": "Fig & Walnut Loaf", "price": 180},
        {"name": "Cardamom Bun", "price": 150},
        {"name": "Almond Croissant", "price": 190},
        {"name": "Olive Oil Cake", "price": 170},
    ],
}

STATUS_FLOW = ["placed", "preparing", "ready", "served"]


# ---------------- ACCESS CONTROL ----------------

def role_required(role):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated or current_user.role != role:
                flash("You don't have access to that page.")
                return redirect(url_for("home"))
            return f(*args, **kwargs)
        return wrapper
    return decorator


# ---------------- PUBLIC ROUTES ----------------

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/menu")
def menu():
    return render_template("menu.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/gallery")
def gallery():
    return render_template("gallery.html")


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        msg = ContactMessage(
            name=request.form["name"],
            email=request.form["email"],
            phone=request.form.get("phone"),
            reason=request.form.get("reason"),
            message=request.form["message"],
        )
        db.session.add(msg)
        db.session.commit()
        flash("Message sent successfully!")
        return redirect(url_for("contact"))
    return render_template("contact.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        if User.query.filter_by(email=email).first():
            flash("Email already registered.")
            return redirect(url_for("register"))

        user = User(name=name, email=email, role="customer")
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash("Account created! Please log in.")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        login_as = request.form.get("login_as", "customer")

        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            if user.role != login_as:
                flash(f"That account isn't registered as {login_as}. Check the login tab you selected.")
                return render_template("login.html")

            user.last_login = db.func.now()
            db.session.commit()

            login_user(user)
            if user.role == "admin":
                return redirect(url_for("admin_dashboard"))
            elif user.role == "employee":
                return redirect(url_for("employee_dashboard"))
            else:
                return redirect(url_for("user_dashboard"))
        else:
            flash("Invalid email or password.")

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("home"))


# ---------------- ADMIN ----------------

@app.route("/admin")
@login_required
@role_required("admin")
def admin_dashboard():
    employees = User.query.filter_by(role="employee").all()

    status_filter = request.args.get("status")
    query = ContactMessage.query
    if status_filter in ("accepted", "rejected"):
        query = query.filter_by(status=status_filter)
    else:
        query = query.filter(ContactMessage.status.in_(["accepted", "rejected"]))
        status_filter = None

    bookings = query.order_by(ContactMessage.id.desc()).all()
    bills = Bill.query.order_by(Bill.id.desc()).all()

    return render_template(
        "admin_dashboard.html",
        employees=employees, bookings=bookings, bills=bills,
        filter_status=status_filter
    )


@app.route("/admin/employee/add", methods=["POST"])
@login_required
@role_required("admin")
def add_employee():
    name = request.form["name"]
    email = request.form["email"]
    password = request.form["password"]

    if User.query.filter_by(email=email).first():
        flash("Email already registered.")
        return redirect(url_for("admin_dashboard"))

    employee = User(name=name, email=email, role="employee")
    employee.set_password(password)
    db.session.add(employee)
    db.session.commit()
    flash(f"Employee {name} added successfully!")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/employee/remove/<int:emp_id>", methods=["POST"])
@login_required
@role_required("admin")
def remove_employee(emp_id):
    employee = User.query.filter_by(id=emp_id, role="employee").first_or_404()
    db.session.delete(employee)
    db.session.commit()
    flash(f"Employee {employee.name} removed.")
    return redirect(url_for("admin_dashboard"))


# ---------------- EMPLOYEE ----------------

@app.route("/employee")
@login_required
@role_required("employee")
def employee_dashboard():
    bookings = ContactMessage.query.order_by(ContactMessage.id.desc()).all()
    bills = Bill.query.order_by(Bill.id.desc()).limit(10).all()

    # live customer order activity — newest first
    live_orders = (
        Order.query.join(User, Order.user_id == User.id)
        .order_by(Order.created_at.desc())
        .limit(30)
        .all()
    )

    return render_template(
        "employee_dashboard.html",
        bookings=bookings, bills=bills, live_orders=live_orders,
        status_flow=STATUS_FLOW
    )


@app.route("/order/status/<int:order_id>", methods=["POST"])
@login_required
@role_required("employee")
def update_order_status(order_id):
    order = Order.query.get_or_404(order_id)
    current_index = STATUS_FLOW.index(order.status) if order.status in STATUS_FLOW else 0
    if current_index < len(STATUS_FLOW) - 1:
        order.status = STATUS_FLOW[current_index + 1]
        db.session.commit()
        flash(f"Order #{order.id} marked as {order.status}.")
    return redirect(url_for("employee_dashboard"))


@app.route("/booking/accept/<int:booking_id>", methods=["POST"])
@login_required
@role_required("employee")
def accept_booking(booking_id):
    booking = ContactMessage.query.get_or_404(booking_id)
    booking.status = "accepted"
    db.session.commit()
    flash(f"Booking from {booking.name} accepted.")
    return redirect(url_for("employee_dashboard"))


@app.route("/booking/reject/<int:booking_id>", methods=["POST"])
@login_required
@role_required("employee")
def reject_booking(booking_id):
    booking = ContactMessage.query.get_or_404(booking_id)
    booking.status = "rejected"
    db.session.commit()
    flash(f"Booking from {booking.name} rejected.")
    return redirect(url_for("employee_dashboard"))


@app.route("/bill/new", methods=["GET", "POST"])
@login_required
@role_required("employee")
def new_bill():
    if request.method == "POST":
        customer_name = request.form["customer_name"]
        customer_email = request.form.get("customer_email")
        table_no = request.form.get("table_no")

        item_names = request.form.getlist("item_name[]")
        item_qtys = request.form.getlist("item_qty[]")
        item_prices = request.form.getlist("item_price[]")

        items = []
        subtotal = 0
        for name, qty, price in zip(item_names, item_qtys, item_prices):
            if not name.strip():
                continue
            qty = float(qty or 0)
            price = float(price or 0)
            line_total = qty * price
            subtotal += line_total
            items.append({
                "name": name, "qty": qty, "price": price, "line_total": line_total
            })

        if not items:
            flash("Add at least one item to the bill.")
            return redirect(url_for("new_bill"))

        tax = round(subtotal * 0.05, 2)
        total = round(subtotal + tax, 2)

        bill = Bill(
            customer_name=customer_name,
            customer_email=customer_email,
            items=json.dumps({
                "table_no": table_no, "lines": items, "subtotal": subtotal, "tax": tax
            }),
            total=total,
            created_by=current_user.name
        )
        db.session.add(bill)
        db.session.commit()
        flash("Bill generated successfully!")
        return redirect(url_for("view_bill", bill_id=bill.id))

    return render_template("bill_form.html", menu=MENU_ITEMS)


@app.route("/bill/<int:bill_id>")
@login_required
def view_bill(bill_id):
    bill = Bill.query.get_or_404(bill_id)
    return render_template("bill_view.html", bill=bill)


# ---------------- CUSTOMER ----------------

@app.route("/dashboard")
@login_required
@role_required("customer")
def user_dashboard():
    all_orders = (
        Order.query.filter_by(user_id=current_user.id)
        .order_by(Order.created_at.desc())
        .all()
    )
    recent_orders = all_orders[:5]

    usual_order = None
    if all_orders:
        counts = {}
        for o in all_orders:
            counts[o.item_name] = counts.get(o.item_name, 0) + 1
        top_name = max(counts, key=counts.get)
        usual_order = next(o for o in all_orders if o.item_name == top_name)

    now = datetime.now()
    month_spend = sum(
        float(o.price) for o in all_orders
        if o.created_at and o.created_at.month == now.month and o.created_at.year == now.year
    )

    favorites = Favorite.query.filter_by(user_id=current_user.id).all()
    favorite_names = [f.item_name for f in favorites]

    servable_orders = [o for o in all_orders if o.status == "served" and not o.rating]

    return render_template(
        "user_dashboard.html",
        usual_order=usual_order,
        recent_orders=recent_orders,
        all_orders=all_orders,
        menu=MENU_ITEMS,
        month_spend=month_spend,
        favorite_names=favorite_names,
        servable_orders=servable_orders,
    )


@app.route("/dashboard/order", methods=["POST"])
@login_required
@role_required("customer")
def place_order():
    item_name = request.form.get("item_name")
    price = request.form.get("price")
    table_pref = request.form.get("table_pref")

    if not item_name or not price:
        flash("Please choose an item to order.")
        return redirect(url_for("user_dashboard"))

    price = float(price)
    order = Order(
        user_id=current_user.id,
        item_name=item_name,
        price=price,
        table_pref=table_pref,
    )
    db.session.add(order)

    current_user.loyalty_points += int(price // 100)
    db.session.commit()
    flash(f"Order placed: {item_name}")
    return redirect(url_for("user_dashboard"))


@app.route("/dashboard/reorder/<int:order_id>", methods=["POST"])
@login_required
@role_required("customer")
def reorder(order_id):
    original = Order.query.filter_by(id=order_id, user_id=current_user.id).first_or_404()

    new_order = Order(
        user_id=current_user.id,
        item_name=original.item_name,
        price=original.price,
        table_pref=original.table_pref,
    )
    db.session.add(new_order)
    current_user.loyalty_points += int(float(original.price) // 100)
    db.session.commit()
    flash(f"Reordered {original.item_name} — see you soon!")
    return redirect(url_for("user_dashboard"))


@app.route("/dashboard/order/cancel/<int:order_id>", methods=["POST"])
@login_required
@role_required("customer")
def cancel_order(order_id):
    order = Order.query.filter_by(id=order_id, user_id=current_user.id).first_or_404()
    if order.status == "placed":
        db.session.delete(order)
        db.session.commit()
        flash("Order cancelled.")
    else:
        flash("Can't cancel — the kitchen already started on this one.")
    return redirect(url_for("user_dashboard"))


@app.route("/dashboard/order/rate/<int:order_id>", methods=["POST"])
@login_required
@role_required("customer")
def rate_order(order_id):
    order = Order.query.filter_by(id=order_id, user_id=current_user.id).first_or_404()
    order.rating = int(request.form.get("rating", 0))
    order.review = request.form.get("review", "").strip()
    db.session.commit()
    flash("Thanks for the feedback!")
    return redirect(url_for("user_dashboard"))


@app.route("/dashboard/favorite/toggle", methods=["POST"])
@login_required
@role_required("customer")
def toggle_favorite():
    item_name = request.form.get("item_name")
    existing = Favorite.query.filter_by(user_id=current_user.id, item_name=item_name).first()
    if existing:
        db.session.delete(existing)
        flash(f"Removed {item_name} from favorites.")
    else:
        db.session.add(Favorite(user_id=current_user.id, item_name=item_name))
        flash(f"Added {item_name} to favorites.")
    db.session.commit()
    return redirect(url_for("user_dashboard"))


@app.route("/dashboard/booking", methods=["POST"])
@login_required
@role_required("customer")
def dashboard_booking():
    date_str = request.form.get("booking_date")
    booking_date = datetime.strptime(date_str, "%Y-%m-%d").date() if date_str else None

    msg = ContactMessage(
        name=current_user.name,
        email=current_user.email,
        reason="Private event / courtyard booking",
        message=request.form.get("notes", "Table booking from dashboard."),
        booking_date=booking_date,
        booking_time=request.form.get("booking_time"),
        guests=request.form.get("guests", type=int),
    )
    db.session.add(msg)
    db.session.commit()
    flash("Table booking request sent!")
    return redirect(url_for("user_dashboard"))


@app.route("/dashboard/profile", methods=["GET", "POST"])
@login_required
@role_required("customer")
def profile():
    if request.method == "POST":
        current_user.name = request.form.get("name", current_user.name).strip()
        new_password = request.form.get("password", "").strip()
        if new_password:
            current_user.set_password(new_password)
        db.session.commit()
        flash("Profile updated.")
        return redirect(url_for("profile"))

    return render_template("profile.html")


with app.app_context():
    db.create_all()
    if not User.query.filter_by(role="admin").first():
        admin = User(name="Admin", email="admin@auracafe.com", role="admin")
        admin.set_password("changeme123")
        db.session.add(admin)
        db.session.commit()

if __name__ == "__main__":
    app.run(debug=True)