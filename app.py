import os
from datetime import date
from flask import Flask, render_template, request, redirect, url_for, flash
from dotenv import load_dotenv
import pymysql
import pymysql.cursors

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev")

def get_conn():
    return pymysql.connect(
        host=os.getenv("DB_HOST","127.0.0.1"),
        user=os.getenv("DB_USER","root"),
        password=os.getenv("DB_PASS",""),
        database=os.getenv("DB_NAME","hotel"),
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )

@app.route("/")
def index():
    with get_conn() as conn, conn.cursor() as c:
        c.execute("SELECT COUNT(*) c FROM Clients"); clients = c.fetchone()["c"]
        c.execute("SELECT COUNT(*) c FROM Rooms"); rooms = c.fetchone()["c"]
        c.execute("SELECT COUNT(*) c FROM Clients_Rooms"); bookings = c.fetchone()["c"]
    return render_template("index.html", clients=clients, rooms=rooms, bookings=bookings)

@app.route("/clients")
def clients_list():
    q = request.args.get("q","").strip()
    sql = "SELECT * FROM Clients"
    params = ()
    if q:
        sql += " WHERE name LIKE %s OR email LIKE %s OR phone LIKE %s"
        like = f"%{q}%"; params = (like, like, like)
    sql += " ORDER BY client_id DESC"
    with get_conn() as conn, conn.cursor() as c:
        c.execute(sql, params); rows = c.fetchall()
    return render_template("clients.html", rows=rows, q=q)

@app.route("/clients/add", methods=["POST"])
def clients_add():
    name = request.form["name"].strip()
    email = request.form["email"].strip()
    phone = request.form.get("phone","").strip() or None
    try:
        with get_conn() as conn, conn.cursor() as c:
            c.execute("INSERT INTO Clients(name,email,phone) VALUES(%s,%s,%s)", (name,email,phone))
        flash("Client adăugat.", "success")
    except Exception as e:
        flash(f"Eroare: {e}", "danger")
    return redirect(url_for("clients_list"))

@app.route("/clients/edit/<int:cid>", methods=["POST"])
def clients_edit(cid):
    name = request.form["name"].strip()
    email = request.form["email"].strip()
    phone = request.form.get("phone","").strip() or None
    try:
        with get_conn() as conn, conn.cursor() as c:
            c.execute("UPDATE Clients SET name=%s, email=%s, phone=%s WHERE client_id=%s",
                      (name,email,phone,cid))
        flash("Client actualizat.", "success")
    except Exception as e:
        flash(f"Eroare: {e}", "danger")
    return redirect(url_for("clients_list"))

@app.route("/clients/delete/<int:cid>", methods=["POST"])
def clients_delete(cid):
    try:
        with get_conn() as conn, conn.cursor() as c:
            c.execute("DELETE FROM Clients WHERE client_id=%s", (cid,))
        flash("Client șters.", "success")
    except Exception as e:
        flash(f"Eroare: {e}", "danger")
    return redirect(url_for("clients_list"))

@app.route("/rooms")
def rooms_list():
    with get_conn() as conn, conn.cursor() as c:
        c.execute("SELECT * FROM Rooms ORDER BY room_number ASC"); rows = c.fetchall()
    return render_template("rooms.html", rows=rows)

@app.route("/rooms/add", methods=["POST"])
def rooms_add():
    data = (
        int(request.form["room_number"]),
        request.form["room_type"],
        float(request.form["price_per_night"]),
        1 if request.form.get("available")=="on" else 0
    )
    try:
        with get_conn() as conn, conn.cursor() as c:
            c.execute("""INSERT INTO Rooms(room_number,room_type,price_per_night,available)
                         VALUES(%s,%s,%s,%s)""", data)
        flash("Cameră adăugată.", "success")
    except Exception as e:
        flash(f"Eroare: {e}", "danger")
    return redirect(url_for("rooms_list"))

@app.route("/rooms/edit/<int:rid>", methods=["POST"])
def rooms_edit(rid):
    data = (
        int(request.form["room_number"]),
        request.form["room_type"],
        float(request.form["price_per_night"]),
        1 if request.form.get("available")=="on" else 0,
        rid
    )
    try:
        with get_conn() as conn, conn.cursor() as c:
            c.execute("""UPDATE Rooms SET room_number=%s, room_type=%s,
                         price_per_night=%s, available=%s WHERE room_id=%s""", data)
        flash("Cameră actualizată.", "success")
    except Exception as e:
        flash(f"Eroare: {e}", "danger")
    return redirect(url_for("rooms_list"))

@app.route("/rooms/delete/<int:rid>", methods=["POST"])
def rooms_delete(rid):
    try:
        with get_conn() as conn, conn.cursor() as c:
            c.execute("DELETE FROM Rooms WHERE room_id=%s", (rid,))
        flash("Cameră ștearsă.", "success")
    except Exception as e:
        flash(f"Eroare: {e}", "danger")
    return redirect(url_for("rooms_list"))

@app.route("/bookings")
def bookings_list():
    with get_conn() as conn, conn.cursor() as c:
        c.execute("""SELECT b.client_id,b.room_id,b.booking_date,b.nights,
                            c.name AS client_name, r.room_number, r.room_type
                     FROM Clients_Rooms b
                     JOIN Clients c ON c.client_id=b.client_id
                     JOIN Rooms r   ON r.room_id=b.room_id
                     ORDER BY b.booking_date DESC""")
        rows = c.fetchall()
        c.execute("SELECT client_id, name FROM Clients ORDER BY name"); clients = c.fetchall()
        c.execute("SELECT room_id, room_number, room_type FROM Rooms ORDER BY room_number"); rooms = c.fetchall()
    return render_template("bookings.html", rows=rows, clients=clients, rooms=rooms)

@app.route("/bookings/add", methods=["POST"])
def bookings_add():
    data = (
        int(request.form["client_id"]),
        int(request.form["room_id"]),
        request.form["booking_date"],
        int(request.form["nights"])
    )
    try:
        with get_conn() as conn, conn.cursor() as c:
            c.execute("""INSERT INTO Clients_Rooms(client_id,room_id,booking_date,nights)
                         VALUES(%s,%s,%s,%s)""", data)
        flash("Booking adăugat.", "success")
    except Exception as e:
        flash(f"Eroare: {e}", "danger")
    return redirect(url_for("bookings_list"))

@app.route("/bookings/update", methods=["POST"])
def bookings_update():
    data = (
        int(request.form["nights"]),
        int(request.form["client_id"]),
        int(request.form["room_id"]),
        request.form["booking_date"]
    )
    try:
        with get_conn() as conn, conn.cursor() as c:
            c.execute("""UPDATE Clients_Rooms SET nights=%s
                         WHERE client_id=%s AND room_id=%s AND booking_date=%s""", data)
        flash("Booking actualizat.", "success")
    except Exception as e:
        flash(f"Eroare: {e}", "danger")
    return redirect(url_for("bookings_list"))

@app.route("/bookings/delete", methods=["POST"])
def bookings_delete():
    data = (
        int(request.form["client_id"]),
        int(request.form["room_id"]),
        request.form["booking_date"]
    )
    try:
        with get_conn() as conn, conn.cursor() as c:
            c.execute("""DELETE FROM Clients_Rooms
                         WHERE client_id=%s AND room_id=%s AND booking_date=%s""", data)
        flash("Booking șters.", "success")
    except Exception as e:
        flash(f"Eroare: {e}", "danger")
    return redirect(url_for("bookings_list"))

if __name__ == "__main__":
    app.run(debug=bool(int(os.getenv("FLASK_DEBUG", "1"))))
