import os
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from functools import wraps

import boto3
from botocore.exceptions import ClientError
from dotenv import load_dotenv
from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
# ---------------- AWS CONNECTION ----------------
REGION = os.environ.get("AWS_REGION", "eu-north-1")

dynamodb = boto3.resource('dynamodb', region_name=REGION)
sns = boto3.client('sns', region_name=REGION)

users_table = dynamodb.Table('FurnishFusion_Users')
data_table = dynamodb.Table('FurnishFusion_Orders')

SNS_TOPIC_ARN = "arn:aws:sns:eu-north-1:095198404460:furniturebooking"
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "furnishfusion-dev-secret-key")
AWS_REGION = os.environ.get("AWS_REGION", "eu-north-1")
SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN", "arn:aws:sns:eu-north-1:095198404460:furniturebooking")
AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN", "")

# DynamoDB Table Names
USERS_TABLE = os.environ.get("DYNAMODB_USERS_TABLE", "FurnishFusion_Users")
PRODUCTS_TABLE = os.environ.get("DYNAMODB_PRODUCTS_TABLE", "FurnishFusion_Products")
ORDERS_TABLE = os.environ.get("DYNAMODB_ORDERS_TABLE", "FurnishFusion_Orders")

# Initialize AWS Clients using Boto3 (uses IAM Role on EC2 or env credentials locally)
dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
sns_client = boto3.client("sns", region_name=AWS_REGION)

users_table = dynamodb.Table(USERS_TABLE)
products_table = dynamodb.Table(PRODUCTS_TABLE)
orders_table = dynamodb.Table(ORDERS_TABLE)

# Sample seed catalog for initial setup or local fallback
SEED_PRODUCTS = [
    {
        "product_id": "prod-101",
        "name": "Nordic Oak Lounge Chair",
        "category": "Living Room",
        "price": Decimal("349.00"),
        "stock": 14,
        "material": "Solid White Oak & Bouclé",
        "image_url": "https://images.unsplash.com/photo-1598300042247-d088f8ab3a91?auto=format&fit=crop&w=800&q=80",
        "description": "Handcrafted Scandinavian lounge chair with ergonomic curves and plush bouclé upholstery.",
    },
    {
        "product_id": "prod-102",
        "name": "Milano Velvet 3-Seater Sofa",
        "category": "Living Room",
        "price": Decimal("1199.00"),
        "stock": 6,
        "material": "Italian Velvet & Brass",
        "image_url": "https://images.unsplash.com/photo-1555041469-a586c61ea9bc?auto=format&fit=crop&w=800&q=80",
        "description": "Deep-seated modern sofa wrapped in stain-resistant emerald velvet with brushed brass legs.",
    },
    {
        "product_id": "prod-103",
        "name": "Kyoto Walnut Dining Table",
        "category": "Dining",
        "price": Decimal("899.00"),
        "stock": 8,
        "material": "American Black Walnut",
        "image_url": "https://images.unsplash.com/photo-1617806118233-18e1de247200?auto=format&fit=crop&w=800&q=80",
        "description": "Minimalist 6-seater dining table featuring beveled edges and mortise-and-tenon joinery.",
    },
    {
        "product_id": "prod-104",
        "name": "Aura Floating Bed Frame",
        "category": "Bedroom",
        "price": Decimal("1049.00"),
        "stock": 5,
        "material": "Smoked Ash & Linen",
        "image_url": "https://images.unsplash.com/photo-1505693416388-ac5ce068fe85?auto=format&fit=crop&w=800&q=80",
        "description": "Low-profile platform bed with recessed legs and an upholstered linen headboard.",
    },
    {
        "product_id": "prod-105",
        "name": "Studio Ergonomic Task Desk",
        "category": "Office",
        "price": Decimal("529.00"),
        "stock": 12,
        "material": "Bamboo & Powder-Coated Steel",
        "image_url": "https://images.unsplash.com/photo-1518455027359-f3f8164ba6bd?auto=format&fit=crop&w=800&q=80",
        "description": "Spacious home-office desk with integrated cable management tray and matte steel frame.",
    },
    {
        "product_id": "prod-106",
        "name": "Solstice Rattan Pendant Lamp",
        "category": "Lighting",
        "price": Decimal("189.00"),
        "stock": 20,
        "material": "Woven Natural Rattan",
        "image_url": "https://images.unsplash.com/photo-1513506003901-1e6a229e2d15?auto=format&fit=crop&w=800&q=80",
        "description": "Warm ambient pendant light hand-woven by artisans to cast soft geometric shadows.",
    },
]


