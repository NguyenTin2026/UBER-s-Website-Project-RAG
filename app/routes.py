import re
from flask import Blueprint, abort, current_app, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from openai import OpenAI
from . import db
from .models import Order, User
from .rag import default_knowledge_pdf_path, retrieve_context

main_bp = Blueprint("main", __name__)

RESTAURANTS = [
    {
        "id": 1,
        "name": "Green Bowl",
        "category": "Healthy",
        "rating": 4.8,
        "eta": "18-28 min",
        "base_price": 12.99,
        "delivery_fee": 2.49,
        "service_fee": 1.89,
        "image": "de4431c471be82d405606d33265d507a.jpg",
        "tag": "Top rated",
        "description": "Protein bowls, fresh greens, avocado, spicy sesame dressing.",
        "items": [
            {"name": "Salmon Power Bowl", "price": 15.99, "image": "b0ce2104-92f8-4063-b8fd-f50674149c84.jpg"},
            {"name": "Chicken Harvest Bowl", "price": 14.49, "image": "Greek-Chicken-Harvest-Bowl-with-Cranberries-Feta-1-768x512.png"},
            {"name": "Avocado Greens", "price": 12.99, "image": "avocado-dish.jpg"},
        ],
    },
    {
        "id": 2,
        "name": "Urban Pizza",
        "category": "Italian",
        "rating": 4.7,
        "eta": "20-30 min",
        "base_price": 14.50,
        "delivery_fee": 2.99,
        "service_fee": 2.20,
        "image": "593120963_122276151338202157_4832501900595509347_n.jpg",
        "tag": "Fan favorite",
        "description": "Brick-oven pizza, garlic knots, truffle fries and creamy dips.",
        "items": [
            {"name": "Truffle Pepperoni Pizza", "price": 18.99, "image": "12_2.jpg"},
            {"name": "Margherita Pizza", "price": 16.50, "image": "Margherita-Pizza.webp"},
            {"name": "Garlic Knots", "price": 6.99, "image": "garlic-knots-2.jpg"},
        ],
    },
    {
        "id": 3,
        "name": "Sushi Wave",
        "category": "Japanese",
        "rating": 4.9,
        "eta": "22-35 min",
        "base_price": 16.75,
        "delivery_fee": 3.25,
        "service_fee": 2.45,
        "image": "Sushi-Wave-Eat-Local-noosa-04.webp",
        "tag": "Premium",
        "description": "Premium rolls, sashimi sets, warm rice bowls and miso soup.",
        "items": [
            {"name": "Dragon Roll", "price": 17.99, "image": "l-intro-1621019231.jpg"},
            {"name": "Salmon Sashimi Set", "price": 19.99, "image": "close-up-top-view-of-ingredients-sashimi-set-salmon-tuna-japanese-food-ai-generated-photo.jpg"},
            {"name": "Teriyaki Rice Bowl", "price": 13.99, "image": "3TERIYAKI-CHICKEN-RICE-BOWL-819x1024.webp"},
        ],
    },
]

FAQS = [
    ("Why is ClearEats different?", "We surface fee transparency earlier, expose delivery mode clearly, and keep support accessible."),
    ("Can I use Fair Wage mode?", "This demo focuses on fee transparency, clear tipping, and delivery mode selection."),
    ("Does the chatbox support files?", "Yes for local browser-side attachments and previews. The backend does not parse attachments automatically."),
    ("Can I use screen share?", "Yes, in supported browsers with permission. You can also capture a screenshot from the shared screen preview."),
]

def restaurant_by_id(rid: int):
    return next((r for r in RESTAURANTS if r["id"] == rid), None)

def calc_totals(subtotal: float, delivery_fee: float, service_fee: float, tip: float):
    tax = round((subtotal + delivery_fee + service_fee) * 0.07, 2)
    total = round(subtotal + delivery_fee + service_fee + tip + tax, 2)
    return tax, total

@main_bp.route("/")
def home():
    category = request.args.get("category", "All")
    query = request.args.get("q", "").strip().lower()
    restaurants = RESTAURANTS
    if category and category != "All":
        restaurants = [r for r in restaurants if r["category"] == category]
    if query:
        restaurants = [
            r for r in restaurants
            if query in r["name"].lower() or query in r["category"].lower() or query in r["description"].lower()
        ]
    return render_template("index.html", restaurants=restaurants, categories=["All", "Healthy", "Italian", "Japanese"])

@main_bp.route("/menu")
def menu():
    return render_template("menu.html", restaurants=RESTAURANTS)

@main_bp.route("/faq")
def faq():
    return render_template("faq.html", faqs=FAQS)

@main_bp.route("/support")
def support():
    return render_template("support.html")

