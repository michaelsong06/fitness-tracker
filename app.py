import os
import datetime

from sqlalchemy import create_engine, text
from flask import Flask, flash, redirect, render_template, request, session
from flask_session import Session
from tempfile import mkdtemp
from werkzeug.security import check_password_hash, generate_password_hash

from helpers import apology, login_required, discover_exercise_api, discover_meals_api

# Configure application
app = Flask(__name__)

# Configure session to use filesystem (instead of signed cookies)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

# Configure to use database
engine = create_engine("sqlite:///fitness.db", future=True)

def query(sql, params=None, many=True):
    with engine.connect() as conn:
        result = conn.execute(text(sql), params or {})
        return result.mappings().all() if many else result.mappings().first()
    
def execute(sql, params=None):
    with engine.begin() as conn:     # begin() auto-commits
        conn.execute(text(sql), params or {})
    
@app.after_request
def after_request(response):
    """Ensure responses aren't cached"""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response

@app.route("/", methods=["GET"])
@login_required
def index():
    # Gets the username from the current session
    username = query("SELECT username FROM users WHERE id = :id", {"id": session["user_id"]}, many=False)["username"]
    print(username)

    # Each of the belows are searching the database for each table and placing the data into variables, making sure to alert the computer whether there is nothing there.
    meals = query("SELECT * FROM food WHERE user_id = :id ORDER BY date DESC LIMIT 10", {"id": session["user_id"]})
    if len(meals) == 0:
        nothing_meals = True
    else:
        nothing_meals = False

    weight = query("SELECT * FROM body WHERE user_id = :id AND parameter = 'weight' ORDER BY date DESC LIMIT 10", {"id": session["user_id"]})
    if len(weight) == 0:
        nothing_weight = True
    else:
        nothing_weight = False

    height = query("SELECT * FROM body WHERE user_id = :id AND parameter = 'height' ORDER BY date DESC LIMIT 10", {"id": session["user_id"]})
    if len(height) == 0:
        nothing_height = True
    else:
        nothing_height = False

    exercise = query("SELECT * FROM exercise WHERE user_id = :id ORDER BY date DESC LIMIT 10", {"id": session["user_id"]})
    if len(exercise) == 0:
        nothing_exercise = True
    else:
        nothing_exercise = False

    return render_template("index.html", username=username, meals=meals, weight=weight, height=height, exercise=exercise, nothing_meals=nothing_meals, nothing_weight=nothing_weight, nothing_height=nothing_height, nothing_exercise=nothing_exercise)


@app.route("/login", methods=["GET", "POST"])
def login():
    """Log user in"""

    # Forget any user_id
    session.clear()

    # User reached route via POST (as by submitting a form via POST)
    if request.method == "POST":

        # Ensure username was submitted
        if not request.form.get("username"):
            return apology("must provide username", 403)

        # Ensure password was submitted
        elif not request.form.get("password"):
            return apology("must provide password", 403)

        # Query database for username
        rows = query("SELECT * FROM users WHERE username = :username", {"username": request.form.get("username")})

        # Ensure username exists and password is correct
        if len(rows) != 1 or not check_password_hash(rows[0]["hash"], request.form.get("password")):
            return apology("invalid username and/or password", 403)

        # Remember which user has logged in
        session["user_id"] = rows[0]["id"]

        # Redirect user to home page
        return redirect("/")

    # User reached route via GET (as by clicking a link or via redirect)
    else:
        return render_template("login.html")


@app.route("/logout")
def logout():
    """Log user out"""

    # Forget any user_id
    session.clear()

    # Redirect user to login form
    return redirect("/")


