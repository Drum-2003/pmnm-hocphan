import sqlite3
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "thay-chuoi-bi-mat-truoc-khi-trien-khai"
DATABASE = "users.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def tao_bang():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        """)


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Vui lòng đăng nhập để sử dụng các chức năng.", "error")
            return redirect(url_for("login"))
        return func(*args, **kwargs)
    return wrapper


@app.route("/")
def home():
    if "user_id" not in session:
        return redirect(url_for("login"))
    return render_template("home.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not username or not password:
            flash("Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.", "error")
        elif len(password) < 6:
            flash("Mật khẩu phải có ít nhất 6 ký tự.", "error")
        elif password != confirm:
            flash("Mật khẩu xác nhận không khớp.", "error")
        else:
            try:
                with get_db() as conn:
                    conn.execute(
                        "INSERT INTO users (username, password) VALUES (?, ?)",
                        (username, generate_password_hash(password))
                    )
                flash("Đăng ký thành công. Hãy đăng nhập.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("Tên đăng nhập đã tồn tại.", "error")

    return render_template("dang_ky.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        with get_db() as conn:
            user = conn.execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()

        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["user"] = user["username"]
            flash("Đăng nhập thành công!", "success")
            return redirect(url_for("home"))

        flash("Tên đăng nhập hoặc mật khẩu không đúng.", "error")

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    flash("Bạn đã đăng xuất.", "success")
    return redirect(url_for("login"))


@app.route("/bmi", methods=["GET", "POST"])
@login_required
def tinh_bmi():
    chieu_cao_text = ""
    can_nang_text = ""
    loi_chieu_cao = ""
    loi_can_nang = ""
    bmi = None
    phan_loai = ""
    mau_ket_qua = ""
    can_nang_min = None
    can_nang_max = None

    if request.method == "POST":
        chieu_cao_text = request.form.get("chieu_cao", "").strip()
        can_nang_text = request.form.get("can_nang", "").strip()

        try:
            chieu_cao = float(chieu_cao_text.replace(",", "."))
            if chieu_cao < 50 or chieu_cao > 250:
                loi_chieu_cao = "Chiều cao phải từ 50 đến 250 cm!"
        except ValueError:
            chieu_cao = None
            loi_chieu_cao = "Vui lòng nhập chiều cao hợp lệ!"

        try:
            can_nang = float(can_nang_text.replace(",", "."))
            if can_nang < 10 or can_nang > 300:
                loi_can_nang = "Cân nặng phải từ 10 đến 300 kg!"
        except ValueError:
            can_nang = None
            loi_can_nang = "Vui lòng nhập cân nặng hợp lệ!"

        if not loi_chieu_cao and not loi_can_nang:
            chieu_cao_m = chieu_cao / 100
            bmi = round(can_nang / (chieu_cao_m ** 2), 1)

            if bmi < 18.5:
                phan_loai, mau_ket_qua = "Thiếu cân", "thieu-can"
            elif bmi < 23:
                phan_loai, mau_ket_qua = "Bình thường", "binh-thuong"
            elif bmi < 25:
                phan_loai, mau_ket_qua = "Thừa cân", "thua-can"
            else:
                phan_loai, mau_ket_qua = "Béo phì", "beo-phi"

            can_nang_min = 18.5 * chieu_cao_m ** 2
            can_nang_max = 23 * chieu_cao_m ** 2

    return render_template(
        "bmi.html", chieu_cao_text=chieu_cao_text,
        can_nang_text=can_nang_text, loi_chieu_cao=loi_chieu_cao,
        loi_can_nang=loi_can_nang, bmi=bmi, phan_loai=phan_loai,
        mau_ket_qua=mau_ket_qua, can_nang_min=can_nang_min,
        can_nang_max=can_nang_max
    )


@app.route("/calculator", methods=["GET", "POST"])
@login_required
def calculator():
    result = None
    error_a = error_b = error_op = ""
    a_text = b_text = ""
    op = "+"

    if request.method == "POST":
        a_text = request.form.get("a", "").strip()
        b_text = request.form.get("b", "").strip()
        op = request.form.get("op", "+")

        try:
            a = float(a_text.replace(",", "."))
        except ValueError:
            a = None
            error_a = "Vui lòng nhập số thứ nhất hợp lệ!"

        try:
            b = float(b_text.replace(",", "."))
        except ValueError:
            b = None
            error_b = "Vui lòng nhập số thứ hai hợp lệ!"

        if op not in ["+", "-", "*", "/"]:
            error_op = "Phép toán không hợp lệ!"

        if not error_a and not error_b and not error_op:
            if op == "+":
                result = a + b
            elif op == "-":
                result = a - b
            elif op == "*":
                result = a * b
            elif op == "/":
                if b != 0:
                    result = a / b
                else:
                    error_b = "Không thể chia cho 0!"

    return render_template(
        "calculator.html", result=result, error_a=error_a,
        error_b=error_b, error_op=error_op,
        a_text=a_text, b_text=b_text, op=op
    )


def kiem_tra_diem(gia_tri):
    try:
        diem = float(gia_tri.strip().replace(",", "."))
    except ValueError:
        return None
    if diem < 0 or diem > 10:
        return None
    return diem


@app.route("/diem", methods=["GET", "POST"])
@login_required
def tinh_diem():
    cc_text = gk_text = ck_text = ""
    loi_cc = loi_gk = loi_ck = ""
    diem_hp = diem_chu = None

    if request.method == "POST":
        cc_text = request.form.get("cc", "").strip()
        gk_text = request.form.get("gk", "").strip()
        ck_text = request.form.get("ck", "").strip()

        cc = kiem_tra_diem(cc_text)
        gk = kiem_tra_diem(gk_text)
        ck = kiem_tra_diem(ck_text)

        if cc is None:
            loi_cc = "Điểm phải là số từ 0 đến 10!"
        if gk is None:
            loi_gk = "Điểm phải là số từ 0 đến 10!"
        if ck is None:
            loi_ck = "Điểm phải là số từ 0 đến 10!"

        if cc is not None and gk is not None and ck is not None:
            diem_hp = round(cc * 0.1 + gk * 0.3 + ck * 0.6, 1)
            if ck < 1:
                diem_chu = "F (Điểm liệt)"
            elif diem_hp >= 8.5:
                diem_chu = "A"
            elif diem_hp >= 7.0:
                diem_chu = "B"
            elif diem_hp >= 5.5:
                diem_chu = "C"
            elif diem_hp >= 4.0:
                diem_chu = "D"
            else:
                diem_chu = "F"

    return render_template(
        "diem.html", cc_text=cc_text, gk_text=gk_text,
        ck_text=ck_text, loi_cc=loi_cc, loi_gk=loi_gk,
        loi_ck=loi_ck, diem_hp=diem_hp, diem_chu=diem_chu
    )


if __name__ == "__main__":
    tao_bang()
    app.run(debug=True)
