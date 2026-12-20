
import os
from flask import Flask, render_template, request, redirect, url_for, session
import psycopg2
import psycopg2.extras
import uuid
from datetime import datetime


# ==========================================
# Flask Application Configuration
# ==========================================

base_dir = os.path.abspath(os.path.dirname(__file__))

app = Flask(
    __name__,
    static_folder=os.path.join(base_dir, 'static'),
    template_folder=os.path.join(base_dir, 'templates')
)

app.secret_key = 'onesphere_super_secret_key'


# ==========================================
# Database Connection
# ==========================================

def get_db():
    conn = psycopg2.connect(
        dbname="onesphere",
        user="postgres",
        password="7387",
        host="localhost",
        port="5432"
    )
    return conn


# ==========================================
# Home Route
# ==========================================

@app.route('/')
def home():

    if 'user' in session:
        return redirect(url_for('dashboard'))

    elif 'merchant' in session:
        return redirect(url_for('merchant_dashboard'))

    return redirect(url_for('login'))


# ==========================================
# USER AUTHENTICATION
# ==========================================

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        phone = request.form.get('phone')
        pin = request.form.get('pin')

        conn = get_db()
        cursor = conn.cursor(
            cursor_factory=psycopg2.extras.DictCursor
        )

        cursor.execute(
            "SELECT * FROM users WHERE phone = %s",
            (phone,)
        )

        user = cursor.fetchone()

        cursor.close()
        conn.close()

        if user and str(user['pin']) == pin:

            session['user'] = user['phone']

            return redirect(url_for('dashboard'))

        else:

            return (
                "<script>"
                "alert('Invalid Phone or PIN!');"
                "window.location.href='/login';"
                "</script>"
            )

    return render_template('login.html')


# ==========================================
# USER LOGOUT
# ==========================================

@app.route('/logout')
def logout():

    session.pop('user', None)

    return redirect(url_for('login'))


# ==========================================
# USER REGISTRATION
# ==========================================

