"""
Generate ClearEats_RAG_Knowledge_Base.pdf for the RAG-powered chat assistant.
Run from project root: python generate_pdf.py
Requires: pip install fpdf2
"""
import os
import sys

OUT_DIR = os.path.join(os.path.dirname(__file__), "knowledge")
OUT_PATH = os.path.join(OUT_DIR, "ClearEats_RAG_Knowledge_Base.pdf")

TEXT = """
ClearEats Ultimate — Knowledge Base for the AI Assistant (RAG Source Document)

1. Purpose of this document
This PDF is the canonical knowledge source for the ClearEats Assistant chat widget. When Retrieval-Augmented Generation (RAG) is enabled, the application embeds passages from this file and supplies the most relevant excerpts to the language model together with the user question.

2. What ClearEats Ultimate is
ClearEats Ultimate is a demonstration web application styled like a modern food delivery marketplace (similar in spirit to Uber Eats or DoorDash). It is built with Python and Flask. The product theme is transparency: delivery fees, service fees, taxes, tips, and delivery mode are surfaced clearly during checkout.

3. Core user-facing features
Home page: animated restaurant cards, category filters (All, Healthy, Italian, Japanese), and a search box that matches restaurant name, category, or description text.
Menu page: lists all demo restaurants and their items.
FAQ page: static frequently asked questions.
Support page: general support information.
Authentication: sign up, sign in, and logout via Flask-Login. Passwords are stored using secure hashing (Werkzeug).
Checkout: logged-in users can place an order from a restaurant item flow; the app records subtotal, delivery fee, service fee, tip, tax, total, address, and delivery mode.
User dashboard: each user sees their own order history.
Admin dashboard: accounts with is_admin=True can view all orders and update order status (for example Pending, Preparing, Delivered).

4. Demo restaurants and sample menus
Restaurant 1 — Green Bowl (category: Healthy). Tag: Top rated. Estimated delivery time: 18-28 minutes. Base price used in demos: 12.99 USD. Delivery fee: 2.49 USD. Service fee: 1.89 USD. Description highlights protein bowls, fresh greens, avocado, and spicy sesame dressing. Menu items: Salmon Power Bowl 15.99; Chicken Harvest Bowl 14.49; Avocado Greens 12.99.

Restaurant 2 — Urban Pizza (category: Italian). Tag: Fan favorite. ETA: 20-30 minutes. Base price: 14.50 USD. Delivery fee: 2.99 USD. Service fee: 2.20 USD. Description: brick-oven pizza, garlic knots, truffle fries, creamy dips. Menu items: Truffle Pepperoni Pizza 18.99; Margherita Pizza 16.50; Garlic Knots 6.99.

Restaurant 3 — Sushi Wave (category: Japanese). Tag: Premium. ETA: 22-35 minutes. Base price: 16.75 USD. Delivery fee: 3.25 USD. Service fee: 2.45 USD. Description: premium rolls, sashimi, rice bowls, miso soup. Menu items: Dragon Roll 17.99; Salmon Sashimi Set 19.99; Teriyaki Rice Bowl 13.99.

5. Fees, tax, and delivery modes
Tax rate used in the demo: 7 percent applied to the sum of subtotal plus delivery fee plus service fee (not including tip in the tax base as implemented in code).
Delivery modes: Standard uses the restaurant base delivery fee. Exclusive mode adds an extra 2.50 USD to the delivery fee on top of the restaurant delivery fee.
Tips are user-selectable in the checkout form; a typical default may appear around 2.00 USD but users can change it.
Service fees and delivery fees are defined per restaurant in the static demo data.

6. Orders and data model
Each order stores: restaurant name, line-item summary string, subtotal, delivery fee, service fee, tip, tax, total, delivery address text, delivery mode, status string, and the owning user id.
This is a teaching and demo project: there is no real payment processor, no real courier network, and no live map tracking.

7. Floating AI chat widget (ClearEats Assistant)
The chat UI is available site-wide from the floating button. It sends the user message to the backend route POST /api/chat as JSON with field "message".
Without OPENAI_API_KEY in the environment, the server returns a short demo message explaining that live AI is disabled.
With a key, the server calls the OpenAI API. The assistant is instructed to stay concise and relevant to food delivery, fees, checkout, support, and navigation.
The widget also demonstrates client-only features: attaching files for local preview (images, video, audio), optional screen sharing in supported browsers, and capturing a screenshot from the shared video preview. These attachments are not automatically parsed by the backend for content understanding unless additional features are added.

8. Calculator shortcut in chat
If the user message is only numbers and basic arithmetic symbols (digits, spaces, + - * / ( ) .), the server evaluates it safely with restricted builtins and returns a calculator result without calling the AI.

9. Retrieval-Augmented Generation (RAG) behavior
When OPENAI_API_KEY is set, the backend loads the knowledge PDF from knowledge/ClearEats_RAG_Knowledge_Base.pdf by default, unless KNOWLEDGE_PDF_PATH overrides the location.
The PDF text is extracted, split into overlapping text chunks, and embedded using OpenAI embeddings (default model text-embedding-3-small). For each user question, the system embeds the query, scores chunks by cosine similarity, and attaches the top passages to the system instructions for the chat model.
If the PDF file is missing or unreadable, the assistant still responds but notes that knowledge retrieval is unavailable.

10. Official FAQ snippets
Why is ClearEats different? The demo emphasizes fee transparency, clear tipping, visible delivery mode, and accessible support messaging.
Can I use Fair Wage mode? The demo focuses on fee transparency and delivery mode selection rather than a separate wage mode.
Does the chatbox support files? Yes for local browser-side attachments and previews; the backend does not automatically parse uploaded files in the stock demo.
Can I use screen share? Yes in supported browsers with permission; users can capture a screenshot from the shared preview.

11. Seeded admin account (development convenience)
Route /seed-admin can be enabled for local development only through environment configuration. Do not expose this route in staging or production.

12. Technology stack summary
Backend: Flask, Flask-SQLAlchemy, Flask-Login, python-dotenv, OpenAI Python SDK, Gunicorn for deployment examples.
Frontend: HTML templates, CSS, vanilla JavaScript.
Database: SQLite by default via DATABASE_URL, storing users and orders.

13. Limitations (explicit)
All restaurant and menu data is static in code, not loaded from an external CMS. Prices and ETAs are illustrative. There is no real-time inventory. No email verification is described for accounts in this demo scope.

End of knowledge base.
"""


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    try:
        from fpdf import FPDF
    except ImportError:
        print("fpdf2 is not installed. Run: pip install fpdf2")
        sys.exit(1)

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("helvetica", size=11)
    w = pdf.epw
    for line in TEXT.strip().split("\n"):
        safe = line.encode("latin-1", "replace").decode("latin-1").strip()
        if not safe:
            pdf.ln(4)
            continue
        pdf.multi_cell(w, 5, text=safe, new_x="LMARGIN", new_y="NEXT")
    pdf.output(OUT_PATH)
    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