@app.route("/register", methods=["GET", "POST"])
def register():

    # Clears the session just for good measure
    session.clear()

    # User reached route via POST (as by submitting a form via POST)
    if request.method == "POST":

        # Get the provided username
        register_username = request.form.get("username")

        # Checks for that username in the database
        rows = query("SELECT * FROM users WHERE username = :username", {"username": register_username})

        # Ensure username was submitted
        if not register_username:
            return apology("must provide username", 400)
        # Checks if the username is already in the database i.e. already taken
        if len(rows) != 0:
            return apology("username already taken", 400)

        # Get the provided passwords
        register_password = request.form.get("password")
        register_password_confirm = request.form.get("confirmation")

        # Ensure password was submitted
        if not register_password:
            return apology("must provide password", 400)
        if not register_password_confirm:
            return apology("must confirm password", 400)
        # Ensures the confirmation is the same as the password
        if register_password != register_password_confirm:
            return apology("passwords must match", 400)

        # This section adds an additional security measure to the password, making sure it is at least 8 characters in length and contains at least 4 special characters or numbers
        if len(register_password) < 8:
            return apology("password must have at least 8 characters", 400)
        special_count = 0
        for i in range(len(register_password)):
            if not register_password[i].isalpha():
                special_count += 1
        if special_count < 4:
            return apology("password must contain at least 4 special characters/numbers", 400)

        # Hashes the password
        register_password_hash = generate_password_hash(register_password)

        # Inserts the provided info into the database
        execute("INSERT INTO users (username, hash) VALUES(:username, :hash)", {"username": register_username, "hash": register_password_hash})

        # Remember which user has logged in
        userid = query("SELECT id FROM users WHERE username = :username", {"username": register_username}, many=False)["id"]
        session["user_id"] = userid

        # Send to profile setup page
        return redirect("/setup")
    else:
        return render_template("register.html")


@app.route("/setup", methods=["GET", "POST"])
@login_required
def setup():

    # User reached route via POST (as by submitting a form via POST)
    if request.method == "POST":

        # Gets the inputted weight, height and reason from the form
        weight = request.form.get("weight")
        height = request.form.get("height")
        reason = request.form.get("reason")

        if not weight or not height or not reason:
            return apology("Must provide all inputs", 400)

        # Updates the databases accordingly
        execute("UPDATE users SET weight = :w, height = :h, reason = :r, weight_date = :wd, height_date = :hd WHERE id = :id", {"w": int(weight), "h": int(height), "r": reason, "wd": datetime.datetime.now().date(), "hd": datetime.datetime.now().date(), "id": session["user_id"]})
        execute("INSERT INTO body (user_id, parameter, new, date) VALUES(:id, 'weight', :w, :d)", {"id": session["user_id"], "w": int(weight), "d": datetime.datetime.now().date()})
        execute("INSERT INTO body (user_id, parameter, new, date) VALUES(:id, 'height', :h, :d)", {"id": session["user_id"], "h": int(height), "d": datetime.datetime.now().date()})
        return redirect("/")
    else:
        return render_template("setup.html")


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():

    # User reached route via POST (as by submitting a form via POST)
    if request.method == "POST":

        if request.form.get("update"):
            return redirect("/setup")

        # If the user selected to delete an entry from the body table
        del_body = request.form.get("del-body")
        if del_body:
            # Remove that entry from the database using the provided id
            execute("DELETE FROM body WHERE id = :b", {"b": del_body})

        # If the user selected to delete an entry from the exercise table
        del_exercise = request.form.get("del-exercise")
        if del_exercise:
            # Remove that entry from the database using the provided id
            execute("DELETE FROM exercise WHERE id = :e", {"e": del_exercise})

        # If the user selected to delete an entry from the food table
        del_food = request.form.get("del-food")
        if del_food:
            # Remove that entry from the database using the provided id
            execute("DELETE FROM food WHERE id = :f", {"f": del_food})

        # If the user selected to delete an entry from the saved table
        del_save_exercise = request.form.get("del-save-exercise")
        if del_save_exercise:
            # Remove that entry from the database using the provided name
            execute("DELETE FROM saved WHERE name = :n", {"n": del_save_exercise})

        # If the user selected to delete an entry from the saved table
        del_save_meals = request.form.get("del-save-meals")
        if del_save_meals:
            # Remove that entry from the database using the provided name
            execute("DELETE FROM saved WHERE name = :n", {"n": del_save_meals})

        return redirect("/profile")
    else:
        # Retrieving basic user info from the database
        username = query("SELECT username FROM users WHERE id = :id", {"id": session["user_id"]}, many=False)['username']
        weight = query("SELECT weight FROM users WHERE id = :w", {"w": session["user_id"]}, many=False)['weight']
        height = query("SELECT height FROM users WHERE id = :h", {"h": session["user_id"]}, many=False)['height']
        reason = query("SELECT reason FROM users WHERE id = :r", {"r": session["user_id"]}, many=False)['reason']

        # Retrieving all the user's diary entries to display on profile
        body_history = query("SELECT * FROM body WHERE user_id = :id ORDER BY DATE DESC", {"id": session["user_id"]})
        exercise_history = query("SELECT * FROM exercise WHERE user_id = :id ORDER BY DATE DESC", {"id": session["user_id"]})
        food_history = query("SELECT * FROM food WHERE user_id = :id ORDER BY DATE DESC", {"id": session["user_id"]})

        # Retrieving all the user's saves to display on profile
        exercise_saves = query("SELECT * FROM saved WHERE user_id = :id AND type = 'exercise'", {"id": session["user_id"]})
        exercise_saves_list = []
        for ex in exercise_saves:
            exercise_saves_list.append(discover_exercise_api(ex['name'], None, None)[0])

        meal_saves = query("SELECT * FROM saved WHERE user_id = :id AND type = 'meals'", {"id": session["user_id"]})
        meal_saves_list = []
        for meal in meal_saves:
            meal_saves_list.append(discover_meals_api(meal['name'])[0])

        return render_template("profile.html", username=username, weight=weight, height=height, reason=reason, body_history=body_history, exercise_history=exercise_history, food_history=food_history, exercise_saves=exercise_saves_list, meal_saves=meal_saves_list)