@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        full_name = request.form.get('full_name')
        phone = request.form.get('phone')
        bank_name = request.form.get('bank_name')
        pin = request.form.get('pin')

        vpa = f"{phone}@onesphere"
        account_last4 = str(uuid.uuid4().int)[:4]

        try:

            conn = get_db()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO users
                (
                    name,
                    phone,
                    bank_name,
                    pin,
                    vpa,
                    account_last4,
                    balance
                )
                VALUES (%s, %s, %s, %s, %s, %s, 5000.00)
            """, (
                full_name,
                phone,
                bank_name,
                pin,
                vpa,
                account_last4
            ))

            conn.commit()

            cursor.close()
            conn.close()

            return (
                "<script>"
                "alert('Account created successfully! Please login.');"
                "window.location.href='/login';"
                "</script>"
            )

        except Exception as e:

            print("REGISTRATION ERROR:", str(e))

            return (
                f"<script>"
                f"alert('Database Error: {str(e)}');"
                "window.location.href='/register';"
                "</script>"
            )

    return render_template('register.html')


# ==========================================
# USER DASHBOARD
# ==========================================

@app.route('/dashboard')
def dashboard():

    if 'user' not in session:
        return redirect(url_for('login'))

    phone = session['user']

    conn = get_db()
    cursor = conn.cursor(
        cursor_factory=psycopg2.extras.DictCursor
    )

    cursor.execute(
        "SELECT * FROM users WHERE phone = %s",
        (phone,)
    )

    user = cursor.fetchone()

    cursor.execute("""
        SELECT *
        FROM transactions2
        WHERE user_phone = %s
        ORDER BY date_time DESC
        LIMIT 3
    """, (phone,))

    transactions = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        'index.html',
        user=user,
        transactions=transactions
    )


# ==========================================
# USER SEND MONEY
# ==========================================

@app.route('/pay', methods=['GET', 'POST'])
def pay():

    if 'user' not in session:
        return redirect(url_for('login'))

    # QR code payment values (optional)
    qr_payee = request.args.get('payee', '')
    qr_amount = request.args.get('amount', '')

    if request.method == 'GET':
        return render_template(
            'pay.html',
            payee=qr_payee,
            amount=qr_amount
        )

    if request.method == 'POST':

        payee_id = request.form.get('payee')
        amount = float(request.form.get('amount'))
        pin = request.form.get('pin')
        note = request.form.get('note', 'Transfer')

        sender_phone = session['user']

        conn = get_db()
        cursor = conn.cursor(
            cursor_factory=psycopg2.extras.DictCursor
        )

        cursor.execute(
            "SELECT * FROM users WHERE phone = %s",
            (sender_phone,)
        )

        sender = cursor.fetchone()

        if str(sender['pin']) != pin:

            return (
                "<script>"
                "alert('Invalid M-PIN!');"
                "window.location.href='/pay';"
                "</script>"
            )

        if float(sender['balance']) < amount:

            return (
                "<script>"
                "alert('Insufficient Balance!');"
                "window.location.href='/pay';"
                "</script>"
            )

        # Check Merchant
        cursor.execute(
            """
            SELECT *
            FROM merchants
            WHERE phone = %s
            OR merchant_vpa = %s
            """,
            (payee_id, payee_id)
        )

        merchant = cursor.fetchone()

        payee_name = ""

        if merchant:

            payee_name = merchant['business_name']

            cursor.execute(
                """
                UPDATE merchants
                SET balance = balance + %s
                WHERE id = %s
                """,
                (amount, merchant['id'])
            )

        else:

            # Check User
            cursor.execute(
                """
                SELECT *
                FROM users
                WHERE phone = %s
                OR vpa = %s
                """,
                (payee_id, payee_id)
            )

            receiver = cursor.fetchone()

            if not receiver:

                return (
                    "<script>"
                    "alert('Payee not found!');"
                    "window.location.href='/pay';"
                    "</script>"
                )

            payee_name = receiver['name']

            cursor.execute(
                """
                UPDATE users
                SET balance = balance + %s
                WHERE id = %s
                """,
                (amount, receiver['id'])
            )

        # Deduct sender balance
        cursor.execute(
            """
            UPDATE users
            SET balance = balance - %s
            WHERE id = %s
            """,
            (amount, sender['id'])
        )

        # Generate Transaction ID
        ref_id = "TXN" + str(
            uuid.uuid4().hex
        )[:10].upper()

        # Add incoming transaction to receiver history
        # Only for user-to-user payments (not merchant payments)
        if not merchant:
            cursor.execute("""
                INSERT INTO transactions2
                (
                    phone,
                    user_phone,
                    txn_type,
                    amount,
                    payee,
                    date_time,
                    category,
                    ref_id
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                receiver['phone'],
                receiver['phone'],
                'credit',
                amount,
                sender['name'],
                datetime.now(),
                'Received Money',
                ref_id
            ))

        cursor.execute("""
            INSERT INTO transactions2
            (
                phone,
                user_phone,
                txn_type,
                amount,
                payee,
                date_time,
                category,
                ref_id
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            sender_phone,
            sender_phone,
            'debit',
            amount,
            payee_name,
            datetime.now(),
            note,
            ref_id
        ))

        conn.commit()

        cursor.close()
        conn.close()

        return render_template(
            'success.html',
            amount=amount,
            payee_name=payee_name,
            ref_id=ref_id
        )

    return render_template('pay.html')


# ==========================================
# USER PASSBOOK / HISTORY
# ==========================================

@app.route('/history')
def history():

    if 'user' not in session:
        return redirect(url_for('login'))

    phone = session['user']

    conn = get_db()
    cursor = conn.cursor(
        cursor_factory=psycopg2.extras.DictCursor
    )

    cursor.execute(
        """
        SELECT *
        FROM transactions2
        WHERE user_phone = %s
        ORDER BY date_time DESC
        """,
        (phone,)
    )

    transactions = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        'history.html',
        transactions=transactions
    )


# ==========================================
# SCAN QR
# ==========================================

@app.route('/scan')
def scan():

    if 'user' not in session:
        return redirect(url_for('login'))

    return render_template('scan.html')


# ==========================================
# MOBILE RECHARGE PAGE
# ==========================================

@app.route('/recharge', methods=['GET'])
def recharge():

    if 'user' not in session:
        return redirect(url_for('login'))

    return render_template('recharge.html')


# ==========================================
# MOBILE RECHARGE PAYMENT
# ==========================================

@app.route('/recharge_pay', methods=['POST'])
def recharge_pay():

    if 'user' not in session:
        return redirect(url_for('login'))

    mobile_number = request.form.get('mobile_number')
    amount = float(request.form.get('amount'))
    pin = request.form.get('pin')
    operator = request.form.get(
        'operator',
        'Jio Prepaid Recharge'
    )

    sender_phone = session['user']

    conn = get_db()
    cursor = conn.cursor(
        cursor_factory=psycopg2.extras.DictCursor
    )

    cursor.execute(
        "SELECT * FROM users WHERE phone = %s",
        (sender_phone,)
    )

    sender = cursor.fetchone()

    if str(sender['pin']) != pin:

        return (
            "<script>"
            "alert('Invalid M-PIN!');"
            "window.location.href='/recharge';"
            "</script>"
        )

    if float(sender['balance']) < amount:

        return (
            "<script>"
            "alert('Insufficient Balance!');"
            "window.location.href='/recharge';"
            "</script>"
        )

    cursor.execute(
        """
        UPDATE users
        SET balance = balance - %s
        WHERE id = %s
        """,
        (amount, sender['id'])
    )

    ref_id = "RCH" + str(
        uuid.uuid4().hex
    )[:10].upper()

    payee_display = f"{operator} ({mobile_number})"

    cursor.execute("""
        INSERT INTO transactions2
        (
            phone,
            user_phone,
            txn_type,
            amount,
            payee,
            date_time,
            category,
            ref_id
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        sender_phone,
        sender_phone,
        'debit',
        amount,
        payee_display,
        datetime.now(),
        'Recharge',
        ref_id
    ))

    conn.commit()

    cursor.close()
    conn.close()

    return render_template(
        'success.html',
        amount=amount,
        payee_name=payee_display,
        ref_id=ref_id
    )


