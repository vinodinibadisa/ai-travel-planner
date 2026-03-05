from flask import Flask, render_template, request, redirect, session
import sqlite3
import pickle

app = Flask(__name__)
app.secret_key = "studenttravelai"


# ---------------- DATABASE ---------------- #

def init_db():
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            username TEXT,
            password TEXT
        )
    """)

    conn.commit()
    conn.close()

init_db()


# ---------------- LOAD ML MODEL ---------------- #

model = pickle.load(open("model.pkl", "rb"))
vectorizer = pickle.load(open("vectorizer.pkl", "rb"))


# ---------------- TRAVEL DATA ---------------- #

travel_db = {

    "Hyderabad": {
        "places": [
            ("Charminar",
             "https://upload.wikimedia.org/wikipedia/commons/d/d1/Charminar-Pride_of_Hyderabad.jpg"),
            ("Golconda Fort",
             "https://upload.wikimedia.org/wikipedia/commons/4/4a/Golconda_Fort.jpg")
        ],
        "foods": ["Hyderabadi Biryani", "Haleem"],
        "hotels": ["Taj Krishna", "Marriott Hyderabad"]
    },


    "Goa": {
        "places": [
            ("Baga Beach",
             "https://upload.wikimedia.org/wikipedia/commons/9/9e/Baga_Beach_Goa.jpg"),
            ("Fort Aguada",
             "https://upload.wikimedia.org/wikipedia/commons/a/a5/Fort_Aguada.jpg")
        ],
        "foods": ["Fish Curry", "Prawn Balchao"],
        "hotels": ["Resort Rio", "Holiday Inn Goa"]
    },


    "Bangalore": {
        "places": [
            ("Lalbagh Garden",
             "https://upload.wikimedia.org/wikipedia/commons/2/2f/Lalbagh_Glass_House.jpg"),
            ("Bangalore Palace",
             "https://upload.wikimedia.org/wikipedia/commons/d/d0/Bangalore_Palace.jpg")
        ],
        "foods": ["Masala Dosa", "Mysore Pak"],
        "hotels": ["ITC Gardenia", "Budget Inn"]
    },


    "USA": {
        "places": [
            ("Statue of Liberty",
             "https://upload.wikimedia.org/wikipedia/commons/a/a1/Statue_of_Liberty_7.jpg"),
            ("Times Square",
             "https://upload.wikimedia.org/wikipedia/commons/d/d3/Times_Square%2C_New_York_City_%28HDR%29.jpg")
        ],
        "foods": ["Burger", "Hot Dog"],
        "hotels": ["Hilton New York", "Marriott Times Square"]
    },


    "France": {
        "places": [
            ("Eiffel Tower",
             "https://upload.wikimedia.org/wikipedia/commons/a/a8/Tour_Eiffel_Wikimedia_Commons.jpg"),
            ("Louvre Museum",
             "https://upload.wikimedia.org/wikipedia/commons/a/af/Louvre_Museum_Wikimedia_Commons.jpg")
        ],
        "foods": ["Croissant", "French Cheese"],
        "hotels": ["Hotel Paris", "Novotel Paris"]
    },


    "Japan": {
        "places": [
            ("Mount Fuji",
             "https://upload.wikimedia.org/wikipedia/commons/1/12/Mount_Fuji_from_Yamanaka.jpg"),
            ("Tokyo Tower",
             "https://upload.wikimedia.org/wikipedia/commons/9/9e/Tokyo_Tower.jpg")
        ],
        "foods": ["Sushi", "Ramen"],
        "hotels": ["Tokyo Hotel", "Hilton Tokyo"]
    },


    "Dubai": {
        "places": [
            ("Burj Khalifa",
             "https://upload.wikimedia.org/wikipedia/commons/9/93/Burj_Khalifa.jpg"),
            ("Palm Jumeirah",
             "https://upload.wikimedia.org/wikipedia/commons/f/f7/Palm_Jumeirah.jpg")
        ],
        "foods": ["Shawarma", "Machboos"],
        "hotels": ["Burj Al Arab", "Atlantis Dubai"]
    },


    "Singapore": {
        "places": [
            ("Marina Bay Sands",
             "https://upload.wikimedia.org/wikipedia/commons/7/7e/Marina_Bay_Sands.jpg"),
            ("Sentosa Island",
             "https://upload.wikimedia.org/wikipedia/commons/5/5f/Sentosa_Island.jpg")
        ],
        "foods": ["Hainanese Chicken Rice", "Laksa"],
        "hotels": ["Marina Bay Sands Hotel", "Resorts World"]
    },


    "Thailand": {
        "places": [
            ("Grand Palace",
             "https://upload.wikimedia.org/wikipedia/commons/1/12/Grand_Palace_Bangkok.jpg"),
            ("Phi Phi Islands",
             "https://upload.wikimedia.org/wikipedia/commons/7/75/Phi_Phi_Islands.jpg")
        ],
        "foods": ["Pad Thai", "Tom Yum Soup"],
        "hotels": ["Bangkok Palace Hotel", "Phuket Resort"]
    }

}


# ---------------- LOGIN ---------------- #

@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username")
        password = request.form.get("password")

        conn = sqlite3.connect("users.db")
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password)
        )

        user = cursor.fetchone()

        if user:
            session["user"] = username
        else:
            cursor.execute(
                "INSERT INTO users VALUES (?,?)",
                (username, password)
            )
            conn.commit()
            session["user"] = username

        conn.close()

        return redirect("/dashboard")

    return render_template("login.html")


# ---------------- DASHBOARD ---------------- #

@app.route("/dashboard")
def dashboard():

    if "user" not in session:
        return redirect("/")

    return render_template(
        "dashboard.html",
        user=session["user"]
    )


# ---------------- PLANNER (ML BASED) ---------------- #

@app.route("/planner", methods=["GET", "POST"])
def planner():

    if "user" not in session:
        return redirect("/")

    result = None

    if request.method == "POST":

        user_input = request.form.get("destination")
        budget = request.form.get("budget")
        days = request.form.get("days")

        try:
            budget = int(budget)
        except:
            budget = 0

        # ML prediction
        vec = vectorizer.transform([user_input])
        predicted_destination = model.predict(vec)[0]

        # transport logic
        if budget < 3000:
            transport = "Bus"
            hotel_type = "Student Hostel"
        elif budget < 8000:
            transport = "Train"
            hotel_type = "Budget Hotel"
        else:
            transport = "Flight"
            hotel_type = "Luxury Hotel"

        city = travel_db.get(predicted_destination, {})

        result = {
            "destination": predicted_destination,
            "transport": transport,
            "hotel_type": hotel_type,
            "days": days,
            "places": city.get("places", []),
            "foods": city.get("foods", []),
            "hotels": city.get("hotels", [])
        }

    return render_template("planner.html", result=result)


# ---------------- LOGOUT ---------------- #

@app.route("/logout")
def logout():

    session.pop("user", None)

    return redirect("/")


# ---------------- RUN ---------------- #

if __name__ == "__main__":
    app.run(debug=True)