@app.route("/body", methods=["GET", "POST"])
@login_required
def body():

    # User reached route via POST (as by submitting a form via POST)
    if request.method == "POST":

        # Gets the inputted weight, height and date from the form
        weight = request.form.get("weight")
        height = request.form.get("height")
        date = request.form.get("date")
        # Ensures a date was submitted
        if not date:
            return apology("must provide date", 400)

        # Ensures at least weight or height was submitted
        if not weight and not height:
            return apology("must provide either a weight or a height", 400)

        # updates the databases accordingly
        if weight:
            execute("INSERT INTO body (user_id, parameter, new, date) VALUES(:id, 'weight', :w, :d)", {"id": session["user_id"], "w": int(weight), "d": date})
        if height:
            execute("INSERT INTO body (user_id, parameter, new, date) VALUES(:id, 'height', :h, :d)", {"id": session["user_id"], "h": int(height), "d": date})

        # Updating the user's profile with the most recent weights and heights in case the new entry is the most recent
        most_recent_weight = query("SELECT new FROM body WHERE user_id = :id AND parameter = 'weight' ORDER BY date DESC LIMIT 1", {"id": session["user_id"]}, many=False)['new']
        execute("UPDATE users SET weight = :w, weight_date = :wd WHERE id = :id", {"w": most_recent_weight, "wd": datetime.datetime.now().date(), "id": session["user_id"]})
        most_recent_height = query("SELECT new FROM body WHERE user_id = :id AND parameter = 'height' ORDER BY date DESC LIMIT 1", {"id": session["user_id"]}, many=False)['new']
        execute("UPDATE users SET height = :h, height_date = :hd WHERE id = :id", {"h": most_recent_height, "hd": datetime.datetime.now().date(), "id": session["user_id"]})

        return redirect("/")
    else:
        return render_template("body.html")

@app.route("/exercise", methods=["GET", "POST"])
@login_required
def exercise():

    # User reached route via POST (as by submitting a form via POST)
    if request.method == "POST":

        # Gets the inputted data from the form
        type = request.form.get("type")
        length = request.form.get("length")
        date = request.form.get("date")
        calories = request.form.get("calories")
        notes = request.form.get("notes")

        # Ensures the required data was submitted
        if not type:
            return apology("Must provide type of exercise", 400)
        if not length:
            return apology("Must provide length of exercise", 400)
        if not date:
            return apology("Must provide date of exercise", 400)

        if calories and notes:
            execute("INSERT INTO exercise (user_id, type, length, date, calories, notes) VALUES(:id, :t, :l, :d, :c, :n)", {"id": session["user_id"], "t": type, "l": length, "d": date, "c": calories, "n": notes})
        elif calories and (not notes):
            execute("INSERT INTO exercise (user_id, type, length, date, calories) VALUES(:id, :t, :l, :d, :c)", {"id": session["user_id"], "t": type, "l": length, "d": date, "c": calories})
        elif (not calories) and notes:
            execute("INSERT INTO exercise (user_id, type, length, date, notes) VALUES(:id, :t, :l, :d, :n)", {"id": session["user_id"], "t": type, "l": length, "d": date, "n": notes})
        else:
            execute("INSERT INTO exercise (user_id, type, length, date) VALUES(:id, :t, :l, :d)", {"id": session["user_id"], "t": type, "l": length, "d": date})

        return redirect("/")
    else:
        return render_template("exercise.html")