# ==========================================
# RECEIVE MONEY
# ==========================================

@app.route('/receive')
def receive():

    if 'user' not in session:
        return redirect(url_for('login'))

    phone = session['user']

    conn = get_db()
    cursor = conn.cursor(
        cursor_factory=psycopg2.extras.DictCursor
    )

    cursor.execute(
        "SELECT * FROM users WHERE phone = %s",
        (phone,)
    )

    user = cursor.fetchone()

    cursor.close()
    conn.close()

    return render_template(
        'receive.html',
        user=user
    )


# ==========================================
# MERCHANT LOGIN
# ==========================================

@app.route('/merchant_login', methods=['GET', 'POST'])
def merchant_login():

    if request.method == 'POST':

        phone = request.form.get('phone')
        vpa = request.form.get('vpa')

        conn = get_db()
        cursor = conn.cursor(
            cursor_factory=psycopg2.extras.DictCursor
        )

        cursor.execute(
            """
            SELECT *
            FROM merchants
            WHERE phone = %s
            AND merchant_vpa = %s
            """,
            (phone, vpa)
        )

        merchant = cursor.fetchone()

        cursor.close()
        conn.close()

        if merchant:

            session['merchant'] = merchant['phone']

            return redirect(
                url_for('merchant_dashboard')
            )

        else:

            return (
                "<script>"
                "alert('Invalid Merchant Phone or VPA!');"
                "window.location.href='/merchant_login';"
                "</script>"
            )

    return render_template('merchant_login.html')


# ==========================================
# MERCHANT LOGOUT
# ==========================================

@app.route('/merchant_logout')
def merchant_logout():

    session.pop('merchant', None)

    return redirect(
        url_for('merchant_login')
    )


# ==========================================
# MERCHANT DASHBOARD
# ==========================================