@main_bp.route("/checkout", methods=["POST"])
@login_required
def checkout():
    rid = int(request.form.get("restaurant_id", 0))
    restaurant = restaurant_by_id(rid)
    if not restaurant:
        flash("Restaurant not found.", "danger")
        return redirect(url_for("main.home"))
    item_name = request.form.get("item_name", "Signature Meal")
    subtotal = float(request.form.get("subtotal", restaurant["base_price"]))
    delivery_mode = request.form.get("delivery_mode", "Standard")
    delivery_fee = restaurant["delivery_fee"] + (2.50 if delivery_mode == "Exclusive" else 0)
    service_fee = restaurant["service_fee"]
    tip = float(request.form.get("tip", 2.0))
    tax, total = calc_totals(subtotal, delivery_fee, service_fee, tip)

    order = Order(
        restaurant_name=restaurant["name"],
        items=f"1 x {item_name}",
        subtotal=subtotal,
        delivery_fee=delivery_fee,
        service_fee=service_fee,
        tip=tip,
        tax=tax,
        total=total,
        address=request.form.get("address", ""),
        delivery_mode=delivery_mode,
        status="Preparing",
        user_id=current_user.id,
    )
    db.session.add(order)
    db.session.commit()
    flash("Order placed successfully.", "success")
    return redirect(url_for("main.dashboard"))

@main_bp.route("/dashboard")
@login_required
def dashboard():
    if current_user.is_admin:
        orders = Order.query.order_by(Order.id.desc()).all()
    else:
        orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.id.desc()).all()
    return render_template("dashboard.html", orders=orders)

@main_bp.route("/admin")
@login_required
def admin():
    if not current_user.is_admin:
        flash("Access denied.", "danger")
        return redirect(url_for("main.home"))
    orders = Order.query.order_by(Order.id.desc()).all()
    return render_template("admin.html", orders=orders)

@main_bp.route("/admin/order/<int:order_id>/status", methods=["POST"])
@login_required
def update_order_status(order_id):
    if not current_user.is_admin:
        flash("Access denied.", "danger")
        return redirect(url_for("main.home"))
    order = Order.query.get_or_404(order_id)
    order.status = request.form.get("status", "Pending")
    db.session.commit()
    flash("Order status updated.", "success")
    return redirect(url_for("main.admin"))

@main_bp.route("/seed-admin")
def seed_admin():
    if not current_app.config.get("ALLOW_SEED_ADMIN_ROUTE", False):
        abort(404)
    email = current_app.config.get("SEED_ADMIN_EMAIL", "admin@cleareats.local")
    password = current_app.config.get("SEED_ADMIN_PASSWORD", "")
    if not password:
        return "SEED_ADMIN_PASSWORD is not configured.", 400
    user = User.query.filter_by(email=email).first()
    if not user:
        user = User(name="Admin", email=email, is_admin=True)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return f"Admin created: {email}"
    return f"Admin already exists: {email}"

@main_bp.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"reply": "Please type a message."}), 400

    calc_match = re.fullmatch(r"[0-9\s\+\-\*\/\(\)\.]+", message)
    if calc_match:
        try:
            result = eval(message, {"__builtins__": {}}, {})
            return jsonify({"reply": f"Calculator result: {result}"})
        except Exception:
            pass

    api_key = current_app.config.get("OPENAI_API_KEY", "")
    model = current_app.config.get("OPENAI_MODEL", "gpt-5.4-mini")
    if not api_key:
        fallback = (
            "Chatbot is running in demo mode. Add OPENAI_API_KEY to .env to enable live AI replies and PDF-based RAG "
            "(retrieval from knowledge/ClearEats_RAG_Knowledge_Base.pdf). "
            "This UI supports local file attachments, image/video/audio previews, calculator input, browser-based screen sharing, and screenshot capture from the shared screen."
        )
        return jsonify({"reply": fallback})

    try:
        client = OpenAI(api_key=api_key)
        pdf_path = current_app.config.get("KNOWLEDGE_PDF_PATH") or default_knowledge_pdf_path()
        embed_model = current_app.config.get("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
        context_block, rag_warn = retrieve_context(client, message, pdf_path, embed_model, top_k=5)

        system_parts = [
            "You are ClearEats Assistant for the ClearEats Ultimate demo app.",
            "Be concise, practical, and relevant to food delivery, fees, checkout, accounts, and navigation.",
        ]
        if context_block:
            system_parts.append(
                "Use the following retrieved passages from the official knowledge PDF when they help answer the user. "
                "If the passages do not contain the answer, rely on general ClearEats demo behavior and say what is unknown."
            )
            system_parts.append("--- Retrieved knowledge (from PDF) ---\n" + context_block)
        elif rag_warn:
            system_parts.append(f"(Note: knowledge retrieval unavailable: {rag_warn})")

        system_content = "\n\n".join(system_parts)
        response = client.responses.create(
            model=model,
            input=[
                {"role": "system", "content": system_content},
                {"role": "user", "content": message},
            ],
        )
        text = getattr(response, "output_text", None) or "I received your message."
        return jsonify({"reply": text})
    except Exception as exc:
        return jsonify({"reply": f"AI error: {str(exc)}"}), 500