@app.route("/food", methods=["GET", "POST"])
@login_required
def food():

    # User reached route via POST (as by submitting a form via POST)
    if request.method == "POST":

        # Gets the inputted data from the form
        mealtype = request.form.get("meal-type")
        name = request.form.get("dish")
        date = request.form.get("date")
        calories = request.form.get("calories")
        carbs = request.form.get("carbs")
        proteins = request.form.get("protein")
        fat = request.form.get("fat")
        notes = request.form.get("notes")

        # Ensures the required data was submitted
        if not mealtype:
            return apology("Must provide type of meal", 400)
        if not name:
            return apology("Must provide name of dish", 400)
        if not date:
            return apology("Must provide date eaten", 400)

        # Inserts this data into the food database
        execute("INSERT INTO food (user_id, type, name, date, calories, carbs, proteins, fat, notes) VALUES(:id, :mt, :name, :d, :cal, :c, :p, :f, :n)", {"id": session["user_id"], "mt": mealtype, "name": name, "d": date, "cal": calories, "c": carbs, "p": proteins, "f": fat, "n": notes})

        return redirect("/")
    else:
        return render_template("food.html")

@app.route("/discover", methods=["GET", "POST"])
@login_required
def discover():
    if request.method == "POST":

        # This section is for the input form to search for exercises
        name_exercise = request.form.get("name-exercise")
        muscle_exercise = request.form.get("muscle-exercise")
        difficulty_exercise = request.form.get("difficulty-exercise")

        # If the user submitted the exercise card
        if name_exercise or muscle_exercise or difficulty_exercise:
            # sets whatever the user did not fill in to None
            if not name_exercise:
                name_exercise = None
            if not muscle_exercise:
                muscle_exercise = None
            if not difficulty_exercise:
                difficulty_exercise = None

            # Searches the exercise API for exercises that match the user inputs
            exercises = discover_exercise_api(name_exercise, muscle_exercise, difficulty_exercise)

            # Ensures that the user does not simply enter a difficulty and nothing else
            if not name_exercise and not muscle_exercise:
                return apology("Must provide at least name or muscle group", 400)

            # Checking if the user input actually returned anything, if not then set nothing to true. This will be used in the html page to display "no results"
            if len(exercises) == 0:
                nothing_exercise = True
            else:
                nothing_exercise = False

            # Return the discover exercise page
            return render_template("discover_exercise.html", exercises=exercises, nothing=nothing_exercise)

        # If the user selected to save an exercise
        save_exercise = request.form.get("save-exercise")
        if save_exercise:
            # Insert that exercise into the database's saved table
            execute("INSERT INTO saved (user_id, type, name, date) VALUES(:id, exercise, :n, :d)", {"id": session["user_id"], "n": save_exercise, "d": datetime.datetime.now().date()})
            return redirect("/")

        # This section is for the input form to search for meals
        name_meals = request.form.get("name-meals")

        # If the user submitted the meal card
        if name_meals:
            # Searches the api for meals that match the user input
            meals = discover_meals_api(name_meals)

            # Checking if the user input actually returned anything, same as above exercises
            if len(meals) == 0:
                nothing_meals = True
            else:
                nothing_meals = False

            # return the discover meals page
            return render_template("discover_meals.html", meals=meals, nothing=nothing_meals)

        #If the user selected to save a meal
        save_meal = request.form.get("save-recipe")
        if save_meal:
            # Insert that exercise into the database's saved table
            execute("INSERT INTO saved (user_id, type, name, date) VALUES(:id, 'meals', :n, :d)", {"id": session["user_id"], "n": save_meal, "d": datetime.datetime.now().date()})
            return redirect("/")

    else:
        return render_template("discover.html")