@app.route('/merchant')
def merchant_dashboard():

    if 'merchant' not in session:
        return redirect(url_for('merchant_login'))

    merchant_phone = session['merchant']

    conn = get_db()
    cursor = conn.cursor(
        cursor_factory=psycopg2.extras.DictCursor
    )

    cursor.execute(
        """
        SELECT *
        FROM merchants
        WHERE phone = %s;
        """,
        (merchant_phone,)
    )

    merchant = cursor.fetchone()

    if not merchant:

        cursor.close()
        conn.close()

        return redirect(
            url_for('merchant_login')
        )

    # Merchant Statistics
    cursor.execute(
        """
        SELECT COUNT(*),
               COALESCE(SUM(amount), 0)
        FROM transactions2
        WHERE payee = %s
        """,
        (merchant['business_name'],)
    )

    stats = cursor.fetchone()

    txn_count = stats[0] if stats else 0
    total_sales = stats[1] if stats else 0.0

    cursor.close()
    conn.close()

    return render_template(
        'merchant.html',
        merchant=merchant,
        txn_count=txn_count,
        total_sales=total_sales
    )


# ==========================================
# MERCHANT REGISTRATION
# ==========================================

@app.route('/register_merchant', methods=['GET', 'POST'])
def register_merchant():

    if request.method == 'POST':

        b_name = request.form.get('business_name')
        o_name = request.form.get('owner_name')
        phone = request.form.get('phone')
        category = request.form.get('category')

        vpa = f"{phone}@onesphere.biz"

        try:

            conn = get_db()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO merchants
                (
                    business_name,
                    owner_name,
                    phone,
                    merchant_vpa,
                    category,
                    balance
                )
                VALUES (%s, %s, %s, %s, %s, 1000000.00)
            """, (
                b_name,
                o_name,
                phone,
                vpa,
                category
            ))

            conn.commit()

            cursor.close()
            conn.close()

            return (
                "<script>"
                "alert('Merchant registered with ₹10,00,000 balance! Please login.');"
                "window.location.href='/merchant_login';"
                "</script>"
            )

        except Exception:

            return (
                "<script>"
                "alert('Merchant already exists!');"
                "window.location.href='/register_merchant';"
                "</script>"
            )

    return render_template(
        'merchant_register.html'
    )


# ==========================================
# MERCHANT QR CODE
# ==========================================

@app.route('/merchant_qr')
def merchant_qr():

    if 'merchant' not in session:
        return redirect(url_for('merchant_login'))

    merchant_phone = session['merchant']

    conn = get_db()
    cursor = conn.cursor(
        cursor_factory=psycopg2.extras.DictCursor
    )

    cursor.execute(
        """
        SELECT *
        FROM merchants
        WHERE phone = %s;
        """,
        (merchant_phone,)
    )

    merchant = cursor.fetchone()

    cursor.close()
    conn.close()

    # Fixed template filename typo
    return render_template(
        'merchant_qr.html',
        merchant=merchant
    )


# ==========================================
# MERCHANT SCAN QR
# ==========================================

@app.route('/merchant_scan')
def merchant_scan():

    if 'merchant' not in session:
        return redirect(url_for('merchant_login'))

    return render_template(
        'merchant_scan.html'
    )


# ==========================================
# MERCHANT SETTLEMENTS
# ==========================================

@app.route('/merchant_settlements')
def merchant_settlements():

    if 'merchant' not in session:
        return redirect(url_for('merchant_login'))

    merchant_phone = session['merchant']

    conn = get_db()
    cursor = conn.cursor(
        cursor_factory=psycopg2.extras.DictCursor
    )

    cursor.execute(
        """
        SELECT *
        FROM merchants
        WHERE phone = %s;
        """,
        (merchant_phone,)
    )

    merchant = cursor.fetchone()

    if not merchant:

        cursor.close()
        conn.close()

        return redirect(
            url_for('merchant_login')
        )

    cursor.execute(
        """
        SELECT *
        FROM transactions2
        WHERE payee = %s
        ORDER BY date_time DESC
        """,
        (merchant['business_name'],)
    )

    settlements = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        'merchant_settle.html',
        settlements=settlements,
        merchant=merchant
    )


# ==========================================
# MERCHANT SEND PAYMENT
# ==========================================

@app.route('/merchant_pay', methods=['GET', 'POST'])
def merchant_pay():

    if 'merchant' not in session:
        return redirect(url_for('merchant_login'))

    merchant_phone = session['merchant']

    conn = get_db()
    cursor = conn.cursor(
        cursor_factory=psycopg2.extras.DictCursor
    )

    cursor.execute(
        "SELECT * FROM merchants WHERE phone = %s",
        (merchant_phone,)
    )

    merchant = cursor.fetchone()

    if request.method == 'POST':

        payee_id = request.form.get('payee')
        amount = float(request.form.get('amount'))
        note = request.form.get(
            'note',
            'Merchant Transfer'
        )

        if float(merchant['balance']) < amount:

            cursor.close()
            conn.close()

            return (
                "<script>"
                "alert('Insufficient Balance!');"
                "window.location.href='/merchant_pay';"
                "</script>"
            )

        # Check another merchant
        cursor.execute(
            """
            SELECT *
            FROM merchants
            WHERE
                (phone = %s OR merchant_vpa = %s)
                AND phone != %s
            """,
            (
                payee_id,
                payee_id,
                merchant_phone
            )
        )

        receiver_merchant = cursor.fetchone()

        payee_name = ""

        if receiver_merchant:

            payee_name = receiver_merchant['business_name']

            cursor.execute(
                """
                UPDATE merchants
                SET balance = balance + %s
                WHERE id = %s
                """,
                (
                    amount,
                    receiver_merchant['id']
                )
            )

        else:

            # Check user
            cursor.execute(
                """
                SELECT *
                FROM users
                WHERE phone = %s
                OR vpa = %s
                """,
                (payee_id, payee_id)
            )

            receiver_user = cursor.fetchone()

            if not receiver_user:

                cursor.close()
                conn.close()

                return (
                    "<script>"
                    "alert('Receiver not found!');"
                    "window.location.href='/merchant_pay';"
                    "</script>"
                )

            payee_name = receiver_user['name']

            cursor.execute(
                """
                UPDATE users
                SET balance = balance + %s
                WHERE id = %s
                """,
                (
                    amount,
                    receiver_user['id']
                )
            )

        # Deduct merchant balance
        cursor.execute(
            """
            UPDATE merchants
            SET balance = balance - %s
            WHERE id = %s
            """,
            (
                amount,
                merchant['id']
            )
        )

        # Generate Merchant Transaction ID
        ref_id = "MTXN" + str(
            uuid.uuid4().hex
        )[:10].upper()

        cursor.execute("""
            INSERT INTO transactions2
            (
                phone,
                user_phone,
                txn_type,
                amount,
                payee,
                date_time,
                category,
                ref_id
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            merchant_phone,
            merchant_phone,
            'debit',
            amount,
            payee_name,
            datetime.now(),
            note,
            ref_id
        ))

        conn.commit()

        cursor.close()
        conn.close()

        return render_template(
            'merchant_success.html',
            amount=amount,
            receiver_name=payee_name,
            ref_id=ref_id
        )

    cursor.close()
    conn.close()

    return render_template(
        'merchant_pay.html',
        merchant=merchant
    )


