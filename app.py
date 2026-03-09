from flask import Flask, request, render_template, session, redirect
from datetime import datetime

app = Flask(__name__)
app.secret_key = "mini-ec-secret"

next_product_id = 1
next_order_id = 1


def load_products():
    """products.txt から商品一覧を読み込む"""
    global next_product_id
    products = []
    try:
        with open("products.txt", "r", encoding="utf-8") as f:
            for line in f:
                parts = line.strip().split("\t")
                if len(parts) >= 6:
                    products.append({
                        "id": parts[0],
                        "seller": parts[1],
                        "name": parts[2],
                        "price": parts[3],
                        "description": parts[4],
                        "time": parts[5],
                        "image": parts[6] if len(parts) >= 7 and parts[6] != "" else ""
                    })
                    pid = int(parts[0])
                    if pid >= next_product_id:
                        next_product_id = pid + 1
    except FileNotFoundError:
        pass
    return products


def find_product(product_id):
    """商品IDで1件取得"""
    products = load_products()
    for p in products:
        if p["id"] == product_id:
            return p
    return None


# ===== ↓ ここにトップページを追加してください ↓ =====


# ===== 商品一覧 =====
@app.route("/products")
def products():
    items = load_products()
    items.reverse()
    return render_template("products.html", products=items)


# ===== 商品詳細 =====
@app.route("/product/<product_id>")
def product_detail(product_id):
    item = find_product(product_id)
    if item is None:
        return redirect("/products")
    return render_template("product_detail.html", product=item)


# ===== 会員登録 =====
@app.route("/register", methods=["GET", "POST"])
def register():
    error = ""
    if request.method == "POST":
        name = request.form.get("name", "")
        password = request.form.get("password", "")
        if name == "" or password == "":
            error = "すべて入力してください"
        else:
            # 同じ名前がないかチェック
            try:
                with open("users.txt", "r", encoding="utf-8") as f:
                    for line in f:
                        parts = line.strip().split("\t")
                        if len(parts) == 2 and parts[0] == name:
                            error = "そのニックネームは使われています"
                            return render_template("register.html", error=error)
            except FileNotFoundError:
                pass
            # ユーザーを保存
            with open("users.txt", "a", encoding="utf-8") as f:
                f.write(name + "\t" + password + "\n")
            return render_template("register_done.html", name=name)
    return render_template("register.html", error=error)


# ===== ログイン =====
@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        name = request.form.get("name", "")
        password = request.form.get("password", "")
        if name == "" or password == "":
            error = "すべて入力してください"
        else:
            # users.txt と照合
            found = False
            try:
                with open("users.txt", "r", encoding="utf-8") as f:
                    for line in f:
                        parts = line.strip().split("\t")
                        if len(parts) == 2 and parts[0] == name and parts[1] == password:
                            found = True
                            break
            except FileNotFoundError:
                pass
            if found:
                session["user"] = name
                return redirect("/products")
            else:
                error = "ニックネームかパスワードが違います"
    return render_template("login.html", error=error)


# ===== ログアウト =====
@app.route("/logout")
def logout():
    session.clear()
    return render_template("logout.html")


# ===== 商品登録（出品） =====
@app.route("/sell", methods=["GET", "POST"])
def sell():
    if "user" not in session:
        return redirect("/login")
    error = ""
    if request.method == "POST":
        global next_product_id
        seller = session["user"]
        name = request.form.get("name", "")
        price = request.form.get("price", "")
        description = request.form.get("description", "")
        image = request.form.get("image", "")
        if name == "" or price == "" or description == "":
            error = "すべて入力してください"
        elif not price.isdigit() or int(price) <= 0:
            error = "価格は1以上の数字で入力してください"
        else:
            load_products()  # next_product_id を更新
            now = datetime.now().strftime("%Y-%m-%d %H:%M")
            with open("products.txt", "a", encoding="utf-8") as f:
                f.write(str(next_product_id) + "\t" + seller + "\t" + name + "\t" + price + "\t" + description + "\t" + now + "\t" + image + "\n")
            next_product_id += 1
            return render_template("sell_done.html", name=name)
    return render_template("sell.html", error=error)


# ===== 購入確認 =====
@app.route("/buy/<product_id>", methods=["GET", "POST"])
def buy(product_id):
    if "user" not in session:
        return redirect("/login")
    item = find_product(product_id)
    if item is None:
        return redirect("/products")
    if request.method == "POST":
        global next_order_id
        buyer = session["user"]
        # 注文番号を計算
        try:
            with open("orders.txt", "r", encoding="utf-8") as f:
                for line in f:
                    parts = line.strip().split("\t")
                    if len(parts) == 6:
                        oid = int(parts[0])
                        if oid >= next_order_id:
                            next_order_id = oid + 1
        except FileNotFoundError:
            pass
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        with open("orders.txt", "a", encoding="utf-8") as f:
            f.write(str(next_order_id) + "\t" + buyer + "\t" + item["id"] + "\t" + item["name"] + "\t" + item["price"] + "\t" + now + "\n")
        next_order_id += 1
        return render_template("buy_done.html", product=item)
    return render_template("buy_confirm.html", product=item)


# ===== マイページ =====
@app.route("/mypage")
def mypage():
    if "user" not in session:
        return redirect("/login")
    name = session["user"]
    # 出品した商品
    my_products = []
    for p in load_products():
        if p["seller"] == name:
            my_products.append(p)
    my_products.reverse()
    # 購入履歴
    my_orders = []
    try:
        with open("orders.txt", "r", encoding="utf-8") as f:
            for line in f:
                parts = line.strip().split("\t")
                if len(parts) == 6 and parts[1] == name:
                    my_orders.append({
                        "id": parts[0],
                        "product_id": parts[2],
                        "product_name": parts[3],
                        "price": parts[4],
                        "time": parts[5]
                    })
    except FileNotFoundError:
        pass
    my_orders.reverse()
    return render_template("mypage.html", name=name, my_products=my_products, my_orders=my_orders)


# ===== ↓ ここに新しいページを追加してください ↓ =====


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True)