def login_required(f):
    """Decorator to require an authenticated user session."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_email" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def get_cart_count():
    cart = session.get("cart", {})
    return sum(item["quantity"] for item in cart.values())


def send_sns_notification(subject, message):
    """Publish order or system notification to Amazon SNS."""
    if not SNS_TOPIC_ARN:
        return False, "SNS_TOPIC_ARN not configured"
    try:
        sns_client.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject=subject[:100],
            Message=message,
        )
        return True, "Notification sent"
    except ClientError as exc:
        app.logger.error("SNS publish failed: %s", exc)
        return False, str(exc)


@app.context_processor
def inject_globals():
    return {
        "cart_count": get_cart_count(),
        "current_user": session.get("user_name"),
        "current_email": session.get("user_email"),
    }


@app.route("/health")
def health():
    """Health check endpoint for AWS Elastic Load Balancer (ELB)."""
    return jsonify({"status": "healthy", "service": "FurnishFusion"}), 200


@app.route("/")
def index():
    category = request.args.get("category", "All")
    search = request.args.get("search", "").strip().lower()
    max_price = request.args.get("max_price", "")

    products = []
    db_connected = True
    try:
        response = products_table.scan()
        products = response.get("Items", [])
        if not products:
            products = SEED_PRODUCTS
    except ClientError as exc:
        app.logger.warning("DynamoDB scan failed, using seed catalog: %s", exc)
        db_connected = False
        products = SEED_PRODUCTS

    # Apply filters
    filtered = []
    for item in products:
        if category != "All" and item.get("category") != category:
            continue
        if search and search not in item.get("name", "").lower() and search not in item.get("description", "").lower():
            continue
        if max_price:
            try:
                if float(item.get("price", 0)) > float(max_price):
                    continue
            except ValueError:
                pass
        filtered.append(item)

    categories = ["All", "Living Room", "Dining", "Bedroom", "Office", "Lighting"]
    return render_template(
        "index.html",
        products=filtered,
        categories=categories,
        selected_category=category,
        search_query=search,
        max_price=max_price,
        db_connected=db_connected,
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        action = request.form.get("action", "login")
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        name = request.form.get("name", "").strip()

        if not email or not password:
            flash("Email and password are required.", "danger")
            return redirect(url_for("login"))

        if action == "register":
            if not name:
                flash("Full name is required for registration.", "danger")
                return redirect(url_for("login"))
            try:
                existing = users_table.get_item(Key={"email": email})
                if "Item" in existing:
                    flash("An account with this email already exists.", "warning")
                    return redirect(url_for("login"))

                users_table.put_item(
                    Item={
                        "email": email,
                        "name": name,
                        "password_hash": generate_password_hash(password),
                        "created_at": datetime.now(timezone.utc).isoformat(),
                    }
                )
                session["user_email"] = email
                session["user_name"] = name
                flash(f"Welcome to FurnishFusion, {name}!", "success")
                return redirect(url_for("index"))
            except ClientError as exc:
                flash(f"AWS DynamoDB error: {exc.response['Error']['Message']}", "danger")
                return redirect(url_for("login"))

        # Login flow
        try:
            resp = users_table.get_item(Key={"email": email})
            user = resp.get("Item")
            if user and check_password_hash(user["password_hash"], password):
                session["user_email"] = user["email"]
                session["user_name"] = user["name"]
                flash(f"Welcome back, {user['name']}!", "success")
                return redirect(url_for("index"))
            flash("Invalid email or password.", "danger")
        except ClientError as exc:
            flash(f"AWS DynamoDB error: {exc.response['Error']['Message']}", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


@app.route("/cart")
def cart():
    cart_items = session.get("cart", {})
    total = sum(float(item["price"]) * item["quantity"] for item in cart_items.values())
    return render_template("cart.html", cart_items=cart_items, total=total)


@app.route("/cart/add/<product_id>", methods=["POST"])
def add_to_cart(product_id):
    name = request.form.get("name", "Furniture Item")
    price = float(request.form.get("price", 0))
    image_url = request.form.get("image_url", "")

    cart_items = session.get("cart", {})
    if product_id in cart_items:
        cart_items[product_id]["quantity"] += 1
    else:
        cart_items[product_id] = {
            "product_id": product_id,
            "name": name,
            "price": price,
            "image_url": image_url,
            "quantity": 1,
        }
    session["cart"] = cart_items
    session.modified = True
    flash(f"Added {name} to your cart.", "success")
    return redirect(request.referrer or url_for("index"))


@app.route("/cart/update/<product_id>", methods=["POST"])
def update_cart(product_id):
    cart_items = session.get("cart", {})
    action = request.form.get("action")
    if product_id in cart_items:
        if action == "increase":
            cart_items[product_id]["quantity"] += 1
        elif action == "decrease":
            cart_items[product_id]["quantity"] -= 1
            if cart_items[product_id]["quantity"] <= 0:
                del cart_items[product_id]
        elif action == "remove":
            del cart_items[product_id]
    session["cart"] = cart_items
    session.modified = True
    return redirect(url_for("cart"))


@app.route("/checkout", methods=["POST"])
@login_required
def checkout():
    cart_items = session.get("cart", {})
    if not cart_items:
        flash("Your cart is empty.", "warning")
        return redirect(url_for("index"))

    shipping_address = request.form.get("address", "").strip()
    if not shipping_address:
        flash("Please provide a shipping address.", "danger")
        return redirect(url_for("cart"))

    order_id = f"FF-{uuid.uuid4().hex[:8].upper()}"
    total = sum(Decimal(str(item["price"])) * item["quantity"] for item in cart_items.values())
    items_list = [
        {
            "product_id": v["product_id"],
            "name": v["name"],
            "price": Decimal(str(v["price"])),
            "quantity": v["quantity"],
        }
        for v in cart_items.values()
    ]

    order_record = {
        "order_id": order_id,
        "user_email": session["user_email"],
        "user_name": session.get("user_name", "Customer"),
        "items": items_list,
        "total_amount": total,
        "shipping_address": shipping_address,
        "status": "Confirmed",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        orders_table.put_item(Item=order_record)
    except ClientError as exc:
        flash(f"Failed to save order to DynamoDB: {exc.response['Error']['Message']}", "danger")
        return redirect(url_for("cart"))

    # Send SNS notification
    sns_message = (
        f"FurnishFusion Order Confirmation\n"
        f"Order ID: {order_id}\n"
        f"Customer: {session.get('user_name')} ({session['user_email']})\n"
        f"Total: ${total:.2f}\n"
        f"Shipping Address: {shipping_address}\n"
    )
    send_sns_notification(f"FurnishFusion Order Confirmed: {order_id}", sns_message)

    session["cart"] = {}
    session.modified = True
    flash(f"Order {order_id} confirmed! A notification has been dispatched.", "success")
    return redirect(url_for("orders"))


@app.route("/orders")
@login_required
def orders():
    user_orders = []
    try:
        resp = orders_table.scan(
            FilterExpression="user_email = :email",
            ExpressionAttributeValues={":email": session["user_email"]},
        )
        user_orders = sorted(
            resp.get("Items", []),
            key=lambda x: x.get("created_at", ""),
            reverse=True,
        )
    except ClientError as exc:
        flash(f"Could not load orders: {exc.response['Error']['Message']}", "warning")
    return render_template("orders.html", orders=user_orders)


@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add_product":
            product_id = f"prod-{uuid.uuid4().hex[:6]}"
            try:
                products_table.put_item(
                    Item={
                        "product_id": product_id,
                        "name": request.form.get("name", "").strip(),
                        "category": request.form.get("category", "Living Room"),
                        "price": Decimal(request.form.get("price", "0")),
                        "stock": int(request.form.get("stock", "1")),
                        "material": request.form.get("material", "").strip(),
                        "image_url": request.form.get("image_url", "").strip()
                        or "https://images.unsplash.com/photo-1586023492125-27b2c045efd7?auto=format&fit=crop&w=800&q=80",
                        "description": request.form.get("description", "").strip(),
                    }
                )
                flash("Product added to DynamoDB catalog!", "success")
            except (ClientError, ValueError) as exc:
                flash(f"Error adding product: {exc}", "danger")
        elif action == "delete_product":
            pid = request.form.get("product_id")
            try:
                products_table.delete_item(Key={"product_id": pid})
                flash("Product removed from catalog.", "info")
            except ClientError as exc:
                flash(f"Error deleting product: {exc.response['Error']['Message']}", "danger")
        return redirect(url_for("admin"))

    products = []
    try:
        products = products_table.scan().get("Items", [])
    except ClientError:
        products = SEED_PRODUCTS
    return render_template("admin.html", products=products)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