# ==========================================
# BILL SPLITTER
# ==========================================

@app.route('/splitter')
def splitter():

    if 'user' not in session:
        return redirect(url_for('login'))

    return render_template(
        'splitter.html'
    )


# ==========================================
# REWARDS
# ==========================================

@app.route('/rewards')
def rewards():

    if 'user' not in session:
        return redirect(url_for('login'))

    return render_template(
        'rewards.html'
    )


# ==========================================
# PROFILE
# ==========================================

@app.route('/profile')
def profile():

    if (
        'user' not in session
        and 'merchant' not in session
    ):
        return redirect(url_for('login'))

    if 'user' in session:

        phone = session['user']

        conn = get_db()
        cursor = conn.cursor(
            cursor_factory=psycopg2.extras.DictCursor
        )

        cursor.execute(
            "SELECT * FROM users WHERE phone = %s",
            (phone,)
        )

        user = cursor.fetchone()

        cursor.close()
        conn.close()

        return render_template(
            'profile.html',
            user=user
        )

    else:

        return redirect(
            url_for('merchant_dashboard')
        )


# ==========================================
# FOOD ORDERING
# ==========================================

@app.route('/food', methods=['GET', 'POST'])
def food():

    if 'user' not in session:
        return redirect(url_for('login'))

    phone = session['user']

    conn = get_db()
    cursor = conn.cursor(
        cursor_factory=psycopg2.extras.DictCursor
    )

    cursor.execute(
        "SELECT * FROM users WHERE phone = %s",
        (phone,)
    )

    user = cursor.fetchone()

    if request.method == 'POST':

        item_name = request.form.get('item_name')
        amount = float(request.form.get('amount'))
        pin = request.form.get('pin')

        if str(user['pin']) != pin:

            cursor.close()
            conn.close()

            return (
                "<script>"
                "alert('Invalid M-PIN!');"
                "window.location.href='/food';"
                "</script>"
            )

        if float(user['balance']) < amount:

            cursor.close()
            conn.close()

            return (
                "<script>"
                "alert('Insufficient Balance!');"
                "window.location.href='/food';"
                "</script>"
            )

        cursor.execute(
            """
            UPDATE users
            SET balance = balance - %s
            WHERE id = %s
            """,
            (
                amount,
                user['id']
            )
        )

        ref_id = "FOOD" + str(
            uuid.uuid4().hex
        )[:10].upper()

        payee_display = f"Food Order: {item_name}"

        cursor.execute("""
            INSERT INTO transactions2
            (
                phone,
                user_phone,
                txn_type,
                amount,
                payee,
                date_time,
                category,
                ref_id
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            phone,
            phone,
            'debit',
            amount,
            payee_display,
            datetime.now(),
            'Food',
            ref_id
        ))

        conn.commit()

        cursor.close()
        conn.close()

        return render_template(
            'success.html',
            amount=amount,
            payee_name=payee_display,
            ref_id=ref_id
        )

    cursor.close()
    conn.close()

    return render_template(
        'food.html',
        user=user
    )


# ==========================================
# BOOKINGS & TICKETS
# ==========================================

@app.route('/bookings', methods=['GET', 'POST'])
def bookings():

    if 'user' not in session:
        return redirect(url_for('login'))

    phone = session['user']

    conn = get_db()
    cursor = conn.cursor(
        cursor_factory=psycopg2.extras.DictCursor
    )

    cursor.execute(
        "SELECT * FROM users WHERE phone = %s",
        (phone,)
    )

    user = cursor.fetchone()

    if request.method == 'POST':

        service_name = request.form.get(
            'service_name'
        )

        amount = float(
            request.form.get('amount')
        )

        pin = request.form.get('pin')

        if str(user['pin']) != pin:

            cursor.close()
            conn.close()

            return (
                "<script>"
                "alert('Invalid M-PIN!');"
                "window.location.href='/bookings';"
                "</script>"
            )

        if float(user['balance']) < amount:

            cursor.close()
            conn.close()

            return (
                "<script>"
                "alert('Insufficient Balance!');"
                "window.location.href='/bookings';"
                "</script>"
            )

        cursor.execute(
            """
            UPDATE users
            SET balance = balance - %s
            WHERE id = %s
            """,
            (
                amount,
                user['id']
            )
        )

        ref_id = "BOOK" + str(
            uuid.uuid4().hex
        )[:10].upper()

        payee_display = f"Booking: {service_name}"

        cursor.execute("""
            INSERT INTO transactions2
            (
                phone,
                user_phone,
                txn_type,
                amount,
                payee,
                date_time,
                category,
                ref_id
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            phone,
            phone,
            'debit',
            amount,
            payee_display,
            datetime.now(),
            'Booking',
            ref_id
        ))

        conn.commit()

        cursor.close()
        conn.close()

        return render_template(
            'success.html',
            amount=amount,
            payee_name=payee_display,
            ref_id=ref_id
        )

    cursor.close()
    conn.close()

    return render_template(
        'bookings.html',
        user=user
    )


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == '__main__':
    app.run(debug=True)

