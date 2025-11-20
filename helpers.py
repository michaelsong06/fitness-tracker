import os
import requests
import urllib.parse

from flask import redirect, render_template, request, session
from functools import wraps

# for exercise api
import requests


def apology(message, code=400):
    """Render message as an apology to user."""
    def escape(s):
        """
        Escape special characters.

        https://github.com/jacebrowning/memegen#special-characters
        """
        for old, new in [("-", "--"), (" ", "-"), ("_", "__"), ("?", "~q"),
                         ("%", "~p"), ("#", "~h"), ("/", "~s"), ("\"", "''")]:
            s = s.replace(old, new)
        return s
    return render_template("apology.html", top=code, bottom=escape(message)), code


def login_required(f):
    """
    Decorate routes to require login.

    https://flask.palletsprojects.com/en/1.1.x/patterns/viewdecorators/
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect("/login")
        return f(*args, **kwargs)
    return decorated_function

# https://api-ninjas.com/api/exercises
def discover_exercise_api(name_inp, muscle_inp, difficulty_inp):
    name = name_inp
    muscle = muscle_inp
    difficulty = difficulty_inp

    api_url = 'https://api.api-ninjas.com/v1/exercises?'

    if name:
        api_url += 'name={}'.format(name)
        if muscle:
            api_url += '&muscle={}'.format(muscle)
            if difficulty:
                api_url += '&difficulty={}'.format(difficulty)
    elif muscle:
            api_url += 'muscle={}'.format(muscle)
            if difficulty:
                api_url += '&difficulty={}'.format(difficulty)
    elif difficulty:
                api_url += 'difficulty={}'.format(difficulty)

    response = requests.get(api_url, headers={'X-Api-Key': 'f5k6ZUP0IGeSTWDl8vUxbw==uqCyBUL9MjGaed5M'}) # this is the api key I used
    if response.status_code == requests.codes.ok:
        output = response.json()
        returnexercises = []
        for exercises in output:
            returnexercises.append({
                "name": exercises["name"],
                "type": exercises["type"],
                "muscle": exercises["muscle"].replace("_"," "),
                "equipment": exercises["equipment"].replace("_"," "),
                "difficulty": exercises["difficulty"],
                "instructions": exercises["instructions"]
            })
        return returnexercises
    else:
        print("Error:", response.status_code, response.text)
        return None;

# https://api-ninjas.com/api/recipe
def discover_meals_api(name_inp):
    name = name_inp

    api_url = 'https://api.api-ninjas.com/v1/recipe?query={}'.format(name)

    response = requests.get(api_url, headers={'X-Api-Key': 'f5k6ZUP0IGeSTWDl8vUxbw==uqCyBUL9MjGaed5M'}) # this is the api key I used
    if response.status_code == requests.codes.ok:
        output = response.json()
        returnmeals = []
        for meals in output:
            returnmeals.append({
                "name": meals["title"],
                "ingredients": meals["ingredients"].replace("|", " | "),
                "servings": meals["servings"],
                "instructions": meals["instructions"]
            })
        return returnmeals
    else:
        print("Error:", response.status_code, response.text)
        return None;